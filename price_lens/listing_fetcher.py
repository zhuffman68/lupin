"""Bounded, progressive item or room lookup through a short-lived web view."""
import json
from collections import deque
from math import ceil
import time

from PySide6.QtCore import QProcess, QTimer, Qt, Signal

from .market_listings import valid_provider_id
from .shop_detail import seller_key
from .snapshot_fetcher import MAX_DOCUMENT, SnapshotFetcher


# A stalled request cannot consume the whole slow-but-progressing budget.
STALL_SECONDS = 10
ROW_STALL_SECONDS = 15
MAX_SECONDS = 60
STAGES = ('item', 'table', 'shop', 'marker', 'image')


class ListingFetcher(SnapshotFetcher):
    preview = Signal(object)

    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)
        self.deadline.setTimerType(Qt.TimerType.PreciseTimer)
        self.seller = None
        self.identity = ''
        self.cached_rooms = ()
        self.error_filename = 'listing-last-error.json'
        self.recent_failures = deque(maxlen=5)
        self.keep_item = False
        self.warm_item = None
        self.idle = QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.setInterval(45000)
        self.idle.timeout.connect(self.release)
        self._reset_progress()

    def reusable(self, identity):
        return bool(not self.closed and not self.active and identity==self.warm_item
                    and self.idle.isActive() and self.process.state()==QProcess.ProcessState.Running)

    def release(self):
        if self.warm_item is not None:
            self.stop()

    def stop(self):
        self.idle.stop()
        self.warm_item = None
        super().stop()

    def finished(self, code, status):
        super().finished(code,status)
        self.idle.stop()
        self.warm_item = None

    def start(self):
        if self.closed or self.active:
            return
        if self.seller and self.reusable(self.identity):
            self.idle.stop()
            self.warm_item = None
            self.output.clear()
            self.stderr = b""
            self.failure_kind = ""
            self.active = True
            self._reset_progress()
            self._record('reuse')
            self.deadline.start(20000)
            if (not seller_key(self.seller)
                    or self.process.write(f'{self.seller} {self.room_flags()}\n'.encode('ascii'))<0):
                self.fail('Could not open the selected position.')
            return
        self.release()
        super().start()

    def room_flags(self):
        return ''.join('1' if i in self.cached_rooms else '0' for i in range(1,21))

    def _reset_progress(self):
        self.started_at = time.monotonic()
        self.milestones = {'opening': 0}
        self.row_count = 0
        self._messages = 0
        self._bytes = 0

    def _elapsed(self):
        return time.monotonic() - self.started_at

    def _record(self, stage):
        self.milestones[stage] = round(self._elapsed() * 1000)

    def failure_context(self):
        elapsed = round(self._elapsed() * 1000)
        last = next(reversed(self.milestones))
        timing = dict(elapsed_ms=elapsed, milestones_ms=dict(self.milestones),
                      verified_rows=self.row_count, last_stage=last,
                      since_progress_ms=elapsed-self.milestones[last])
        previous = list(self.recent_failures)
        self.recent_failures.append(dict(timing, kind=self.failure_kind, at=time.time()))
        return dict(timing, previous=previous)

    def _timeout(self):
        self.fail('Shop lookup timed out.', 'timeout')

    def progress(self, count):
        """Called only after the service has validated the full preview."""
        if not self.active or self.seller or count <= self.row_count:
            return
        if not self.row_count:
            self._record('first_rows')
        self.row_count = count
        self._record('last_growth')
        self._extend()

    def _extend(self):
        remaining = MAX_SECONDS - self._elapsed()
        stall = ROW_STALL_SECONDS if self.row_count else STALL_SECONDS
        self.deadline.start(max(1, ceil(1000 * min(remaining, stall))))

    def _consume(self, chunk):
        # Several complete lines and part of the final document may arrive
        # together. Single-use helpers deliver the final document on exit.
        # A held view completes each response at a newline instead.
        self._bytes += len(chunk)
        if self._bytes > 4 * MAX_DOCUMENT:
            self.fail('Shop response exceeded the transfer limit.')
            return
        self.output.extend(chunk)
        while self.active and self.output.startswith((b'{"preview":', b'{"stage":')):
            end = self.output.find(b'\n')
            if end == -1:
                break
            self._messages += 1
            if end > MAX_DOCUMENT or self._messages > 40:
                self.fail('Invalid shop progress.')
                return
            line = self.output[:end]
            del self.output[:end+1]
            try:
                value = json.loads(line)
                if 'stage' in value and value['stage'] in STAGES:
                    stage = value['stage']
                    if stage not in self.milestones and not self.row_count:
                        self._record(stage)
                        if not self.seller and stage in ('item', 'table'):
                            self._extend()
                elif not self.seller and isinstance(value.get('preview'), dict):
                    self.preview.emit(value['preview'])
                else:
                    raise ValueError
            except (ValueError, KeyError, RecursionError):
                self.fail('Invalid shop progress.')
                return
        if len(self.output) > MAX_DOCUMENT + 1:
            self.fail('Shop response exceeded the document limit.')
        elif self.keep_item and self.active and self.output.endswith(b'\n'):
            # A retained page emits one complete newline-framed document
            # per request. The normal validators still decide what can be used.
            try:
                document=json.loads(self.output)
                if not isinstance(document,dict):
                    raise ValueError
            except (ValueError,RecursionError):
                self.fail('Invalid market response.')
                return
            self.output.clear()
            self.deadline.stop()
            self.active=False
            self.warm_item=self.identity
            self.idle.start()
            self.ready.emit(document)

    def command(self):
        self._reset_progress()
        base=super().command()+(['--keep-item'] if self.keep_item else [])
        if self.seller is not None:
            if not seller_key(self.seller) or not valid_provider_id(self.identity):
                raise ValueError('Invalid shop name')
            rooms = self.room_flags()
            flags = ['--cached-rooms', rooms] if self.cached_rooms else []
            self.deadline.setInterval(20000)
            return base + ['--listing-item', self.identity] + flags + ['--shop-seller', self.seller]
        if not valid_provider_id(self.identity):
            raise ValueError('Invalid listing identity')
        self.deadline.setInterval(STALL_SECONDS * 1000)
        return base + ['--preview-rows', '--listing-item', self.identity]
