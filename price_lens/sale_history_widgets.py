"""Compact sale history for an explicitly opened item card."""
from datetime import timedelta
from math import ceil, floor

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QWidget

from .listing_widgets import ItemMarketPanel, label
from .motion import enabled
from .sale_history import HISTORY_DAYS, SPARSE_SALES
from .slide_surface import invalidate_surface
from .ui_components import mesos


def short_date(day):
    return f'{day:%b} {day.day}'


class SaleChart(QWidget):
    inspected = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.series = None
        self.days = {}
        self.selected = None
        self.ticks = (0, 1, 2)
        self.alpha = 1.0
        self.setMinimumHeight(94)
        self.setMaximumHeight(102)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName('Reported sale price chart')
        self.fade = QVariantAnimation(self)
        self.fade.setDuration(160)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade.valueChanged.connect(self.advance)

    def sizeHint(self):
        return QSize(220, 102)

    def set_series(self, start, period, rows, empty):
        series = start, period, rows, empty
        if series == self.series:
            return
        previous = self.days.get(self.selected)
        self.series = series
        self.days = {(row.date - start).days: row for row in rows}
        self.selected = (previous.date - start).days if previous and start else None
        if self.selected not in self.days:
            self.selected = None
        if rows:
            amounts = [price for row in rows for price in (row.prices or (row.median,))]
            bottom, top = min(amounts), max(amounts)
            padding = max(2, (top - bottom) * .10)
            low, high = max(0, floor(bottom - padding)), ceil(top + padding)
            self.ticks = low, (low + high) / 2, high
        self.publish_point()
        self.fade.stop()
        self.alpha = 1.0
        if rows and enabled(self):
            self.fade.setStartValue(.35)
            self.fade.setEndValue(1.0)
            self.fade.start()
        self.redraw()

    def publish_point(self):
        self.inspected.emit(self.days[self.selected if self.selected is not None else next(reversed(self.days))]
                            if self.days else None)

    def select(self, offset):
        selected = offset if offset in self.days else None
        if selected != self.selected:
            self.selected = selected
            self.publish_point()
            self.redraw()

    def advance(self, value):
        if enabled(self):
            self.alpha = float(value)
        else:
            self.fade.stop()
            self.alpha = 1.0
        self.redraw()

    def redraw(self):
        invalidate_surface(self)
        self.update()

    def plot_bounds(self):
        font = QFont(self.font())
        font.setPixelSize(9)
        metrics = QFontMetrics(font)
        left = max(32, metrics.horizontalAdvance(mesos(self.ticks[-1])) + 14)
        return QRectF(self.rect()).adjusted(left, 12, -24, -22), font

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#1b2432'))
        painter.drawRoundedRect(QRectF(self.rect()), 6, 6)
        plot, font = self.plot_bounds()
        painter.setFont(font)
        if not self.days:
            painter.setPen(QColor('#a7b7cd'))
            text = self.series[-1] if self.series else 'Waiting for MesoWatch…'
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, text)
            return

        start, period, _, _ = self.series
        lo, _, hi = self.ticks

        def x(offset):
            return plot.left() + plot.width() * offset / (period - 1)

        def y(price):
            return plot.bottom() - plot.height() * (price - lo) / (hi - lo)

        for tick in self.ticks:
            level = y(tick)
            painter.setPen(QColor('#354358'))
            painter.drawLine(QPointF(plot.left(), level), QPointF(plot.right(), level))
            painter.setPen(QColor('#a7b7cd'))
            painter.drawText(QRectF(3, level - 7, plot.left() - 9, 14),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, mesos(tick))
        for offset in (0, period // 2, period - 1):
            painter.drawText(QRectF(x(offset) - 23, plot.bottom() + 5, 46, 12),
                             Qt.AlignmentFlag.AlignCenter, short_date(start + timedelta(days=offset)))

        selected = self.selected if self.selected is not None else next(reversed(self.days))
        painter.setPen(QColor('#5a6574'))
        painter.drawLine(QPointF(x(selected), plot.top()), QPointF(x(selected), plot.bottom()))
        painter.setOpacity(self.alpha)
        painter.setPen(QPen(QColor('#83b7d7'), 1.5))
        for offset, day in self.days.items():
            prior = self.days.get(offset - 1)
            if prior and min(day.count, prior.count) > SPARSE_SALES:
                painter.drawLine(QPointF(x(offset - 1), y(prior.median)), QPointF(x(offset), y(day.median)))
        painter.setPen(Qt.PenStyle.NoPen)
        for offset, day in self.days.items():
            painter.setBrush(QColor('#edcf9f' if offset == selected else '#9fc6dc'))
            radius = 2.6 if day.prices else 3.0
            for price in day.prices or (day.median,):
                painter.drawEllipse(QPointF(x(offset), y(price)), radius, radius)

    def mouseMoveEvent(self, event):
        if self.days:
            plot, _ = self.plot_bounds()
            if plot.width() > 0 and plot.adjusted(-5, -5, 5, 17).contains(event.position()):
                self.select(round((event.position().x() - plot.left()) / plot.width() * (self.series[1] - 1)))
            else:
                self.select(None)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.select(None)
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        if self.days and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Home, Qt.Key.Key_End):
            offsets = tuple(self.days)
            index = offsets.index(self.selected) if self.selected is not None else len(offsets) - 1
            if event.key() == Qt.Key.Key_Left:
                index = max(0, index - 1)
            elif event.key() == Qt.Key.Key_Right:
                index = min(len(offsets) - 1, index + 1)
            else:
                index = 0 if event.key() == Qt.Key.Key_Home else len(offsets) - 1
            self.select(offsets[index])
            event.accept()
        else:
            super().keyPressEvent(event)

    def hideEvent(self, event):
        self.fade.stop()
        self.alpha = 1.0
        super().hideEvent(event)


class PriceHistoryPanel(ItemMarketPanel):
    subject = 'price history'

    def __init__(self, item, service, *, selected=None):
        super().__init__(item, service, selected=selected)
        self.history = None
        self.period = 7
        self.first_range = True

    def build_content(self, content):
        self.body.setContentsMargins(3, 5, 3, 0)
        self.body.setSpacing(4)
        header = QHBoxLayout()
        header.setSpacing(4)
        self.title = label(bold=True)
        self.title.setToolTip('MesoWatch sales by UTC date. The chart shows daily medians and individual prices on sparse days when available.')
        header.addWidget(self.title, 1)
        self.periods = QButtonGroup(self)
        for days in (7, HISTORY_DAYS):
            button = QPushButton(f'{days}d')
            button.setCheckable(True)
            button.setAccessibleName(f'Last {days} days')
            button.setStyleSheet('QPushButton {font-size:10px;padding:2px 6px;min-height:14px;}'
                                 'QPushButton:checked {background:#3a495f;color:#f1dfbf;}')
            self.periods.addButton(button, days)
            header.addWidget(button)
        self.periods.idClicked.connect(self.set_period)
        self.body.addLayout(header)
        self.chart = SaleChart(content)
        self.chart.inspected.connect(self.inspect_day)
        self.body.addWidget(self.chart)
        self.detail = label(muted=True)
        self.detail.setWordWrap(False)
        self.detail.setFixedHeight(self.detail.fontMetrics().height() + 3)
        self.detail.setProperty('quietUpdates', True)
        self.body.addWidget(self.detail)

    def result(self, state):
        history = state.history
        missed = state.snapshot and history and history.checked_at < state.snapshot.checked_at
        return history, bool(state.error or missed)

    def set_period(self, days):
        self.period = days
        self.update_content(self.history, None)

    def reset_content(self):
        self.history = None
        self.period = 7
        self.first_range = True
        self.chart.set_series(None, 7, (), 'Waiting for MesoWatch…')

    def update_content(self, history, _now):
        self.history = history
        unit = 'set' if self.item.per_set else 'item'
        self.title.setText(f'Reported sales · per {unit}')
        through = history.through if history else None
        rows = history.days if history else ()
        older = bool(rows and (through - rows[0].date).days >= 7)
        if history and self.first_range:
            self.period = HISTORY_DAYS if older and (through - rows[-1].date).days >= 7 else 7
            self.first_range = False
        if not older:
            self.period = 7
        longer = self.periods.button(HISTORY_DAYS)
        longer.setEnabled(older)
        longer.setToolTip('Show 30 days' if older else 'No earlier sales reported in the available history.')
        self.periods.button(self.period).setChecked(True)
        start = through - timedelta(days=self.period - 1) if through else None
        visible = tuple(day for day in rows if day.date >= start) if start else ()
        if history:
            empty = 'No sales reported in this period.'
        elif self.service and self.service.loading(self.item):
            empty = 'Waiting for MesoWatch…'
        else:
            empty = 'No history available.'
        self.chart.set_series(start, self.period, visible, empty)

    def inspect_day(self, day):
        if day is None:
            self.detail.setText('')
            self.chart.setAccessibleDescription('')
            return
        count = '1 sale' if day.count == 1 else f'{day.count:,} sales'
        price = mesos(day.median)
        value = '' if day.count == 1 else 'median '
        caption = f'{short_date(day.date)} · {count} · {value}{price} mesos'
        self.detail.setText(caption)
        samples = ', '.join(mesos(price) for price in day.prices)
        self.chart.setAccessibleDescription(caption + (f'. Reported prices {samples}.' if samples else ''))
