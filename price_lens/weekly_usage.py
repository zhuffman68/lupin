"""Count live Lupin installs once per week using a rotating, local-only seed."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from http.client import HTTPException, HTTPSConnection
import json
import os
import secrets
import threading
import time

from PySide6.QtCore import QObject, Signal

from .tls import make_context


USAGE_HOST = "lupin-usage-count.zhuffman68.workers.dev"
RETRY_SECONDS = 86_400


def current_week(timestamp):
    day = datetime.fromtimestamp(timestamp, timezone.utc).date()
    return day - timedelta(days=day.weekday())


def weekly_payload(seed, week):
    code = hmac.new(seed, week.encode("ascii"), hashlib.sha256).hexdigest()[:32]
    return json.dumps({"week": week, "code": code}, separators=(",", ":")).encode("ascii")


def post_check_in(body, cancelled):
    if cancelled.is_set() or os.environ.get("LUPIN_QA_PRIVATE_ROOT"):
        return False
    connection = HTTPSConnection(USAGE_HOST, timeout=4, context=make_context())
    try:
        connection.connect()
        if cancelled.is_set():
            return False
        connection.request("POST", "/check-in", body, {"Content-Type": "application/json"})
        with connection.getresponse() as response:
            return response.status == 204
    finally:
        connection.close()


class WeeklyUsage(QObject):
    completed = Signal(str, bool)

    def __init__(self, settings, parent=None, *, clock=time.time, post=None):
        super().__init__(parent)
        self.settings = settings
        self.clock = clock
        self.post = post_check_in if post is None else post
        self.enabled = settings.value("share-weekly-usage", True, type=bool)
        self.last_week = settings.value("usage-last-week", "", type=str)
        self.next_attempt = min(settings.value("usage-retry-after", 0.0, type=float), clock() + RETRY_SECONDS)
        self.cancelled = None
        self.closed = False
        self.completed.connect(self.finish)

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.settings.setValue("share-weekly-usage", enabled)
        if not enabled and self.cancelled is not None:
            self.cancelled.set()

    def consider(self, live):
        if self.closed or not self.enabled or not live or self.cancelled is not None:
            return
        now = self.clock()
        if now < self.next_attempt:
            return
        monday = current_week(now)
        week = monday.isoformat()
        if week == self.last_week:
            next_week = monday + timedelta(days=7)
            self.next_attempt = datetime.combine(next_week, datetime.min.time(), timezone.utc).timestamp()
            return

        seed = self.settings.value("usage-local-seed", "", type=str)
        try:
            seed = bytes.fromhex(seed)
        except ValueError:
            seed = b""
        if len(seed) != 32:
            seed = secrets.token_bytes(32)
            self.settings.setValue("usage-local-seed", seed.hex())
        body = weekly_payload(seed, week)
        self.next_attempt = now + RETRY_SECONDS
        self.settings.setValue("usage-retry-after", self.next_attempt)
        self.cancelled = threading.Event()
        threading.Thread(target=self.send, args=(week, body, self.cancelled), daemon=True).start()

    def send(self, week, body, cancelled):
        try:
            sent = not cancelled.is_set() and self.post(body, cancelled)
        except (OSError, HTTPException, ValueError):
            sent = False
        if not self.closed:
            try:
                self.completed.emit(week, sent)
            except RuntimeError:
                pass  # The main window can close while this request is in flight.

    def finish(self, week, sent):
        self.cancelled = None
        if sent and not self.closed:
            self.last_week = week
            self.settings.setValue("usage-last-week", week)
            self.settings.remove("usage-retry-after")
            self.next_attempt = 0.0

    def close(self):
        self.closed = True
        if self.cancelled is not None:
            self.cancelled.set()
