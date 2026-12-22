"""One demand-driven market detail reader, sharing sightings and sale history."""
from collections import OrderedDict
from dataclasses import dataclass, replace
import time
import weakref

from PySide6.QtCore import QObject, QTimer, Signal

from .background_job import LatestJob
from .market_listings import (LISTING_TTL, MAX_TABLE_ROWS, compact_document, parse_listings, provider_id,
                              validated_publication)
from .sale_history import SaleHistory, decode_history, encode_history, parse_sale_history
from .listing_fetcher import ListingFetcher
from .shop_detail import SellerReport, parse_seller, seller_key

REFRESH_COOLDOWN = 30

# Only these codes may cross from the helper or disk into the UI. Never
# display or store exception messages, page fragments or arbitrary labels.
FAILURE_MESSAGES = {
    'price': 'Couldn’t verify a shop price.',
    'row': 'Couldn’t verify a listing.',
    'incomplete': 'The shop list didn’t finish loading.',
    'table': 'Couldn’t read the shop list.',
    'timeout': 'Shop lookup timed out.',
    'network': 'Couldn’t connect to MesoWatch.',
    'invalid': 'Couldn’t verify the shop data.',
    'storage': 'Couldn’t access saved listings.',
    'unavailable': 'Shop sightings could not be refreshed.',
}


def failure_code(value):
    return value if isinstance(value, str) and value in FAILURE_MESSAGES else 'unavailable'


@dataclass
class ListingState:
    snapshot: object = None
    attempt_at: float = 0
    error: str = ''
    document: object = None
    history: SaleHistory | None = None
    partial: object = None  # Memory only. Never substitutes for a complete snapshot.

    @property
    def error_message(self):
        return FAILURE_MESSAGES[failure_code(self.error)] if self.error else ''


class ListingService(QObject):
    changed = Signal(int)
    shop_changed = Signal(str)

    def __init__(self, cache, parent=None, *, fetcher=None, shop_fetcher=None, clock=time.time, market_busy=None):
        super().__init__(parent)
        self.cache, self.clock = cache, clock
        self.market_busy = market_busy or (lambda: False)
        self.waiting_for_market = False
        self.fetcher = fetcher or ListingFetcher(cache.path.parent / 'listing-webview', self)
        # A selected position can arrive before a long table finishes
        # expanding. Separate pipes and profiles keep replies independent.
        self.shop_fetcher = shop_fetcher or ListingFetcher(cache.path.parent / 'shop-webview', self)
        self.position_reader = self.shop_fetcher
        self.shop_fetcher.error_filename = 'shop-last-error.json'
        self.shop_fetcher.ready.connect(self._shop_done)
        self.shop_fetcher.failed.connect(self._shop_failed)
        self.shop_cache = OrderedDict()
        self.rooms = {}
        self.shop_target = None
        self.cancel_timer = QTimer(self)
        self.cancel_timer.setSingleShot(True)
        self.cancel_timer.setInterval(200)
        self.cancel_timer.timeout.connect(self._cancel_obsolete)
        self.shop_pending = self.shop_fetching = self.first_rows = None
        if hasattr(self.fetcher, 'preview'):
            self.fetcher.preview.connect(self._preview)
        self.fetcher.ready.connect(self._received)
        self.fetcher.failed.connect(self._failed)
        self.storage = LatestJob('lupin-listings', self)
        self.storage.completed.connect(self._stored)
        self.states = OrderedDict()
        self.interests = OrderedDict()
        self.operation = None
        self.fetching = None
        self.pending_refresh = None
        self.closed = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._pump)

    def state(self, item):
        return self.states.get((provider_id(item),item.name,item.per_set))

    def loading(self, item):
        key = provider_id(item)
        return bool((self.fetching and provider_id(self.fetching) == key)
                    or (self.operation and provider_id(self.operation[1]) == key)
                    or (self.pending_refresh and provider_id(self.pending_refresh[1]) == key))

    def preview_for(self, item):
        if item == self.fetching and self.first_rows:
            return self.first_rows
        state = self.state(item)
        return state.partial if state else None

    def _preview(self, document):
        item = self.fetching
        if self.closed or not item or self.operation or not isinstance(document, dict):
            return
        state = self.state(item)
        if not state or not isinstance(document.get('listings'), list):
            return
        count = len(document['listings'])
        expected = document.get('expectedCount')
        if expected is None:
            if not 1 <= count <= 64:
                return
        elif type(expected) is not int or not 1 <= count < expected <= MAX_TABLE_ROWS:
            return
        try:
            snapshot = parse_listings(document, item, self.clock())
        except (ValueError, TypeError, OverflowError):
            return
        if not snapshot.page_order or any(
                known and known.published_at > snapshot.published_at
                for known in (state.snapshot, state.history, state.partial)):
            return
        # Each preview is a complete prefix from one page. Never splice
        # sellers, prices or channels from separate publications together.
        previous = self.first_rows
        if previous and (snapshot.published_at != previous.published_at or count <= len(previous.rows)):
            return
        self.fetcher.progress(count)
        if state.snapshot:
            return
        self.first_rows = replace(snapshot, more=True, expected_count=expected)
        self.changed.emit(item.game_id)

    def _schedule_cancel(self):
        warm = any(getattr(f,'warm_item',None) for f in (self.fetcher,self.shop_fetcher))
        if not self.closed and (self.fetching or self.shop_fetching or warm) and not self.cancel_timer.isActive():
            self.cancel_timer.start()

    def _cancel_obsolete(self):
        # Allow a short tab transition or a second panel to reclaim the
        # same request. Never record a cancellation as a failed lookup.
        if self.closed:
            return
        selection = self._desired()
        if self.fetching and not self.operation and (not selection or selection[1] != self.fetching):
            previous = self.fetching
            self.fetcher.stop()
            self.fetching = self.first_rows = None
            self.changed.emit(previous.game_id)
        if self.shop_fetching and self.shop_target != (selection, seller_key(self.shop_fetching)):
            self.position_reader.stop()
            self.shop_fetching = self.position_reader.seller = None
        identity=provider_id(selection[1]) if selection else None
        for reader in (self.fetcher,self.shop_fetcher):
            if getattr(reader,'warm_item',None) and reader.warm_item!=identity:
                reader.release()
        self._pump()

    def shop_for(self, name):
        report = self.shop_cache.get(seller_key(name))
        if report and 0 <= self.clock() - report.checked < LISTING_TTL:
            return report
        return None

    def request_shop(self, owner, name):
        # Only a currently visible listing can create a seller lookup.
        selection = self._desired()
        if self.closed or not selection or selection[0] != id(owner) or not seller_key(name):
            return
        state = self.state(selection[1])
        snapshot = (state and state.snapshot) or self.preview_for(selection[1])
        if not snapshot or not any(row.seller == name for row in snapshot.rows):
            return
        self.shop_pending = None
        self.shop_target = (selection, seller_key(name))
        if self.shop_fetching and seller_key(self.shop_fetching) != seller_key(name):
            self._schedule_cancel()
        if self.shop_for(name) or seller_key(self.shop_fetching) == seller_key(name):
            return
        self.shop_pending = selection, name
        self._pump()

    def cancel_shop(self, owner):
        if self.shop_target and self.shop_target[0][0] == id(owner):
            self.shop_target = None
            self._schedule_cancel()
        if self.shop_pending and self.shop_pending[0][0] == id(owner):
            self.shop_pending = None

    def _shop_failed(self, _message):
        self._shop_done(None)

    def _shop_done(self, document):
        if self.closed or not self.shop_fetching:
            return
        name = self.shop_fetching
        self.shop_fetching = self.position_reader.seller = None
        now = self.clock()
        try:
            report = parse_seller(document, name, now, rooms=self.rooms)
            if report.pin:
                self.rooms[report.room] = report.pin[0]
        except (TypeError, ValueError, OverflowError):
            report = SellerReport(name, now, unavailable=True)
        key = seller_key(name)
        self.shop_cache[key] = report
        self.shop_cache.move_to_end(key)
        while len(self.shop_cache) > 16:
            self.shop_cache.popitem(last=False)
        self.shop_changed.emit(key)
        self._pump()

    def refresh_delay(self, item):
        state = self.state(item)
        if state is None or not state.attempt_at:
            return 0
        elapsed = self.clock() - state.attempt_at
        return max(0, REFRESH_COOLDOWN - elapsed) if elapsed >= 0 else 0

    def request_refresh(self, owner):
        """Let the selected panel refresh its exact item before cache expiry."""
        selection = self._desired()
        if self.closed or selection is None or selection[0] != id(owner):
            return False
        _, item = selection
        if self.state(item) is None or self.loading(item) or self.refresh_delay(item):
            return False
        # An explicit retry may recheck just the expanded position after
        # the same cooldown, including an incomplete cached response.
        view = getattr(owner, 'listing_view', None)
        row = getattr(view, 'selection', None)
        if row:
            key = seller_key(row.seller)
            report = self.shop_cache.get(key)
            if report and self.clock()-report.checked >= REFRESH_COOLDOWN:
                self.shop_cache.pop(key)
        self.pending_refresh = selection
        self._pump()
        if self.pending_refresh is not None:
            self.changed.emit(item.game_id)
        return True

    def set_interest(self, owner, item):
        self.cancel_shop(owner)
        self._schedule_cancel()
        key = id(owner)
        self.interests.pop(key, None)
        if item is not None and not self.closed:
            self.interests[key] = (weakref.ref(owner), item)
        self._pump()

    def _desired(self):
        for key, (owner, _) in list(self.interests.items()):
            if owner() is None:
                self.interests.pop(key, None)
        if not self.interests:
            return None
        owner = next(reversed(self.interests))
        return owner, self.interests[owner][1]

    def _remember(self, item, state):
        key = (provider_id(item),item.name,item.per_set)
        self.states[key] = state
        self.states.move_to_end(key)
        # Large tables are retained whole. Evict old items before allowing
        # their combined memory footprint to grow with the number of shops.
        total = sum(len(rows.rows) for s in self.states.values() if (rows := s.snapshot or s.partial))
        while len(self.states) > 128 or total > 16384:
            _, removed = self.states.popitem(last=False)
            if rows := removed.snapshot or removed.partial:
                total -= len(rows.rows)

    def market_changed(self):
        # Resume as soon as the full-list helper releases its web view.
        # The separate daily archive download never needs one.
        if self.waiting_for_market and not self.market_busy():
            self._pump()

    def _pump(self):
        self.timer.stop()
        self.waiting_for_market = False
        if self.closed:
            return
        selection = self._desired()
        if self.pending_refresh is not None and self.pending_refresh != selection:
            _, previous = self.pending_refresh
            self.pending_refresh = None
            self.changed.emit(previous.game_id)
        if self.shop_pending and self.shop_pending[0] != selection:
            self.shop_pending = None
        if selection is None:
            return
        # While a cold list is still expanding, a validated preview is
        # sufficient to request its pin. Refreshes wait for the new list.
        if (self.shop_pending and not self.shop_fetching and not self.pending_refresh
                and (self.first_rows or not (self.operation or self.fetching))):
            if self.market_busy():
                self.waiting_for_market = True
                return
            identity = provider_id(selection[1])
            # Prefer the already validated table. If the list came from
            # disk, reuse the page opened by a preceding position lookup.
            reader = self.shop_fetcher
            if isinstance(self.fetcher,ListingFetcher) and self.fetcher.reusable(identity):
                reader = self.fetcher
                if isinstance(self.shop_fetcher,ListingFetcher):
                    self.shop_fetcher.release()
            self.position_reader = reader
            reader.keep_item = True
            reader.error_filename = 'shop-last-error.json'
            reader.identity = identity
            reader.cached_rooms = tuple(self.rooms)
            self.shop_fetching = reader.seller = self.shop_pending[1]
            self.shop_pending = None
            reader.start()
        if self.operation or self.fetching:
            return
        _, item = selection
        state = self.state(item)
        if state is None:
            self.operation = ('load', item)
            def load(token):
                record = self.cache.get('market-listings', provider_id(item))
                token.check()
                return self._decode(record, item)
            self.storage.submit(load)
            self.changed.emit(item.game_id)
            return
        due = state.attempt_at + LISTING_TTL
        if self.pending_refresh is None and 0 <= self.clock() - state.attempt_at < LISTING_TTL:
            self.timer.start(max(1000, min(900000, int((due - self.clock()) * 1000) + 1)))
            return
        # Avoid two simultaneous web views when the full-market update starts.
        if self.market_busy():
            self.waiting_for_market = True
            return
        if self.shop_fetching and self.position_reader is self.fetcher:
            return
        self.pending_refresh = None
        if isinstance(self.shop_fetcher,ListingFetcher):
            self.shop_fetcher.release()
        self.fetcher.keep_item = hasattr(self.interests[selection[0]][0](), 'listing_view')
        self.fetcher.error_filename = 'listing-last-error.json'
        self.fetching = item
        self.fetcher.identity = provider_id(item)
        self.fetcher.start()
        self.changed.emit(item.game_id)

    def _decode(self, record, item):
        if not isinstance(record, dict):
            return ListingState()
        try:
            checked = record.get('checked_at', 0)
            snapshot = parse_listings(record['document'], item, checked) if record.get('document') else None
            attempt = record.get('attempt_at', checked)
            if type(attempt) not in (int, float) or not 0 < attempt <= self.clock() + 300:
                return ListingState()
            error = failure_code(record.get('failure')) if record.get('error') else ''
            identity = [provider_id(item), item.name, item.per_set]
            current = record.get('history_item') == identity
            history = decode_history(record.get('history'), attempt if current else checked) if current or snapshot else None
            # The old cache still provides sightings while the first visible
            # lookup fills in history. Failed checks retain their cooldown.
            if snapshot and not error and 'history' not in record:
                attempt = 0
            return ListingState(snapshot, attempt, error, record.get('document'), history)
        except (ValueError, TypeError, KeyError, OverflowError):
            return ListingState()

    def _save_state(self, token, item, state):
        token.check()
        self.cache.put('market-listings', provider_id(item),
                       {'checked_at': state.snapshot.checked_at if state.snapshot else 0,
                        'attempt_at': state.attempt_at, 'document': state.document,
                        'history_item': [provider_id(item), item.name, item.per_set],
                        'history': encode_history(state.history), 'error': bool(state.error),
                        'failure': failure_code(state.error) if state.error else ''})
        return state

    def _received(self, document):
        if self.shop_fetching and self.position_reader is self.fetcher:
            self._shop_done(document)
            return
        if self.closed or self.fetching is None:
            return
        item = self.fetching
        now = self.clock()
        old = self.state(item) or ListingState()
        partial = self.first_rows or old.partial
        self.operation = ('save', item)
        def save(token):
            published = validated_publication(document, item, now)
            if ((old.snapshot and published < old.snapshot.published_at)
                    or (old.history and published < old.history.published_at)
                    or (partial and published < partial.published_at)):
                raise ValueError('Market detail is older than the saved copy')
            history = parse_sale_history(document.get('history'), published, now)
            if document.get('listingError') == 'table':
                # Sale data is independent of the page's dynamic shop table.
                reason = document.get('listingReason')
                if reason not in ('row', 'price', 'incomplete'):
                    reason = 'table'
                state = ListingState(old.snapshot, now, reason, old.document, history or old.history)
                return self._save_state(token, item, state)
            snapshot = parse_listings(document, item, now, previous_live=old.snapshot.live if old.snapshot else None)
            compact = compact_document(document, snapshot)
            return self._save_state(token, item, ListingState(snapshot, now, '', compact, history or old.history))
        self.storage.submit(save)

    def _failed(self, _message):
        if self.shop_fetching and self.position_reader is self.fetcher:
            self._shop_failed(_message)
            return
        self._retain_failure(failure_code(getattr(self.fetcher, 'failure_kind', None)))

    def _retain_failure(self, reason):
        if self.closed or self.fetching is None:
            return
        item = self.fetching
        old = self.state(item) or ListingState()
        state = ListingState(old.snapshot, self.clock(), reason, old.document, old.history)
        self.operation = ('failure', item)
        self.storage.submit(lambda token: self._save_state(token, item, state))

    def _stored(self, result):
        if self.closed or self.operation is None:
            return
        kind, item = self.operation
        self.operation = None
        if result.error is not None and kind == 'save':
            # Validation failures must retain the last-good sightings as well.
            self._retain_failure('invalid' if isinstance(result.error, ValueError) else 'storage')
            return
        state = result.value
        if result.error is not None:
            old = self.state(item) or ListingState()
            state = ListingState(old.snapshot, self.clock(), 'storage', old.document, old.history)
        if kind == 'save' and state.error and hasattr(self.fetcher, 'record_failure'):
            self.fetcher.record_failure(state.error)
        if not state.snapshot and state.error in ('timeout', 'network', 'incomplete', 'unavailable'):
            old = self.state(item)
            previous = old.partial if old else None
            if self.first_rows or previous:
                state.partial = self.first_rows or previous
        self._remember(item, state)
        if kind != 'load':
            self.fetching = self.first_rows = None
            if self.shop_pending:
                name = self.shop_pending[1]
                offers = state.snapshot or state.partial
                if not offers or not any(row.seller == name for row in offers.rows):
                    self.shop_pending = None
        self.changed.emit(item.game_id)
        self._pump()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.timer.stop()
        self.cancel_timer.stop()
        self.shop_target = None
        self.rooms.clear()
        self.interests.clear()
        self.shop_cache.clear()
        self.shop_pending = self.shop_fetching = self.first_rows = None
        self.pending_refresh = None
        self.fetcher.close()
        self.shop_fetcher.close()
        self.storage.close()

    def wait_closed(self):
        self.storage.pool.shutdown(wait=True, cancel_futures=True)
