"""One demand-driven market detail reader, sharing sightings and sale history."""
from collections import OrderedDict
from dataclasses import dataclass
import json
import time
import weakref

from PySide6.QtCore import QObject, QTimer, Signal

from .background_job import LatestJob
from .market_listings import (LISTING_TTL, compact_document, parse_listings, provider_id,
                              validated_publication)
from .sale_history import SaleHistory, decode_history, encode_history, parse_sale_history
from .snapshot_fetcher import SnapshotFetcher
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


class ListingFetcher(SnapshotFetcher):
    preview = Signal(object)

    def read_output(self):
        # The optional first line is display-only. The final document still
        # goes through SnapshotFetcher, including its exit and size checks.
        super().read_output()
        if self.active and not self.seller and self.output.startswith(b'{"preview":'):
            end = self.output.find(b'\n')
            if end == -1:
                return
            if end > 131072 or self._received_preview:
                self.fail('Invalid shop preview.')
                return
            self._received_preview = True
            line = self.output[:end]
            del self.output[:end+1]
            try:
                self.preview.emit(json.loads(line)['preview'])
            except (ValueError, KeyError, RecursionError):
                self.fail('Invalid shop preview.')

    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)
        self._received_preview = False
        self.seller = None
        self.identity = ''
        self.progressive = True
        self.error_filename = 'listing-last-error.json'

    def command(self):
        from .market_listings import valid_provider_id
        self._received_preview = False
        if self.seller is not None:
            if not seller_key(self.seller):
                raise ValueError('Invalid shop name')
            return super().command() + ['--shop-seller', self.seller]
        if not valid_provider_id(self.identity):
            raise ValueError('Invalid listing identity')
        preview = ['--preview-rows'] if self.progressive else []
        return super().command() + preview + ['--listing-item', self.identity]


@dataclass
class ListingState:
    snapshot: object = None
    attempt_at: float = 0
    error: str = ''
    document: object = None
    history: SaleHistory | None = None

    @property
    def error_message(self):
        return FAILURE_MESSAGES[failure_code(self.error)] if self.error else ''


class ListingService(QObject):
    changed = Signal(int)
    shop_changed = Signal(str)

    def __init__(self, cache, parent=None, *, fetcher=None, clock=time.time, market_busy=None):
        super().__init__(parent)
        self.cache, self.clock = cache, clock
        self.market_busy = market_busy or (lambda: False)
        self.fetcher = fetcher or ListingFetcher(cache.path.parent / 'listing-webview', self)
        self.shop_cache = OrderedDict()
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
        return self.first_rows if item == self.fetching else None

    def _preview(self, document):
        item = self.fetching
        if (self.closed or item is None or self.operation or self.first_rows is not None
                or not isinstance(document, dict)
                or not isinstance(document.get('listings'), list)
                or not 1 <= len(document['listings']) <= 64 or not self.state(item)
                or self.state(item).snapshot):
            return
        try:
            snapshot = parse_listings(document, item, self.clock())
        except (ValueError, TypeError, OverflowError):
            return
        if snapshot.page_order:
            self.first_rows = snapshot
            self.changed.emit(item.game_id)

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
        if self.shop_for(name) or seller_key(self.shop_fetching) == seller_key(name):
            return
        self.shop_pending = selection, name
        self._pump()

    def cancel_shop(self, owner):
        if self.shop_pending and self.shop_pending[0][0] == id(owner):
            self.shop_pending = None

    def _shop_done(self, document):
        name = self.shop_fetching
        self.shop_fetching = self.fetcher.seller = None
        now = self.clock()
        try:
            report = parse_seller(document, name, now)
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
        total = sum(len(s.snapshot.rows) for s in self.states.values() if s.snapshot)
        while len(self.states) > 128 or total > 16384:
            _, removed = self.states.popitem(last=False)
            if removed.snapshot:
                total -= len(removed.snapshot.rows)

    def _pump(self):
        self.timer.stop()
        if self.closed:
            return
        selection = self._desired()
        if self.pending_refresh is not None and self.pending_refresh != selection:
            _, previous = self.pending_refresh
            self.pending_refresh = None
            self.changed.emit(previous.game_id)
        if self.shop_pending and self.shop_pending[0] != selection:
            self.shop_pending = None
        if selection is None or self.operation or self.fetching or self.shop_fetching:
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
        if self.shop_pending and self.pending_refresh is None:
            if self.market_busy():
                self.timer.start(1000)
                return
            self.shop_fetching = self.fetcher.seller = self.shop_pending[1]
            self.shop_pending = None
            self.fetcher.start()
            return
        due = state.attempt_at + LISTING_TTL
        if self.pending_refresh is None and 0 <= self.clock() - state.attempt_at < LISTING_TTL:
            self.timer.start(max(1000, min(900000, int((due - self.clock()) * 1000) + 1)))
            return
        # Avoid two simultaneous web views when the full-market update starts.
        if self.market_busy():
            self.timer.start(1000)
            return
        self.pending_refresh = None
        self.fetching = item
        self.fetcher.identity = provider_id(item)
        self.fetcher.progressive = state.snapshot is None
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
        if self.shop_fetching and not self.closed:
            self._shop_done(document)
            return
        if self.closed or self.fetching is None:
            return
        item = self.fetching
        now = self.clock()
        old = self.state(item) or ListingState()
        self.operation = ('save', item)
        def save(token):
            published = validated_publication(document, item, now)
            if ((old.snapshot and published < old.snapshot.published_at)
                    or (old.history and published < old.history.published_at)):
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
        if self.shop_fetching and not self.closed:
            self._shop_done(None)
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
        self._remember(item, state)
        if kind != 'load':
            self.fetching = self.first_rows = None
            if self.shop_pending:
                name = self.shop_pending[1]
                if not state.snapshot or not any(row.seller == name for row in state.snapshot.rows):
                    self.shop_pending = None
        self.changed.emit(item.game_id)
        self._pump()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.timer.stop()
        self.interests.clear()
        self.shop_cache.clear()
        self.shop_pending = self.shop_fetching = self.first_rows = None
        self.pending_refresh = None
        self.fetcher.close()
        self.storage.close()

    def wait_closed(self):
        self.storage.pool.shutdown(wait=True, cancel_futures=True)
