"""Visible item-detail demand, with a compact panel for shop sightings."""
from math import ceil
from pathlib import Path
import time
from urllib.parse import quote
from shiboken6 import isValid

from PySide6.QtCore import QEvent, QSettings, QSignalBlocker, Qt, QTimer
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from . import LEGACY_APP_NAME
from .domain import age_text
from .market_listings import provider_id
from .motion import MotionLabel, enabled
from .smooth_scroll import SmoothScrollArea
from .listing_rows import ListingRow,ListingRows
from .shop_detail import listing_issue, seller_key
from .refresh_ui import RefreshButton


def label(value='', *, muted=False, bold=False):
    widget = MotionLabel(value)
    widget.setWordWrap(True)
    widget.setStyleSheet(f'background:transparent;border:0;font-size:10px;color:{"#a7b7cd" if muted else "#e4eaf3"};font-weight:{650 if bold else 400};')
    return widget


class ItemMarketPanel(SmoothScrollArea):
    subject = 'shop sightings'
    show_snapshot_age = False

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
        self.refresh_button = RefreshButton('' if self.show_snapshot_age else 'Refresh')
        self.refresh_button.setAccessibleName(f'Refresh {self.subject}')
        if not self.show_snapshot_age:
            self.refresh_button.setStyleSheet('QPushButton {font-size:10px;padding:2px 6px;min-height:14px;}')
        self.refresh_button.setEnabled(False)
        self.refresh_button.clicked.connect(self.request_refresh)
        if not self.show_snapshot_age:
            header.addWidget(self.refresh_button,0,Qt.AlignmentFlag.AlignTop)
        self.controls = header
        if not self.show_snapshot_age:
            self.body.addLayout(header)
        self.build_content(content)
        if self.show_snapshot_age:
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
                self.reset_activity()
                self.refresh_button.setDown(False)
                self.refresh_button.setEnabled(False)
        if active:self.refresh()

    def reset_activity(self):
        self.refresh_button.motion.reset()
        if hasattr(self,'chart'):
            self.chart.activity.reset()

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
            self.reset_activity()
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
        self.refresh_button.motion.set_busy(loading,failed=failed)
        if hasattr(self,'chart'):
            self.chart.activity.set_busy(loading,failed=failed)
        self.refresh_button.setEnabled(can_refresh)
        self.refresh_button.setToolTip(f'Refreshing {self.subject}…' if loading else
                                       f'Check again in {ceil(delay)} seconds.' if delay else
                                       f'Check MesoWatch for this item’s latest {self.subject}.')
        if delay:self.refresh_timer.start(ceil(delay*1000))
        # Reported sales and sightings share a fetch but validate independently.
        reason = state.error_message if self.show_snapshot_age and failed else ''
        if self.show_snapshot_age:
            self.status.setProperty('elideRight',bool(failed or self.width()<340))
        if data:
            checked = age_text(max(0,now-data.checked_at))
            status = f'Checked {checked} ago'
            published = age_text(max(0, now - data.published_at))
            tooltip = f'Source published {published} ago. Automatic refresh every 15 minutes.'
            if self.show_snapshot_age:
                tooltip += f' Snapshot {published} old.'
                if data.live:
                    live_age = age_text(max(0, now - data.live.published_at))
                    tooltip += f' Shop feed published {live_age} ago.'
            if loading:status += ' · refreshing…'
            elif reason:
                status = f'{reason} Showing listings checked {checked} ago.'
                tooltip = f'{status} {tooltip}'
            elif failed:status += ' · couldn’t refresh'
            self.status.setText(status)
            self.status.setToolTip(tooltip)
        else:
            self.status.setToolTip('')
            if loading:
                status = f'Looking up {self.subject}…'
            elif failed:
                status = reason or f'{self.subject.capitalize()} could not be refreshed.'
            else:
                status = f'{self.subject.capitalize()} unavailable.'
            self.status.setText(status)
            self.status.setToolTip(status)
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
    show_snapshot_age = True
    def __init__(self, item, service, *, source_requested=None, selected=None):
        super().__init__(item, service, selected=selected)
        self.source_requested = source_requested
        self.rows = []
        self.signature = self.filter_key = None
        self.page = None
        self.partial = False
        if hasattr(service, 'shop_changed'):
            service.shop_changed.connect(self._shop_changed)

    def build_content(self, content):
        self.note = label(muted=True)
        self.fixed = QWidget(self)
        self.fixed_layout = QVBoxLayout(self.fixed)
        self.fixed_layout.setContentsMargins(3,3,3,5)
        self.fixed_layout.setSpacing(4)
        self.fixed_layout.addLayout(self.controls)
        self.controls.insertWidget(0,self.note)
        self.status.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        self.status.setWordWrap(False)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        self.status.setFixedHeight(self.status.fontMetrics().height()+2)
        self.body.setContentsMargins(3,0,3,0)
        self.source = QPushButton('MesoWatch ↗')
        self.source.setObjectName('quiet')
        self.source.clicked.connect(self.visit_source)
        self.source.setStyleSheet('font-size:10px; padding:1px 3px; min-height:14px')
        self.fixed.show()
        toolbar = QHBoxLayout()
        toolbar.setSpacing(5)
        self.order = QComboBox()
        self.order.setAccessibleName('Sort listings')
        self.order.addItems(['Newest', 'Cheapest'])
        self.preferences = QSettings('LocalTools', LEGACY_APP_NAME)
        self._restore_order()
        self.order.currentTextChanged.connect(self._save_order)
        self.channel = QComboBox()
        self.channel.setAccessibleName('Filter channel')
        self.channel.addItem('All channels', None)
        arrow=(Path(__file__).parent/'resources/chevron-down.svg').as_posix()
        for box,width in ((self.order,90),(self.channel,110)):
            box.setMaximumWidth(width)
            box.setMinimumContentsLength(5)
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            box.setStyleSheet('QComboBox{font-size:11px; min-height:16px; padding:2px 5px;}'
                              'QComboBox::drop-down{border:none;width:18px;}'
                              f'QComboBox::down-arrow{{image:url("{arrow}");width:8px;height:5px;}}')
            toolbar.addWidget(box, 1)
            box.currentIndexChanged.connect(self._filter)
        toolbar.addStretch()
        toolbar.addWidget(self.refresh_button)
        toolbar.addWidget(self.source)
        self.fixed_layout.addLayout(toolbar)
        self.listing_view = ListingRows(content)
        self.listing_view.selected.connect(self._select_shop)
        self.listing_view.expanded.connect(self._show_selection)
        self.body.addWidget(self.listing_view)
        self.order.hide()
        self.channel.hide()

    def _place_controls(self):
        if not hasattr(self, 'fixed'):
            return
        self.source.setVisible(self.width() >= 330)
        # Keep room for the icon button even in embedded narrow views.
        width=self.width()-self.verticalScrollBar().sizeHint().width()-42
        self.order.setFixedWidth(max(56,min(90,round(width*.45))))
        self.channel.setFixedWidth(max(62,min(110,width-self.order.width())))
        caption='All channels' if self.channel.width()>=100 else 'All CH'
        if self.channel.itemText(0)!=caption:
            self.channel.setItemText(0,caption)
        height = max(self.fixed_layout.sizeHint().height(), self.fixed_layout.totalHeightForWidth(self.width()))
        if height != self.viewportMargins().top():
            self.setViewportMargins(0,height,0,0)
        self.fixed.setGeometry(0,0,self.width()-self.verticalScrollBar().sizeHint().width(),height)
        if hasattr(self,'listing_view'):
            self.listing_view.fit_available(max(1,self.height()-height))
        self.fixed.raise_()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self._place_controls()

    def _save_order(self, order):
        self.preferences.setValue('whereSeenOrder', order)

    def _restore_order(self):
        with QSignalBlocker(self.order):
            self.order.setCurrentIndex(int(self.preferences.value('whereSeenOrder') == 'Cheapest'))

    def _show_selection(self, top):
        if not self._selected() or not self.listing_view.selection:
            return
        # Use the same interruptible motion as the user's scroll wheel.
        bar = self.verticalScrollBar()
        target = min(bar.maximum(), self.listing_view.y() + top)
        if not enabled(self):
            bar.setValue(target)
            return
        wheel = self.smooth_wheel
        wheel.stop()
        wheel.target = float(target)
        wheel.animation.setStartValue(float(bar.value()))
        wheel.animation.setEndValue(wheel.target)
        wheel.animation.start()

    def _select_shop(self, row):
        if not self.service or not hasattr(self.service, 'request_shop'):
            return
        if row is None or not self._selected():
            self.service.cancel_shop(self)
            return
        if listing_issue(row):
            self.service.cancel_shop(self)
            self.listing_view.present(None, time.time())
            return
        self.service.request_shop(self, row.seller)
        self._shop_changed(seller_key(row.seller))

    def _shop_changed(self, key):
        if not self.built or not self._selected():
            return
        listing = self.listing_view.selection
        if listing and key == seller_key(listing.seller):
            self.listing_view.present(self.service.shop_for(listing.seller), time.time())

    def _filter(self):
        if self.built and self.page:
            self.smooth_wheel.stop()
            self.listing_view.collapse(instant=True)
            self._display(time.time())
            self.verticalScrollBar().setValue(0)

    def _display(self, now):
        offers = self.page.rows if self.page else ()
        channel = self.channel.currentData()
        order = self.order.currentIndex()
        rows = tuple(r for r in offers if channel is None or (r.channel or 0) == channel)
        if order == 1:
            rows = tuple(sorted(rows, key=lambda r:r.price))
        else:
            rows = tuple(sorted(rows, key=lambda r:-r.last_seen))
        if offers:
            count = len(rows)
            caption = f'{count:,} listing' + ('s' if count != 1 else '')
            if self.partial:
                total = self.page.expected_count
                if total and channel is None:
                    caption = f'{count:,} of {total:,} listings'
                caption += ' · loading…' if self.service.loading(self.item) else ' · incomplete'
            elif not self.page.page_order:
                caption += ' · older format'
            self.note.setText(caption)
        elif self.page:
            self.note.setText('No shop sightings reported for this item.')
        else:
            self.note.setText('Shop sightings are cached for 15 minutes.')
        self.note.setToolTip('Select a listing for its reported shop position. Shops can move or close.')
        if rows != self.signature:
            self.signature = rows
            self.rows = [ListingRow(row, self.item.per_set) for row in rows]
            for row in self.rows:
                row.update_age(now)
            self.listing_view.set_rows(self.rows)
        self.listing_view.refresh_ages(now)
        if self.listing_view.selection and hasattr(self.service, 'request_shop'):
            self._select_shop(self.listing_view.selection)

    def visit_source(self):
        if self.source_requested:
            self.source_requested('https://meso.watch/?item=' + quote(provider_id(self.item), safe=''))

    def reset_content(self):
        self.listing_view.collapse(instant=True)
        self.page = self.signature = self.filter_key = None
        self.rows = []
        self.listing_view.set_rows([])
        self._restore_order()
        self.channel.setCurrentIndex(0)
        self.verticalScrollBar().setValue(0)

    def update_content(self, snapshot, now):
        preview = self.service.preview_for(self.item) if not snapshot and hasattr(self.service, 'preview_for') else None
        self.partial = preview is not None
        if self.partial and not self.service.loading(self.item):
            state = self.service.state(self.item)
            delay = self.service.refresh_delay(self.item)
            retry = 'Refresh to retry' if delay == 0 else 'Retry when Refresh is available'
            reason = 'Timed out' if state.error == 'timeout' else 'Check incomplete'
            self.status.setText(reason if delay else f'{reason} · {retry}')
            self.status.setToolTip(f'{state.error_message} {retry}.')
        self.page = snapshot or preview
        offers = self.page.rows if self.page else ()
        self._restore_order()
        self.order.setVisible(bool(offers))
        self.channel.setVisible(bool(offers))
        channels = tuple(sorted({r.channel or 0 for r in offers}))
        if channels != self.filter_key:
            selected = self.channel.currentData()
            self.filter_key = channels
            self.channel.blockSignals(True)
            self.channel.clear()
            self.channel.addItem('All channels', None)
            for channel in channels:
                self.channel.addItem(f'CH {channel}' if channel else 'Unknown', channel)
            if selected in channels:
                self.channel.setCurrentIndex(1+channels.index(selected))
            self.channel.blockSignals(False)
        self._display(now)
        self._place_controls()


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
    def history_selected():
        return active() and card.tabs.currentWidget() is history

    if hasattr(getattr(market, 'snapshot', None), 'archive_published'):
        from .reference_history import ItemHistoryPanel
        history = ItemHistoryPanel(item, market, history_selected)
    else:
        history = PriceHistoryPanel(item, service, selected=history_selected)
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
