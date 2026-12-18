"""Exercise usage reporting with a private settings file and no network."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from threading import Event
import time
import unittest
from unittest.mock import patch

from PySide6.QtCore import QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from price_lens.weekly_usage import RETRY_SECONDS, WeeklyUsage, post_check_in


class WeeklyUsageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "settings.ini")
        self.settings = self.open_settings()
        self.now = datetime(2026, 12, 6, 23, 58, tzinfo=timezone.utc).timestamp()
        self.reports = []

    def open_settings(self):
        return QSettings(self.path, QSettings.Format.IniFormat)

    def service(self, settings=None, *, post=None):
        service = WeeklyUsage(self.settings if settings is None else settings,
                              clock=lambda: self.now, post=self.record if post is None else post)
        self.addCleanup(service.close)
        return service

    def record(self, body, cancelled):
        self.reports.append(json.loads(body))
        return True

    def finish_report(self, service):
        self.assertIsNotNone(service.cancelled)
        until = time.monotonic() + 2
        while service.cancelled is not None and time.monotonic() < until:
            QTest.qWait(5)
        self.assertIsNone(service.cancelled)

    def test_defaults_on_but_waits_for_verified_capture(self):
        usage = self.service()
        self.assertTrue(usage.enabled)
        usage.consider(False)
        self.assertIsNone(usage.cancelled)
        self.assertFalse(self.settings.contains("usage-local-seed"))
        usage.set_enabled(False)
        usage.consider(True)
        self.assertFalse(self.service().enabled)
        self.assertEqual(self.reports, [])
        self.assertFalse(self.settings.contains("usage-local-seed"))

    def test_report_has_only_two_fields_and_rotates_at_utc_week_boundary(self):
        usage = self.service()
        usage.consider(True)
        self.finish_report(usage)
        first = self.reports[0]
        self.assertEqual(set(first), {"week", "code"})
        self.assertEqual(first["week"], "2026-11-30")
        self.assertRegex(first["code"], r"\A[0-9a-f]{32}\Z")
        self.assertNotEqual(first["code"], self.settings.value("usage-local-seed"))

        self.settings.sync()
        restarted = self.service(self.open_settings())
        restarted.consider(True)
        self.assertIsNone(restarted.cancelled)
        self.now += 180
        restarted.consider(True)
        self.finish_report(restarted)
        self.assertEqual(self.reports[1]["week"], "2026-12-07")
        self.assertNotEqual(first["code"], self.reports[1]["code"])

    def test_failed_request_backs_off_across_restart_and_retries_same_code(self):
        self.now -= 2 * RETRY_SECONDS

        def offline(body, cancelled):
            self.record(body, cancelled)
            raise OSError("test connection failure")

        usage = self.service(post=offline)
        usage.consider(True)
        self.finish_report(usage)
        self.settings.sync()
        restarted = self.service(self.open_settings())
        self.now += 1
        restarted.consider(True)
        self.assertIsNone(restarted.cancelled)
        self.now += RETRY_SECONDS
        restarted.consider(True)
        self.finish_report(restarted)
        self.assertEqual(self.reports, [self.reports[0]] * 2)

    def test_disabling_cancels_queued_work(self):
        def wait_for_cancel(body, cancelled):
            if not cancelled.wait(1):
                self.record(body, cancelled)
            return False

        usage = self.service(post=wait_for_cancel)
        usage.consider(True)
        usage.set_enabled(False)
        self.finish_report(usage)
        self.assertEqual(self.reports, [])
        self.assertFalse(usage.enabled)

    def test_private_qa_never_contacts_production(self):
        with patch.dict(os.environ, {"LUPIN_QA_PRIVATE_ROOT": "/isolated-test-profile"}), \
                patch("price_lens.weekly_usage.HTTPSConnection") as connection:
            self.assertFalse(post_check_in(b"{}", Event()))
        connection.assert_not_called()
