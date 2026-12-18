"""An item card's shared reference chart and explicitly opened sale reports."""
from datetime import datetime, timezone
from math import ceil
import time

from PySide6.QtCore import QEvent, QTimer
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from .background_job import LatestJob
from .listing_widgets import label
from .market_archive import DAY, read_reference_days, sample_amount, utc_day
from .motion import ContentArea
from .sale_history import SaleDay
from .sale_history_widgets import PriceHistoryPanel, RECENT_DAYS, SaleChart, add_range_buttons, chart_range, short_date
from .ui_components import mesos


class DailyReferencePanel(QWidget):
    def __init__(self, item, store, parent=None):
        super().__init__(parent)
        self.item, self.store = item, store
        self.active = False
        self.loaded = self.requested = self.failed = None
        self.history = ()
        self.notice = ''
        self.period = RECENT_DAYS
        self.today = self.live_at = None
        self.market_updater=None
        self.worker = LatestJob('lupin-history', self)
        self.worker.completed.connect(self.accept)
        self.destroyed.connect(self.worker.close)
        self.midnight = QTimer(self)
        self.midnight.setSingleShot(True)
        self.midnight.timeout.connect(lambda: self.sync(True))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 4, 3, 0)
        layout.setSpacing(4)
        header = QHBoxLayout()
        header.setSpacing(4)
        self.title = label(bold=True)
        self.title.setToolTip('One shared market reference per UTC date. Today uses the latest market publication.')
        header.addWidget(self.title, 1)
        self.periods = add_range_buttons(self, header, self.set_period)
        layout.addLayout(header)
        self.chart = SaleChart(self)
        self.chart.setAccessibleName('Daily market reference chart')
        self.chart.inspected.connect(self.inspect)
        layout.addWidget(self.chart, 1)
        self.detail = label(muted=True)
        self.detail.setWordWrap(False)
        self.detail.setFixedHeight(self.detail.fontMetrics().height() + 3)
        self.detail.setProperty('quietUpdates', True)
        self.detail.setProperty('elideRight', True)
        layout.addWidget(self.detail)

    def set_item(self, item):
        if item == self.item:
            return
        self.worker.cancel()
        self.chart.activity.reset()
        self.item = item
        self.loaded = self.requested = self.failed = None
        self.history = ()
        self.notice = ''
        self.period = RECENT_DAYS
        self.chart.set_series(None, 0, (), 'Loading shared prices…', animate=False)

    def set_period(self, period):
        self.period = period
        self.render()

    def sync(self, active):
        if not active:
            if self.active:
                self.worker.cancel()
                self.requested = None
                self.midnight.stop()
            self.active = False
            self.chart.activity.reset()
            return
        if not self.active:
            # A fresh visit can retry a failed archive read. Ordinary market
            # status/price updates during the same visit cannot spin the worker.
            self.failed = None
        self.active = True
        published = self.store.archive_published
        key = (self.item, published)
        if published and key not in (self.loaded, self.requested, self.failed):
            cache, item = self.store.cache, self.item
            self.requested = key
            self.worker.submit(lambda token: read_reference_days(cache, published, item, token.check))
        now = time.time()
        self.midnight.start(ceil(((utc_day(now) + 1) * DAY - now) * 1000) + 1)
        self.render()

    def accept(self, result):
        if not self.active or self.requested is None:
            return
        key, self.requested = self.requested, None
        if result.error is None:
            self.loaded, self.failed = key, None
            self.history = result.value
        else:
            self.failed = key
        self.render()

    def latest_point(self, now):
        quote = self.store.quote(self.item)
        if (quote is None or quote.published_at is None or utc_day(quote.published_at) != utc_day(now)
                or quote.uncertain or quote.period != '24h' or quote.sample_count < 1):
            return None, None
        price = sample_amount(quote.price, quote.observed_at, quote.published_at)
        if price is None:
            return None, None
        return SaleDay(self.today, price, quote.sample_count), quote.published_at

    def render(self):
        now = time.time()
        self.today = datetime.fromtimestamp(now, timezone.utc).date()
        old_stamp = self.live_at
        old_notice = self.notice
        today, self.live_at = self.latest_point(now)
        rows = tuple(day for day in self.history if day.date < self.today)
        if today:
            rows += (today,)
        unit = 'set' if self.item.per_set else 'item'
        self.title.setText(f'Daily market reference · per {unit}')
        start, span, visible = chart_range(rows, self.today, self.period, self.periods)
        failed = self.failed == (self.item, self.store.archive_published)
        self.chart.activity.set_busy(bool(self.requested or getattr(self.market_updater,'busy',False)),
                                     failed=bool(failed or getattr(self.market_updater,'error','')))
        self.notice = 'History read failed' if failed and visible else ''
        if visible:
            empty = ''
        elif failed:
            empty = 'Shared price history could not be read.'
        elif self.requested:
            empty = 'Loading shared prices…'
        else:
            empty = 'No daily reference for this item yet.'
        old = self.chart.series
        same_past = old and tuple(day for day in old[2] if day.date < self.today) == tuple(
            day for day in visible if day.date < self.today)
        self.chart.set_series(start, span, visible, empty, animate=not same_past)
        if self.chart.series is old and (self.live_at != old_stamp or self.notice != old_notice):
            self.chart.publish_point()

    def inspect(self, day):
        caption = ''
        if day:
            stamp = f'Today · as of {datetime.fromtimestamp(self.live_at, timezone.utc):%H:%M} UTC' if day.date == self.today else short_date(day.date)
            caption = f'{stamp} · {mesos(day.median)} mesos · {day.count:,} reports'
        if self.notice:
            caption = f'{self.notice} · {caption}' if caption else self.notice
        self.detail.setText(caption)
        self.detail.setToolTip(caption if self.notice else '')
        self.chart.setAccessibleDescription(caption)


class ItemHistoryPanel(QWidget):
    def __init__(self, item, market, selected):
        super().__init__()
        self.item, self.market, self.selected = item, market, selected
        self.allowed = True
        self.observed_window = None
        self.pages = None

    def build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 1, 0, 0)
        outer.setSpacing(3)
        buttons = QHBoxLayout()
        buttons.setSpacing(4)
        self.options = QButtonGroup(self)
        for index, name in enumerate(('Daily reference', 'Reported sales')):
            button = QPushButton(name)
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.setStyleSheet('QPushButton {font-size:10px;padding:2px 7px;min-height:15px;} '
                                 'QPushButton:checked {background:#3a495f;color:#f1dfbf;}')
            self.options.addButton(button, index)
            buttons.addWidget(button)
        buttons.addStretch()
        outer.addLayout(buttons)
        self.page_motion = ContentArea(self)
        body = QVBoxLayout(self.page_motion)
        body.setContentsMargins(0, 0, 0, 0)
        self.pages = QStackedWidget(self.page_motion)
        self.daily = DailyReferencePanel(self.item, self.market.snapshot)
        self.reported = PriceHistoryPanel(self.item, self.market.listings, selected=self.reports_selected)
        self.pages.addWidget(self.daily)
        self.pages.addWidget(self.reported)
        body.addWidget(self.pages)
        outer.addWidget(self.page_motion, 1)
        self.options.idClicked.connect(self.choose_source)
        self.pages.currentChanged.connect(self.sync)
        self.market.state_changed.connect(self.sync)

    def choose_source(self, index):
        if index == self.pages.currentIndex():
            return
        self.page_motion.begin()
        # Qt hides the departing page immediately. Its captured appearance can
        # finish the transition after that page has released its data interest.
        self.pages.setCurrentIndex(index)
        self.page_motion.complete()

    def is_selected(self):
        return self.allowed and self.selected() and self.isVisible() and not self.window().isMinimized()

    def reports_selected(self):
        return self.is_selected() and self.pages.currentWidget() is self.reported

    def set_active(self, active):
        self.allowed = bool(active)
        self.sync()

    def set_item(self, item):
        if item == self.item:
            return
        self.item = item
        if self.pages:
            self.page_motion.finish()
            self.daily.set_item(item)
            self.options.button(0).setChecked(True)
            self.pages.setCurrentIndex(0)
            self.reported.set_item(item)
        self.sync()

    def sync(self, *_):
        active = self.is_selected()
        if active and self.pages is None:
            self.build()
        if self.pages:
            if not active:
                self.page_motion.finish()
            self.daily.market_updater=getattr(self.market,'snapshot_updater',None)
            self.daily.sync(active and self.pages.currentWidget() is self.daily)
            self.reported.sync()
            self.fit_charts()

    def fit_charts(self):
        # Reserve the larger toolbar even on Daily so switching data sources
        # keeps the plot in the same space and never starts an outer scroll.
        if self.pages:
            height = max(94,min(300,self.height()-105))
            for panel in (self.daily, self.reported):
                chart = getattr(panel,'chart',None)
                if chart and chart.maximumHeight()!=height:
                    chart.setFixedHeight(height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_charts()

    def showEvent(self, event):
        super().showEvent(event)
        if self.observed_window is not self.window():
            if self.observed_window:
                self.observed_window.removeEventFilter(self)
            self.observed_window = self.window()
            self.observed_window.installEventFilter(self)
        QTimer.singleShot(0, self.sync)

    def hideEvent(self, event):
        super().hideEvent(event)
        self.sync()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.WindowStateChange:
            QTimer.singleShot(0, self.sync)
        return super().eventFilter(watched, event)
