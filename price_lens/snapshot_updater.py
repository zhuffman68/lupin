"""Serialize daily history imports and automatic or manual whole-market refreshes."""
from math import ceil
import time
from urllib.error import HTTPError

from PySide6.QtCore import QObject, QTimer, Qt, Signal

from .background_job import LatestJob
from .domain import age_text
from .http_json import get_bytes, request_scope
from .market_archive import ARCHIVE_BACKUP_URL, ARCHIVE_URL, DAY, utc_day
from .snapshot import MAX_REFERENCE_AGE
from .snapshot_fetcher import SnapshotFetcher


LIVE_INTERVAL = 30 * 60
MANUAL_COOLDOWN = 120
# The publisher runs late in the UTC day. Allow time for delivery before the daily check.
ARCHIVE_CHECK_TIME = 30 * 60


def next_archive_check(now):
    deadline = utc_day(now) * DAY + ARCHIVE_CHECK_TIME
    return deadline if now < deadline else deadline + DAY


class SnapshotUpdater(QObject):
    updated = Signal()
    changed = Signal()

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.enabled = False
        self.closed = False
        self.operation = None
        self._pending = None
        self._live_error = ''
        self._archive_error = ''
        self.manual_after = 0.0
        self.fetcher = SnapshotFetcher(store.cache.path.parent / 'market-webview', self)
        self.fetcher.ready.connect(self.accept)
        self.fetcher.failed.connect(self.failed)
        self.storage = LatestJob('lupin-snapshot', self)
        self.storage.completed.connect(self.accept_prepared)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.check_archive)
        self.live_timer = QTimer(self)
        self.live_timer.setSingleShot(True)
        self.live_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.live_timer.timeout.connect(self.check_live)
        self.cooldown_timer = QTimer(self)
        self.cooldown_timer.setSingleShot(True)
        self.cooldown_timer.timeout.connect(self.changed.emit)

    @property
    def busy(self):
        return self.operation is not None

    @property
    def error(self):
        return self._live_error or self._archive_error

    def set_enabled(self, enabled):
        if self.closed or self.enabled == enabled:
            return
        self.enabled = enabled
        if enabled:
            self.live_timer.start(0)
            self.timer.start(0)
        else:
            self.storage.cancel()
            self.timer.stop()
            self.live_timer.stop()
            self._pending = None
            self.cooldown_timer.stop()
            self.fetcher.stop()
            self.operation = None
        self.changed.emit()

    def check_archive(self):
        if self.closed or not self.enabled:
            return
        if self.busy:
            if self.operation != 'archive':
                self._pending = self.check_archive
            return
        now = time.time()
        self.timer.start(ceil((next_archive_check(now) - now) * 1000))
        self.operation = 'archive'
        self._archive_error = ''

        def download(token):
            with request_scope(token):
                try:
                    data = get_bytes(ARCHIVE_URL)
                except HTTPError as error:
                    if error.code != 404:
                        raise
                    error.close()
                    data = get_bytes(ARCHIVE_BACKUP_URL)
                return self.store.prepare_archive(data, guard=token.check)

        self.storage.submit(download)
        self.changed.emit()

    def manual_wait(self):
        return max(0, ceil(self.manual_after - time.monotonic()))

    def can_refresh(self):
        return self.enabled and not self.closed and not self.busy and not self.manual_wait()

    def check_live(self):
        if self.closed or not self.enabled:
            return
        if self.busy:
            if self.operation == 'archive':
                self._pending = self.check_live
            return
        self._start_live('automatic')

    def refresh(self):
        if not self.can_refresh():
            return False
        self._start_live('manual')
        return True

    def _start_live(self, operation):
        # A manual request replaces the upcoming check, including the launch
        # timer. A failure waits for the next interval without a retry loop.
        self.live_timer.start(LIVE_INTERVAL * 1000)
        self.manual_after = time.monotonic() + MANUAL_COOLDOWN
        self.cooldown_timer.start(MANUAL_COOLDOWN * 1000)
        self.operation = operation
        self._live_error = ''
        self.changed.emit()
        self.fetcher.start()

    def accept(self, document):
        if self.closed or not self.enabled or self.operation not in ('manual', 'automatic'):
            return
        checked_at = time.time()
        self.storage.submit(lambda token: self.store.prepare(document, checked_at, guard=token.check))

    def accept_prepared(self, result):
        if self.closed or not self.enabled or not self.busy:
            return
        if result.error is not None:
            if self.operation != 'archive':
                self.fetcher.record_failure('validation')
                message = 'The market reference could not be updated. Saved prices are kept.'
            else:
                message = 'Daily price history unavailable. Saved history is kept.'
            self.failed(message)
            return
        self.store.adopt(result.value)
        self._finish()
        self.updated.emit()

    def failed(self, message):
        if self.closed or not self.enabled or not self.busy:
            return
        if self.operation == 'archive':
            self._archive_error = message
        else:
            self._live_error = message
        self._finish()

    def _finish(self):
        self.operation = None
        pending, self._pending = self._pending, None
        if pending:
            pending()
        else:
            self.changed.emit()

    def source_old(self):
        meta = self.store.meta
        return bool(meta and time.time() >= meta['published_at'] + MAX_REFERENCE_AGE)

    def summary(self):
        if self.busy:
            return 'Checking daily price history…' if self.operation == 'archive' else 'Refreshing the market…'
        meta = self.store.meta
        if meta:
            now = time.time()
            checked = age_text(now - meta['checked_at'])
            published = age_text(now - meta['published_at'])
            summary = f'Checked {checked} ago · Published {published} ago'
            if self.source_old():
                summary += '\nSaved prices · source publication is old'
            return f'{summary}\n{self.error}' if self.error else summary
        return self.error or 'Waiting for market prices.'

    def close(self):
        self.closed = True
        self.operation = None
        self._pending = None
        self.timer.stop()
        self.live_timer.stop()
        self.cooldown_timer.stop()
        self.storage.close()
        self.fetcher.close()
