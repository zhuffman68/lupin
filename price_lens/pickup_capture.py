"""A bounded, crop-only reader; it never starts or owns screen sharing."""
from collections import deque
from pathlib import Path
import json
import time

from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, QTimer, Signal
from PySide6.QtGui import QImage

from .platform_paths import reader_binary


class PickupFrames:
    """Keep short bursts in capture order without an unbounded OCR backlog."""
    MAX_FRAMES = 6
    MAX_AGE = 1.0

    def __init__(self, metrics=None):
        self.metrics = metrics
        self.frames = deque()
        self.latest = None
        self.submitted_at = None

    def clear(self):
        self.frames.clear()
        self.latest = None
        self.submitted_at = None

    def add(self, image, captured_at, generation, epoch, name_proof):
        key = (generation, epoch, captured_at)
        if (image.isNull() or self.latest and self.latest[:2] == key[:2]
                and captured_at <= self.latest[2]):
            return
        self.latest = key
        if self.metrics:
            self.metrics.record('pickup.captured')
        if len(self.frames) >= self.MAX_FRAMES:
            self.frames.popleft()
            if self.metrics:
                self.metrics.record('pickup.queue_overflow')
        # QImage is an owned immutable crop; no full-display frames or files
        # are retained. The name proof belongs to these same captured pixels.
        self.frames.append((QImage(image), captured_at, generation, epoch, name_proof))

    def submit(self, worker, now, generation, epoch, covered_at=0):
        if worker.pending:
            return False
        while self.frames:
            frame = self.frames[0]
            _, at, source, session, _ = frame
            if (source != generation or session != epoch or int(at*1000) <= covered_at
                    or not 0 <= now-at < self.MAX_AGE):
                self.frames.popleft()
                if self.metrics:
                    self.metrics.record('pickup.queue_rejected')
                continue
            if not worker.submit(*frame):
                return False
            self.frames.popleft()
            self.submitted_at = at
            return True
        return False


class PickupWorker(QObject):
    result = Signal(dict)
    issue = Signal(str)
    MAX_RESULT_BYTES = 128 * 1024
    TIMEOUT = 1.5

    def __init__(self, root, directory, parent=None):
        super().__init__(parent)
        self.root = Path(root)
        self.path = Path(directory) / "pickup-worker.rgba"
        self.process = QProcess(self)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("RAYON_NUM_THREADS", "1")
        environment.insert("OMP_NUM_THREADS", "1")
        environment.insert("RTEN_NUM_THREADS", "1")
        self.process.setProcessEnvironment(environment)
        self.process.readyReadStandardOutput.connect(self.on_output)
        self.process.readyReadStandardError.connect(self.drain_errors)
        self.process.finished.connect(self.on_finished)
        self.process.errorOccurred.connect(self.on_error)
        self.buffer = b""
        self.pending = False
        self.context = None
        self.scene_revision = 0
        self.sample_region = None
        self.retry_request = None
        self.retry_allowed = lambda:False
        self.started_at = 0.0
        self.last_start = float("-inf")
        self.closed = False
        self.timings = deque(maxlen=120)
        self.watchdog = QTimer(self)
        self.watchdog.setInterval(100)
        self.watchdog.timeout.connect(self.check_timeout)

    def submit(self, image, captured_at, generation, epoch, name_proof=None):
        if self.closed or self.pending or image.isNull():
            return False
        now = time.monotonic()
        if self.process.state() != QProcess.ProcessState.Running:
            if (self.process.state() == QProcess.ProcessState.NotRunning
                    and now - self.last_start >= 2):
                self.buffer = b""
                self.last_start = now
                self.process.start(str(reader_binary(self.root)))
            return False
        image = image.convertToFormat(QImage.Format.Format_RGBA8888)
        self.path.write_bytes(image.constBits())
        self.context = (generation, epoch, int(captured_at * 1000), name_proof)
        self.sample_region = (generation, epoch, self.scene_revision, image.width(), image.height())
        self.pending = True
        self.started_at = now
        self.watchdog.start()
        request = {"path": str(self.path), "width": image.width(),
                   "height": image.height(), "at_ms": self.context[2],
                   "pickups_only": True,
                   "pickup_context": (generation, epoch, self.scene_revision)}
        self.retry_request=(json.dumps(request) + "\n").encode()
        self.process.write(self.retry_request)
        return True

    def invalidate(self):
        # Leave the one in-flight buffer owned by its current read. Its result
        # is discarded; a newer frame is submitted only after it has finished.
        self.context = self.retry_request = None
        self.scene_revision += 1

    def on_output(self):
        self.buffer += bytes(self.process.readAllStandardOutput())
        if len(self.buffer) > self.MAX_RESULT_BYTES:
            self.issue.emit('invalid_output')
            self.context = None
            self.process.kill()
            self.buffer = b""
            return
        while b"\n" in self.buffer:
            line, self.buffer = self.buffer.split(b"\n", 1)
            context, self.context = self.context, None
            self.pending = False
            self.watchdog.stop()
            if context is None or self.closed:
                continue
            try:
                result = json.loads(line)
                if (not isinstance(result, dict) or result.get("error")
                        or result.get("pickupsRead") is not True
                        or result.get("atMs") != context[2]):
                    self.issue.emit('invalid_output')
                    continue
            except (ValueError, TypeError):
                self.issue.emit('invalid_output')
                continue
            # One bounded second pass over the worker-owned pixels. Exact
            # cache hits leave inference slots for previously deferred rows.
            # Keep the original deadline, proof and timestamp. The ledger
            # receives exactly one observation even after a successful retry.
            now=time.monotonic()
            payload=result.get("pickups")
            if (self.retry_request and isinstance(payload,dict) and payload.get("deferred") is True
                    and now-self.started_at<.12 and 0<=now-context[2]/1000<.25
                    and self.retry_allowed()):
                self.context=context
                self.pending=True
                self.watchdog.start()
                self.process.write(self.retry_request)
                self.retry_request=None
                continue
            self.timings.append((now - self.started_at) * 1000)
            if isinstance(payload, dict):
                payload["_sample_region"] = self.sample_region
            result["captureGeneration"] = context[0]
            result["trackingEpoch"] = context[1]
            result["pickupNameProof"] = context[3]
            self.result.emit(result)

    def check_timeout(self):
        if self.pending and time.monotonic() - self.started_at > self.TIMEOUT:
            self.issue.emit('worker_timeout')
            self.context = None
            self.process.kill()

    def drain_errors(self):
        # Do not expose OCR text, captured messages or private paths in logs.
        self.process.readAllStandardError()

    def on_error(self, _error):
        if not self.closed:self.issue.emit('worker_unavailable')
        self.context = None
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.pending = False

    def on_finished(self, _code, _status):
        self.pending = False
        self.context = None
        self.buffer = b""
        self.watchdog.stop()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.watchdog.stop()
        self.context = None
        self.process.closeWriteChannel()
        from .process_lifecycle import retire_process
        retire_process(self.process,400)
