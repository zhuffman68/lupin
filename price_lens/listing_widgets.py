"""Visible item-detail demand, with a compact panel for shop sightings."""
from math import ceil
import time
from urllib.parse import quote
from shiboken6 import isValid

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .domain import age_text
from .market_listings import provider_id
from .motion import MotionLabel
from .smooth_scroll import SmoothScrollArea
from .listing_rows import ListingRow,ListingRows


def label(value='', *, muted=False, bold=False):
    widget = MotionLabel(value)
    widget.setWordWrap(True)
    widget.setStyleSheet(f'background:transparent;border:0;font-size:10px;color:{"#a7b7cd" if muted else "#e4eaf3"};font-weight:{650 if bold else 400};')
    return widget


class ItemMarketPanel(SmoothScrollArea):
    subject = 'shop sightings'

    def __init__(self, item, service, *, selected=None):
        super().__init__()
        self.item, self.service = item, service
        self.selected = selected or (lambda: True)
        self.allowed = True
        self.observing = False
        self.observed_window = None
        self.built = False
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.timer = QTimer(self)
        self.timer.setInterval(60000)
        self.timer.timeout.connect(self.refresh)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(self.refresh)
        if service:
            service.changed.connect(self.changed)

    def build_body(self):
        if self.built:return
        self.built=True
        content = QWidget()
        self.body = QVBoxLayout(content)
        self.body.setContentsMargins(3,7,3,0)
        self.body.setSpacing(6)
        header = QHBoxLayout()
        header.setSpacing(6)
        self.status = label(muted=True)
        header.addWidget(self.status,1)
        self.refresh_button = QPushButton('↻ Refresh')
        self.refresh_button.setAccessibleName(f'Refresh {self.subject}')
        self.refresh_button.setStyleSheet('QPushButton {font-size: 10px; padding: 2px 6px; min-height: 14px;}')
        self.refresh_button.setEnabled(False)
        self.refresh_button.clicked.connect(self.request_refresh)
        header.addWidget(self.refresh_button,0,Qt.AlignmentFlag.AlignTop)
        self.body.addLayout(header)
        self.build_content(content)
        self.body.addStretch()
        self.setWidget(content)

    def request_refresh(self):
        if self.service and self._selected():
            self.service.request_refresh(self)

    def _selected(self):
        # Explicit owner selection avoids creating base-class wrappers while
        # walking Qt's private stacked widgets during a live tab animation.
        return self.allowed and self.selected() and self.isVisible() and not self.window().isMinimized()

    def sync(self):
        if not isValid(self) or not isValid(self.timer):return
        active=self._selected()
        if active:self.build_body()
        observing = bool(self.service and active)
        if observing != self.observing:
            self.observing = observing
            self.service.set_interest(self,self.item if observing else None)
        if observing:
            self.timer.start()
        else:
            self.timer.stop()
            self.refresh_timer.stop()
            if self.built:
                self.refresh_button.setDown(False)
                self.refresh_button.setEnabled(False)
        if active:self.refresh()

    def set_active(self, active):
        self.allowed = bool(active)
        self.sync()

    def set_item(self,item):
        if item==self.item:return
        self.timer.stop()
        self.refresh_timer.stop()
        if self.observing and self.service:self.service.set_interest(self,None)
        self.observing = False
        self.item = item
        if self.built:
            self.refresh_button.setDown(False)
            self.reset_content()
        self.sync()

    def changed(self, identity):
        if identity == self.item.game_id:
            self.refresh()

    def result(self, state):
        return state.snapshot, bool(state.error)

    def refresh(self):
        if not self.built or not self._selected():return
        now = time.time()
        state = self.service.state(self.item) if self.service else None
        data, failed = self.result(state) if state else (None, False)
        loading = bool(self.service and self.service.loading(self.item))
        delay = self.service.refresh_delay(self.item) if state is not None and not loading else 0
        self.refresh_timer.stop()
        can_refresh = state is not None and not loading and delay == 0
        if not can_refresh and self.refresh_button.hasFocus():
            # Keep scrolling in place when the clicked button becomes disabled.
            self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.refresh_button.setEnabled(can_refresh)
        self.refresh_button.setToolTip(f'Check again in {ceil(delay)} seconds.' if delay else
                                       f'Check MesoWatch for this item’s latest {self.subject}.')
        if delay:self.refresh_timer.start(ceil(delay*1000))
        if data:
            checked = age_text(max(0,now-data.checked_at))
            status = f'Checked {checked} ago'
            if loading:status += ' · refreshing…'
            elif failed:status += ' · couldn’t refresh'
            self.status.setText(status)
            self.status.setToolTip(f'Source published {age_text(max(0,now-data.published_at))} ago. Automatic refresh every 15 minutes.')
        else:
            self.status.setToolTip('')
            if loading:
                status = f'Looking up {self.subject}…'
            elif failed:
                status = f'{self.subject.capitalize()} could not be refreshed.'
            else:
                status = f'{self.subject.capitalize()} unavailable.'
            self.status.setText(status)
        self.update_content(data, now)

    def showEvent(self,event):
        super().showEvent(event)
        if self.observed_window is not self.window():
            if self.observed_window:self.observed_window.removeEventFilter(self)
            self.observed_window = self.window()
            self.observed_window.installEventFilter(self)
        QTimer.singleShot(0,self.sync)

    def hideEvent(self,event):
        super().hideEvent(event)
        self.sync()

    def eventFilter(self,watched,event):
        if event.type() == QEvent.Type.WindowStateChange:
            QTimer.singleShot(0,self.sync)
        return super().eventFilter(watched,event)


class WhereSeenPanel(ItemMarketPanel):
    def __init__(self, item, service, *, source_requested=None, selected=None):
        super().__init__(item, service, selected=selected)
        self.source_requested = source_requested
        self.rows = []
        self.signature = None

    def build_content(self, content):
        self.note = label(muted=True)
        self.body.addWidget(self.note)
        self.listing_view = ListingRows(content)
        self.body.addWidget(self.listing_view)
        self.more = label('Showing up to 100 reported sightings.', muted=True)
        self.more.hide()
        self.body.addWidget(self.more)
        self.source = QPushButton('MesoWatch ↗')
        self.source.setObjectName('quiet')
        self.source.clicked.connect(self.visit_source)
        self.body.addWidget(self.source, 0, Qt.AlignmentFlag.AlignLeft)

    def visit_source(self):
        if self.source_requested:
            self.source_requested('https://meso.watch/?item=' + quote(provider_id(self.item), safe=''))

    def reset_content(self):
        self.rows = []
        self.signature = None
        self.listing_view.set_rows([])

    def update_content(self, snapshot, now):
        if snapshot:
            self.note.setText(('Items may have sold; stats unverified.' if self.item.equipment else 'Recent sightings; items may have sold.')
                              if snapshot.rows else 'No available shop sightings reported for this item.')
        else:
            self.note.setText('Shop sightings are cached for 15 minutes.')
        signature = snapshot.rows if snapshot else ()
        if signature != self.signature:
            self.signature = signature
            self.rows = [ListingRow(row, self.item.per_set) for row in signature]
            for row in self.rows:
                row.update_age(now)
            self.listing_view.set_rows(self.rows)
        self.more.setVisible(bool(snapshot and snapshot.more))
        self.listing_view.refresh_ages(now)


ITEM_TAB_STYLE = ('QWidget#itemDetailTabs,QWidget#itemDetailTabs QWidget{background:transparent;}'
                  'QTabWidget{background:transparent;} QTabWidget::pane{border:0;padding:0;}'
                  'QTabWidget QWidget{background:transparent;} QTabWidget::tab-bar{alignment:center;}'
                  'QTabBar::tab{font-size:10px;padding:6px 5px;margin:0 1px 0 0;border-radius:5px;color:#b5c3d6;}'
                  'QTabBar::tab:selected{background:#3a495f;color:#f1dfbf;} QScrollArea{border:0;}')


def add_market_panels(card, item, market, source_requested, active):
    from .sale_history_widgets import PriceHistoryPanel

    service = getattr(market, 'listings', None)
    seen = WhereSeenPanel(item, service, source_requested=source_requested,
                         selected=lambda: active() and card.tabs.currentWidget() is seen)
    history = PriceHistoryPanel(item, service, selected=lambda: active() and card.tabs.currentWidget() is history)
    card.where_seen, card.price_history = card.market_panels = (seen, history)
    card.tabs.addTab(seen, 'Where seen')
    card.tabs.addTab(history, 'History')


def sync_market_panels(card):
    for panel in getattr(card, 'market_panels', ()):
        panel.sync()


def add_fallback_panel(card, item, market, source_requested, *, active=lambda:True):
    """Exact catalog selections can show market detail without the database."""
    card.listing_item = item
    from .price_widgets import ItemDetailTabs
    card.tabs = ItemDetailTabs()
    card.tabs.setStyleSheet(ITEM_TAB_STYLE)
    for title, note in (('Overview','Item details are not in the local database.'),
                        ('Sources','Obtain sources are not in the local database.')):
        page = QWidget()
        body = QVBoxLayout(page)
        body.setContentsMargins(5,7,5,0)
        body.addWidget(label(note,muted=True))
        body.addStretch()
        card.tabs.addTab(page,title)
    add_market_panels(card, item, market, source_requested, active)
    card.tabs.currentChanged.connect(lambda *_: sync_market_panels(card))
    card.set_panel(card.tabs)
    card.tabs.fit_page()
