"""Opt-in, session-only pickup crop replay. Nothing is written until Save."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import time
import zipfile
import zlib

from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage

from .tracking_identity import proof_pixels


class PickupReplay:
    MAX_BYTES = 64 * 1024 * 1024
    MAX_SECONDS = 30
    MAX_FRAMES = 300

    def __init__(self, owner):
        self.timer = QTimer(owner)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.expire)
        self.frames = deque()
        self.size = 0
        self.job = self.pool = self.context = self.identity = None

    @property
    def enabled(self):
        return self.pool is not None

    def enable(self, identity):
        self.disable()
        self.identity = identity
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='pickup-replay')
        self.timer.start()

    def disable(self):
        self.timer.stop()
        self.clear()
        if self.pool:
            self.pool.shutdown(wait=False, cancel_futures=True)
        self.pool = self.identity = None

    def clear(self):
        if self.job:
            self.job.cancel()
        self.job = self.context = None
        self.frames.clear()
        self.size = 0

    @staticmethod
    def _pack(at, width, height, pixels):
        return at, width, height, zlib.compress(pixels, 1)

    def expire(self):
        if self.job and self.job.done():
            frame = self.job.result()
            self.job = None
            self.frames.append(frame)
            self.size += len(frame[-1])
        cutoff = time.monotonic() - self.MAX_SECONDS
        while self.frames and (self.frames[0][0] <= cutoff or self.size > self.MAX_BYTES
                               or len(self.frames) > self.MAX_FRAMES):
            self.size -= len(self.frames.popleft()[-1])

    def offer(self, image, at, context, proof):
        if not self.enabled:
            return
        if context != self.context:
            self.clear()
            self.context = context
        self.expire()
        if (self.job or image.format() != QImage.Format.Format_RGBA8888
                or not 180 <= image.width() <= 640 or not 40 <= image.height() <= 300
                or image.bytesPerLine() != image.width()*4
                or not 0 <= time.monotonic()-at < 1):
            return
        identity = self.identity()
        reference = identity.reference
        pixels = proof_pixels(proof)
        if (reference and pixels and identity.visual_match(reference, pixels, proof, reference.name)[0]):
            self.job = self.pool.submit(self._pack, at, image.width(), image.height(), bytes(image.constBits()))

    def save(self, path, metrics):
        self.expire()
        if not self.enabled or not self.frames:
            return False
        target = Path(path)
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as file:
                temp = Path(file.name)
                with zipfile.ZipFile(file, 'w') as output:
                    first = self.frames[0][0]
                    frames = []
                    for index, (at, width, height, pixels) in enumerate(self.frames):
                        name = f'{index:03d}.rgba.z'
                        output.writestr(name, pixels)
                        frames.append(dict(file=name, ms=round((at-first)*1000), width=width, height=height))
                    counters = {k:v for k,v in metrics.counts.items() if k.startswith('pickup.')}
                    output.writestr('manifest.json', json.dumps(dict(frames=frames, counters=counters)))
            temp.replace(target)
            return True
        except OSError:
            return False
        finally:
            if temp:
                temp.unlink(missing_ok=True)


def add_replay_controls(dialog, layout, replay, identity, metrics):
    from PySide6.QtWidgets import QCheckBox, QFileDialog, QHBoxLayout, QLabel, QPushButton
    controls = QHBoxLayout()
    toggle = QCheckBox('Keep up to 30 seconds of pickup images')
    toggle.setChecked(replay.enabled)
    save = QPushButton('Save locally…')
    save.setEnabled(replay.enabled)
    controls.addWidget(toggle)
    controls.addWidget(save)
    layout.addLayout(controls)
    help_text = QLabel('Training only. The log area may include nearby text. Images stay in memory '
                       'until saved and clear on pause. Nothing is uploaded.')
    help_text.setWordWrap(True)
    layout.addWidget(help_text)

    def changed(enabled):
        if enabled:
            replay.enable(identity)
        else:
            replay.disable()
        save.setEnabled(enabled)

    def export():
        path, _ = QFileDialog.getSaveFileName(dialog, 'Save pickup images', 'lupin-pickups.zip', 'ZIP (*.zip)')
        if path:
            help_text.setText('Saved pickup images locally.' if replay.save(path, metrics) else
                              'No images saved. Check that training is running and the folder is writable.')

    toggle.toggled.connect(changed)
    save.clicked.connect(export)
