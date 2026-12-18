"""Verify the ranking's viewport and item identity during presentation changes."""
from datetime import datetime, timezone
import unittest

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication, QStyleOptionViewItem

from price_lens.domain import Catalog, Item
from price_lens.market_movers import MoversReport, MoversWindow, PERIODS, PriceMove
from price_lens.movers_ui import MOVE_ROLE, TopMovers


PUBLISHED = datetime(2026, 12, 10, 11, tzinfo=timezone.utc).timestamp()
FIRST = datetime(2026, 12, 9, 22, tzinfo=timezone.utc).timestamp()
DAILY, WEEKLY = PERIODS


class TopMoversUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.previous_motion = self.app.property('reduceMotion')
        self.app.setProperty('reduceMotion', False)
        self.panel = TopMovers()
        self.panel.resize(428, 260)
        self.panel.show()
        self.gainers = tuple(PriceMove(Item(identity, f'Item {identity}'), 120, 100, 10, 10)
                             for identity in range(1, 11))
        self.decliners = (PriceMove(Item(11, 'Item 11'), 80, 100, 10, 10),)
        self.panel.catalog = Catalog.from_items(move.item for move in self.gainers + self.decliners)
        self.install_report(self.gainers)
        self.app.processEvents()
        self.panel.finish_results()

    def tearDown(self):
        self.panel.close()
        self.panel.deleteLater()
        self.app.processEvents()
        self.app.setProperty('reduceMotion', self.previous_motion)

    def install_report(self, gainers):
        panel = self.panel
        panel.source_key = panel.loaded_key = (None, PUBLISHED, panel.catalog)
        panel.report = MoversReport(PUBLISHED, FIRST, {
            DAILY: MoversWindow(FIRST, 11, gainers, self.decliners),
            WEEKLY: MoversWindow(),
        })
        panel.render()

    def test_filter_changes_keep_fixed_bounds_and_interrupt_the_previous_fade(self):
        pane = self.panel
        bounds = QRect(pane.results.geometry())
        self.assertIn('UTC · 11 compared', pane.status.text())

        pane.direction.button(1).click()
        first = pane.outgoing
        self.assertIsNotNone(first)
        self.assertEqual(pane.list.item(0).data(MOVE_ROLE).item.game_id, 11)
        self.assertEqual(pane.results.geometry(), bounds)

        pane.direction.button(1).click()
        self.assertIs(pane.outgoing, first, 'An already-selected filter should not restart the fade')
        pane.period.button(WEEKLY).click()
        self.assertIsNotNone(pane.outgoing)
        self.assertIsNot(pane.outgoing, first)
        self.app.processEvents()
        self.assertEqual(pane.results.geometry(), bounds)
        self.assertEqual(pane.empty.geometry(), pane.results.rect())
        self.assertIn('Dec 03 UTC', pane.empty.text())
        self.assertIn('Dec 16 UTC', pane.empty.text())
        pane.hide()
        self.assertIsNone(pane.outgoing)

    def test_refresh_keeps_rows_selection_and_scroll_anchor_by_item_id(self):
        pane = self.panel
        view = pane.list
        selected = view.item(5)
        view.setCurrentItem(selected)
        pane.verticalScrollBar().setValue(91)
        anchor = view.itemAt(QPoint(0, 0))
        self.assertIsNotNone(anchor)
        top = view.visualItemRect(anchor).top()

        ordered = self.gainers[1:5] + self.gainers[:1] + self.gainers[5:]
        self.install_report(tuple(PriceMove(move.item, 140, 100, 20, 10) for move in ordered))
        self.app.processEvents()
        self.assertIs(view.currentItem(), selected)
        self.assertTrue(selected.isSelected())
        self.assertIs(view.itemAt(QPoint(0, 0)), anchor)
        self.assertEqual(view.visualItemRect(anchor).top(), top)
        self.assertEqual(selected.data(MOVE_ROLE).price, 140)
        self.assertIsNone(pane.outgoing)

    def test_reduce_motion_bypasses_the_fade(self):
        self.app.setProperty('reduceMotion', True)
        self.panel.period.button(WEEKLY).click()
        self.assertTrue(self.panel.empty.isVisible())
        self.assertIsNone(self.panel.outgoing)

    def test_narrow_row_keeps_both_medians_and_full_report_counts(self):
        class TextPainter(QPainter):
            def drawText(self, rect, flags, text):
                drawn[text] = (QRect(rect), self.fontMetrics().horizontalAdvance(text))
                super().drawText(rect, flags, text)

        pane = self.panel
        pane.resize(404, 260)
        move = PriceMove(Item(2070004, 'Tobi Throwing Stars', per_set=True),
                         2_147_483_647, 1_000, 99_999_999, 100_000_000)
        self.install_report((move,))
        self.app.processEvents()
        view = pane.list
        item = view.item(0)
        option = QStyleOptionViewItem()
        option.initFrom(view)
        option.font = view.font()
        option.rect = view.visualItemRect(item)
        surface = QImage(view.viewport().size(), QImage.Format.Format_ARGB32_Premultiplied)
        drawn = {}
        painter = TextPainter(surface)
        try:
            view.itemDelegate().paint(painter, option, view.indexFromItem(item))
        finally:
            painter.end()

        for label in ('1,000 →', '2,147,483,647', '100,000,000 → 99,999,999 · per set',
                      '+2,147,482,647', '+214,748,264.7%'):
            rect, width = drawn[label]
            self.assertTrue(option.rect.contains(rect), label)
            self.assertGreaterEqual(rect.width(), width, label)
        self.assertEqual(view.horizontalScrollBar().maximum(), 0)
        accessible = item.data(Qt.ItemDataRole.AccessibleTextRole)
        self.assertIn('1,000 to 2,147,483,647 mesos per set', accessible)
        self.assertIn('100,000,000 to 99,999,999', accessible)
