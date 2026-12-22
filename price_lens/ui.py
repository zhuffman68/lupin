from pathlib import Path
import time

from PySide6.QtCore import QEvent, QPoint, QRect, Qt, QTimer, QSettings, QSignalBlocker, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QCursor
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from .capture import PixelReader, pointer_in_shop
from .reader_request import SubmittedRequest
from .domain import DEFAULT_TTL, WORLD, asking_price, compare, age_text, key as identity_key, number
from .service import PriceService
from .price_status import listing_text, reference_status
from .market_lookup import market_lookup, market_lookup_reason
from .item_identity import same_artwork
from .overlay import Overlay
from .hotkeys import HotkeyManager
from .ui_components import DisplayPicker, display_labels, price_card, mesos
from .widget_lifetime import retire_widget
from .tray import TrayController
from .experience_ui import ExperiencePanel
from .platform_paths import data_directory
from .search import PriceSearch
from .item_cards import item_caption,item_record,make_item_card,matches_item_card
from .reference_details import EntryDetails
from .motion import AnimatedTabs, CardArea, MotionLabel,StableScrollArea
from .price_views import PriceViews
from .movers_ui import TopMovers
from .smooth_scroll import SmoothScrollArea
from .fonts import interface_family
from .branding import Brand
from .price_observations import PriceObservations
from .shop_source import capture_proof,proof_state
from .shop_browsing import ShopBrowsing
from .tooltip_geometry import description_bounds, still_present, TooltipReference,native_panel
from .tooltip_names import name_key
from .tooltip_association import TooltipAssociation,association_state
from .tooltip_source import capture_title
from .shop_dialog import ShopPriceEntry
from .owned_capture import OwnedCapture, SharedDisplayCheck
from .overlay_layout import PICKUP_KEY, tracking_rows
from .pickup_art import PickupArtwork
from .thumbnails import ThumbnailCache
from .reference_media import ReferenceMedia
from shiboken6 import isValid
from .shortcut_defaults import load as load_shortcuts, label as shortcut_label
from . import window_size
from .refresh_ui import RefreshMotion
from .capture_platform import uses_system_picker
from .window_policy import NormalWindow, is_maximize_message
from .tls import catalog_error_text
from .watchlist import Watchlist, WatchEncounters
from .reference_service import ReferenceService
from .reference_ui import DatabasePanel
from .recent_items import RecentItems,ActiveCards
from . import price_row
from .update_service import UpdateService
from .weekly_usage import WeeklyUsage
from .update_ui import UpdateDialog
from .settings_ui import SettingsDialog
from .update_attention import UpdateSettingsButton
from . import APP_NAME, LEGACY_APP_NAME,__version__

COLORS = {"green": "#86ceac", "red": "#ed9394", "amber": "#e4bd7b", "blue": "#9ebde3", "muted": "#98a3b1"}


def label(text="", style="", wrap=False):
    widget = MotionLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    if style:
        widget.setStyleSheet(style)
    return widget


class CropCanvas(QLabel):
    def __init__(self, image):
        super().__init__()
        self.original = image
        self.preview = QPixmap.fromImage(image).scaled(1000, 650, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.setFixedSize(self.preview.size())
        self.begin = None
        self.end = None

    def mousePressEvent(self, event):
        self.begin = event.position().toPoint()
        self.end = self.begin
        self.update()

    def mouseMoveEvent(self, event):
        if self.begin is not None:
            self.end = event.position().toPoint()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.preview)
        if self.begin is not None and self.end is not None:
            painter.setPen(QPen(QColor("#f2c982"), 2))
            painter.setBrush(QColor(242, 201, 130, 35))
            painter.drawRect(QRect(self.begin, self.end).normalized())

    def selection(self):
        if self.begin is None or self.end is None:
            return None
        rect = QRect(self.begin, self.end).normalized().intersected(self.rect())
        if rect.width() < 25 or rect.height() < 25:
            return None
        ratio_x, ratio_y = self.original.width() / self.width(), self.original.height() / self.height()
        return QRect(int(rect.x() * ratio_x), int(rect.y() * ratio_y), int(rect.width() * ratio_x), int(rect.height() * ratio_y))


class LensWindow(QMainWindow):
    closed = Signal()

    # Widgets retain their existing view-facing names; the accepted observation
    # state lives in one controller rather than a second set of window fields.
    rows=property(lambda self:self.observations.rows,lambda self,value:setattr(self.observations,'rows',value))
    catalog=property(lambda self:self.observations.catalog,lambda self,value:setattr(self.observations,'catalog',value))
    identity_candidates=property(lambda self:self.observations.identity_candidates,
        lambda self,value:setattr(self.observations,'identity_candidates',value))
    shop_rows=property(lambda self:self.observations.shop_rows)
    shop_open=property(lambda self:self.observations.shop_open,lambda self,value:setattr(self.observations,'shop_open',value))
    shop_tooltip_rect=property(lambda self:self.observations.shop_tooltip_rect,
        lambda self,value:setattr(self.observations,'shop_tooltip_rect',value))
    shop_description=property(lambda self:self.observations.shop_description,
        lambda self,value:setattr(self.observations,'shop_description',value))
    shop_description_proof=property(lambda self:self.observations.shop_description_proof,
        lambda self,value:setattr(self.observations,'shop_description_proof',value))

    def __init__(self, root, cache_path, snapshot=None, auto_capture=False, kde_capture=False):
        super().__init__()
        self.observations=PriceObservations(thumbnail_image=lambda identity:self.thumbnails.image(identity))
        self.root = Path(root)
        self.setWindowTitle(APP_NAME)
        self.catalog = None
        self.catalog_loading = True
        self.catalog_error = ""
        self.capture_error = ""
        self.overlay_warning = ""
        self.last_diagnostic = ""
        self.setup_notice = ""
        self.first_price_seen = False
        self.starting_at = 0.0
        self.session_available = False
        self.card_sightings=ActiveCards(self)
        self.spare_detail_card=None
        self.spare_shop_cards=[]
        self.card_sightings.changed.connect(self.render)
        self.tooltip_reference=TooltipReference()
        self.tooltip_context=None
        self.shop_price_entry=ShopPriceEntry()
        self.tooltip_names=self.observations.tooltip_names
        self.quotes = {}
        self.quote_generation = None
        self.errors = {}
        self.mode = "idle"
        self.snapshot_path = snapshot
        self.last_screen = 0
        self.last_identified_at=0.0
        self.ocr_ms = None
        self.overlay = Overlay(root, self)
        if hasattr(self.overlay,'status'):self.overlay.status.connect(self.on_overlay_status)
        if hasattr(self.overlay,'painted'):self.overlay.painted.connect(self.on_overlay_painted)
        self.screens = sorted(QApplication.screens(), key=lambda screen: (screen.geometry().x(), screen.geometry().y()))
        self.owned_capture=OwnedCapture()
        self.shared_display = SharedDisplayCheck()
        self.screen_index = None
        self.capture_starting = False
        self.capture_kind = "kde" if kde_capture else "portal"
        self.keep_capture = False
        self.closing = False
        self.update_quit_prompt = None
        self.settings = QSettings("LocalTools", LEGACY_APP_NAME)
        self.weekly_usage = WeeklyUsage(self.settings, self)
        self.watchlist = Watchlist(self.settings, self)
        self.watch_encounters = WatchEncounters()
        window_size.restore(self, self.settings)
        self.normal_window = NormalWindow(self)
        shortcuts=load_shortcuts(self.settings)
        self.first_price_seen = self.settings.value("first-price-seen", False, type=bool)
        self.labels_enabled = self.settings.value("show-prices", True, type=bool)
        self.settings.setValue("keep-on-top", False)
        self.minimize_to_tray = self.settings.value("minimize-to-tray", True, type=bool)
        self.auto_game_area = self.settings.value("auto-game-area", True, type=bool)
        self.exp_enabled = False
        self.exp_overlay = self.settings.value("exp-overlay", True, type=bool)
        self.meso_overlay = self.settings.value('meso-overlay',self.exp_overlay,type=bool)
        self.settings.setValue('meso-overlay',self.meso_overlay)
        self.pickup_overlay = self.settings.value('pickup-overlay', False, type=bool)
        self.exp_display = self.settings.value("exp-display", "percent")
        if self.exp_display not in ("percent","raw","both"):self.exp_display = "percent"
        self.reduce_motion = self.settings.value("reduce-motion", False, type=bool)
        QApplication.instance().setProperty("reduceMotion", self.reduce_motion)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, False)
        self.ttl = DEFAULT_TTL
        self.hotkey_sequence = shortcuts['prices']
        self.hotkey_description = self.settings.value("hotkey-description", "")
        self.hotkey_status = ""
        self.hotkey_dialog_open = False
        self.hotkeys = HotkeyManager(self)
        self.hotkey_enabled = self.settings.value("hotkey-enabled", True, type=bool)
        self.hotkeys.activated.connect(self.on_hotkey)
        self.hotkeys.changed.connect(self.on_hotkey_changed)
        self.hotkeys.status.connect(self.on_hotkey_status)
        self.exp_sequence=shortcuts['exp']
        self.exp_hotkey_description=self.settings.value("exp-hotkey-description",self.exp_sequence)
        self.exp_hotkeys=HotkeyManager(self)
        self.exp_hotkeys.activated.connect(self.on_exp_hotkey)
        self.exp_hotkeys.changed.connect(self.on_exp_hotkey_changed)
        self.exp_hotkeys.status.connect(self.on_hotkey_status)
        self.prices_enabled=True
        self.pending_exp_start=False
        self.hotkeys.action='toggle-prices'
        self.exp_hotkeys.action='toggle-exp'
        if self.hotkeys.portal:
            # Portal callbacks run on its D-Bus thread. Emit Qt signals so every
            # feature action and description update arrives on the GUI thread.
            self.hotkeys.actions={
                'toggle-prices':{'key':self.hotkey_sequence,'description':'Pause or resume Lupin prices',
                                 'activate':self.hotkeys.activated.emit,'changed':self.hotkeys.changed.emit},
                'toggle-exp':{'key':self.exp_sequence,'description':'Start, pause or resume tracking',
                              'activate':self.exp_hotkeys.activated.emit,'changed':self.exp_hotkeys.changed.emit},
            }
        self.hover_enabled = self.settings.value("tooltip-prices", True, type=bool)
        self.tooltip_result = None
        self.service = PriceService(cache_path, self)
        self.image_cache=ReferenceMedia(data_directory()/'reference-images-v1',self)
        self.pickup_artwork = PickupArtwork(self.image_cache, self)
        self.thumbnails=ThumbnailCache(Path(cache_path).parent/'item-thumbnails-v1',self,media=self.image_cache)
        self.reference=ReferenceService(data_directory()/'reference-v1.sqlite',self)
        self.reference.changed.connect(self.update_database_settings)
        self.service.refresh_snapshot = True
        self.reader = PixelReader(root, self)
        self.shop_browsing = getattr(self.reader, 'shop_browsing', None)
        if self.shop_browsing is None:
            self.shop_browsing = ShopBrowsing(parent=self.reader)
            self.reader.shop_browsing = self.shop_browsing
        self.observations.browsing=self.shop_browsing
        self.shop_browsing.resolve_identity = self.observations.shop_identity
        self.reader.shop_exclusions = lambda:self.shop_source_exclusions(self.shop_tooltip_rect)
        self.reader.shop_context_provider = self.effective_shop_context
        self.reader.shop_name_recovery_needed = self.needs_shop_name_read
        if hasattr(self.reader, 'shop_viewport_changed'):
            self.reader.shop_viewport_changed.connect(self.on_shop_viewport_changed)
        if hasattr(self.reader,'npc_shop_changed'):
            self.reader.npc_shop_changed.connect(self.on_npc_shop_changed)
        self.reader.exclude_regions=self.pickup_capture_exclusions
        self.reader.annotation_regions=self.annotation_exclusions
        self.reader.auto_enabled = self.auto_game_area
        self.reader.tooltip_enabled = self.hover_enabled and self.labels_enabled and self.prices_enabled
        self.reader.experience_enabled = self.exp_enabled
        self.overlay.pointer.connect(self.on_pointer)
        self.reader.reading.connect(self.on_reading)
        self.reader.status.connect(self.show_status)
        self.reader.image_ready.connect(self.on_image)
        self.reader.area_changed.connect(self.on_area_changed)
        self.reader.experience.connect(self.on_experience)
        self.service.catalog_ready.connect(self.on_catalog)
        self.service.quote_ready.connect(self.on_quote)
        self.service.error.connect(self.on_error)
        self.service.state_changed.connect(self.on_price_state, Qt.ConnectionType.QueuedConnection)

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(16, 10, 16, 12)
        layout.setSpacing(10)
        heading = QHBoxLayout()
        self.brand = Brand(self.root,self)
        heading.addWidget(self.brand,1)
        heading.addStretch()
        self.shortcuts_button=QPushButton("Hotkeys…")
        self.shortcuts_button.setObjectName('ghost')
        self.shortcuts_button.clicked.connect(self.configure_shortcuts)
        self.settings_button = UpdateSettingsButton()
        self.settings_button.setObjectName('ghost')
        self.settings_button.clicked.connect(self.open_settings)
        corner=QVBoxLayout();corner.setSpacing(4);corner.setContentsMargins(0,0,0,0)
        corner.addWidget(self.settings_button,0,Qt.AlignmentFlag.AlignRight)
        corner.addWidget(self.shortcuts_button,0,Qt.AlignmentFlag.AlignRight)
        corner.addStretch();heading.addLayout(corner)
        layout.addLayout(heading)
        layout.addWidget(label("Tools for MapleStory Classic World", "color: #a6b1bf; font-size: 11px", True))

        self.setup_frame = QFrame()
        self.setup_frame.setObjectName("setup")
        setup = self.capture_setup = QVBoxLayout(self.setup_frame)
        setup.setContentsMargins(12, 12, 12, 12)
        setup.setSpacing(8)
        self.status_badge = label("Choose a display", "color: #e4bd7b; font-weight: 650; font-size: 13px")
        self.status_badge.setWordWrap(True)
        self.status_badge.setMinimumHeight(36)
        capture_header = self.capture_header = QHBoxLayout()
        capture_header.addWidget(self.status_badge,1)
        setup.addLayout(capture_header)
        self.setup_details = QWidget()
        setup_details = QVBoxLayout(self.setup_details)
        setup_details.setContentsMargins(0,4,0,0)
        setup_details.setSpacing(8)
        self.monitor = DisplayPicker()
        self.monitor.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.monitor.setMinimumContentsLength(12)
        self.monitor.setAccessibleName("Display containing Classic World")
        selected = self.settings.value("monitor-name", "")
        saved_screen_selected = False
        primary = QApplication.primaryScreen()
        self.screen_index = self.screens.index(primary) if primary in self.screens else 0 if self.screens else None
        for index, (screen, description) in enumerate(zip(self.screens, display_labels(self.screens))):
            self.monitor.addItem(description, index)
            self.monitor.setItemData(index, screen.name(), Qt.ItemDataRole.ToolTipRole)
            if selected and selected == screen.name():
                self.screen_index = index
                saved_screen_selected = True
        self.monitor.setCurrentIndex(self.screen_index if self.screen_index is not None else -1)
        self.monitor.setPlaceholderText("No displays available")
        self.monitor.currentIndexChanged.connect(self.set_screen)
        capture_header.addWidget(self.monitor,1)
        actions = self.capture_actions = QHBoxLayout()
        self.share = QPushButton("Start reading")
        self.share.setObjectName("captureToggle")
        self.share.clicked.connect(self.toggle_capture)
        actions.addWidget(self.share, 1)
        self.cancel_setup = QPushButton("Cancel setup")
        self.cancel_setup.clicked.connect(self.cancel_capture_setup)
        self.cancel_setup.setVisible(False)
        actions.addWidget(self.cancel_setup)
        setup.addLayout(actions)
        self.capture_info = label("Choose a display to enable Start reading.", "color: #bbc4cf; font-size: 11px", True)
        setup_details.addWidget(self.capture_info)
        self.recovery_button = QPushButton()
        self.recovery_button.setObjectName("quiet")
        self.recovery_button.clicked.connect(self.recover)
        self.recovery_button.setVisible(False)
        setup_details.addWidget(self.recovery_button, 0, Qt.AlignmentFlag.AlignLeft)
        setup.addWidget(self.setup_details)
        layout.addWidget(self.setup_frame)

        self.scroll = StableScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.cards = QWidget()
        self.cards_stack=QVBoxLayout(self.cards)
        self.cards_stack.setContentsMargins(0,0,0,0);self.cards_stack.setSpacing(0)
        self.card_area=CardArea(self.cards)
        self.card_area.frame_target=self.description_frame
        self.card_area.frame_items=self.screen_card_frames
        card_content=QVBoxLayout(self.card_area.content);card_content.setContentsMargins(0,0,0,0);card_content.setSpacing(8)
        self.screen_heading=label('',price_row.HEADING)
        self.screen_heading.hide()
        card_content.addWidget(self.screen_heading)
        self.card_list=QWidget(self.card_area.content);card_content.addWidget(self.card_list)
        self.cards_layout = QVBoxLayout(self.card_list)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(price_row.GAP)
        self.cards_stack.addWidget(self.card_area)
        self.recent_items=RecentItems(self.cards,watchlist=self.watchlist)
        self.cards_stack.addWidget(self.recent_items)
        self.cards_stack.addStretch()
        self.scroll.setWidget(self.cards)
        self.recent_items.bind_page(self.scroll)
        self.exp_panel = ExperiencePanel(data_directory()/"exp-sessions.sqlite", parent=self, pickup_media=self.image_cache)
        self.exp_panel.journal_store=self.reference.store
        if hasattr(self.reader,'metrics'):self.exp_panel.metrics=self.reader.metrics
        if hasattr(self.reader,'pickup_status'):self.reader.pickup_status.connect(self.exp_panel.set_pickup_issue)
        self.exp_panel.tracking_epoch_changed.connect(lambda epoch:setattr(self.reader,'tracking_epoch',epoch))
        self.reader.tracking_epoch=self.exp_panel.tracking_epoch
        self.exp_panel.enabled_changed.connect(self.set_exp_enabled)
        self.exp_panel.changed.connect(self.on_experience_changed)
        self.exp_panel.overlay_changed.connect(self.set_exp_overlay)
        self.exp_panel.meso_overlay_changed.connect(self.set_meso_overlay)
        self.exp_panel.overlay_check.blockSignals(True)
        self.exp_panel.overlay_check.setChecked(self.exp_overlay)
        self.exp_panel.overlay_check.blockSignals(False)
        self.exp_panel.meso_overlay_check.blockSignals(True)
        self.exp_panel.meso_overlay_check.setChecked(self.meso_overlay)
        self.exp_panel.meso_overlay_check.blockSignals(False)
        self.exp_panel.pickup_overlay_check.setChecked(self.pickup_overlay)
        self.exp_panel.pickup_overlay_changed.connect(self.set_pickup_overlay)
        self.tabs = AnimatedTabs()
        self.prices_page = QWidget()
        self.prices_page.setProperty('motionLayoutBoundary',True)
        prices_layout = QVBoxLayout(self.prices_page)
        prices_layout.setContentsMargins(0,0,0,0)
        prices_layout.setSpacing(0)
        self.card_views = {}
        self.tabs.addTab(self.prices_page, "Prices")
        self.movers_button = QPushButton('Top Movers')
        self.movers_button.setObjectName('moversToggle')
        self.movers_button.setCheckable(True)
        self.regular_prices=QWidget()
        regular_layout=QVBoxLayout(self.regular_prices)
        regular_layout.setContentsMargins(0,0,0,0)
        regular_layout.setSpacing(0)
        self.search_panel = PriceSearch(self,inline_detail=False,movers_button=self.movers_button,
                                       body_layout=regular_layout)
        self.search_panel.market_refresh_requested.connect(self.refresh_market)
        self.recent_items.chosen.connect(self.search_panel.select_recent)
        self.recent_items.changed.connect(self.update_shop_thumbnails)
        self.recent_items.clear_button.clicked.connect(self.render)
        self.search_panel.set_watchlist(self.watchlist)
        self.watchlist.changed.connect(self.on_watchlist_changed)
        self.search_panel.ttl = self.ttl
        self.search_panel.item_selected.connect(self.on_search_item)
        self.search_panel.context_for=self.item_gui_context
        self.search_panel.source_requested.connect(self.open_source)
        self.search_panel.set_thumbnails(self.thumbnails)
        self.thumbnails.ready.connect(self.on_shop_thumbnail)
        self.search_panel.catalog_retry.connect(self.retry_catalog)
        prices_layout.addWidget(self.search_panel)
        self.top_movers = TopMovers()
        self.top_movers.set_thumbnails(self.thumbnails)
        self.top_movers.chosen.connect(self.open_mover)
        self.top_movers.images_changed.connect(self.update_shop_thumbnails)
        self.price_content=PriceViews(self.search_panel.detail_scroll,self.scroll)
        self.price_content.frame_target=self.selected_detail_frame
        self.onscreen_button=self.price_content.switch_button
        regular_layout.addSpacing(8)
        regular_layout.addWidget(self.price_content,1)
        movers_page=QWidget()
        movers_layout=QVBoxLayout(movers_page)
        movers_layout.setContentsMargins(0,8,0,0)
        movers_layout.addWidget(self.top_movers)
        self.price_routes=AnimatedTabs()
        self.price_routes.tabBar().hide()
        self.price_routes.animation.setDuration(130)
        self.price_routes.addTab(self.regular_prices,'Price results')
        self.price_routes.addTab(movers_page,'Top Movers')
        self.updating_price_layout=False
        self.movers_button.toggled.connect(self.update_price_layout)
        self.price_content.view_changed.connect(self.update_price_layout)
        self.price_content.movers_requested.connect(lambda:self.movers_button.setChecked(True))
        self.search_panel.query_changing.connect(self.price_content.select_detail)
        self.search_panel.query_changing.connect(self.leave_movers)
        prices_layout.addWidget(self.price_routes,1)
        self.search_panel.detail_changing.connect(self.price_content.begin)
        self.search_panel.active_changed.connect(self.update_price_layout)
        self.search_panel.reference_changed.connect(self.price_content.queue_refresh)
        self.search_panel.watched_items.visible_changed.connect(self.update_price_layout)
        self.search_tab_index=0
        self.exp_scroll = SmoothScrollArea()
        self.exp_scroll.setWidgetResizable(True)
        self.exp_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.exp_scroll.setWidget(self.exp_panel)
        self.exp_tab_index = self.tabs.addTab(self.exp_scroll, "Training")
        self.exp_panel.set_presentation_active(False)
        self.database_panel=DatabasePanel(self.reference,data_directory()/'reference-images-v1',self,media=self.image_cache)
        self.database_panel.set_watchlist(self.watchlist)
        self.database_panel.set_market(self.service,self.ttl)
        self.database_panel.source_requested.connect(self.open_source)
        self.database_panel.return_requested.connect(lambda:self.tabs.setCurrentIndex(self.search_tab_index))
        self.database_tab_index=self.tabs.addTab(self.database_panel,'Database')
        self.reference_catalog_signature=None
        self.standard_items = {}
        self.search_panel.set_reference(self.reference,self.database_panel.media,self.service)
        self.search_panel.reference_requested.connect(self.open_reference_entry)
        self.search_panel.reference_changed.connect(self.update_reference_context)
        self.reference.extra.updated.connect(self.on_card_reference_updated)
        self.reference.sources.updated.connect(self.on_card_reference_updated)
        self.image_cache.ready.connect(self.on_card_reference_image)
        self.pickup_artwork.changed.connect(self.on_pickup_overlay_image)
        self.database_panel.external_demand=self.price_reference_demand
        self.reference.updated.connect(self.on_reference_data)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        layout.addWidget(self.tabs, 1)
        self.shortcut_footer = label('', 'color:#d8e2ef;font-size:12px;font-weight:650')
        self.shortcut_footer.setMinimumHeight(24)
        self.shortcut_footer.setAccessibleName('Current tab keyboard shortcut')
        layout.addWidget(self.shortcut_footer)
        self.update_shortcut_footer()
        self.notice = label("");self.notice.hide()
        prices_layout.addWidget(self.notice)
        self.status_label = label("", "color: #939eac; font-size: 10px", True)
        self.status_label.setVisible(False)
        self.setCentralWidget(body)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #171c25; color: #dce1e8; font-family: 'INTERFACE_FONT'; font-size: 12px; }
            QLabel { background: transparent; }
            QPushButton { background:#252e3d;border:1px solid #3a475b;border-radius:7px;padding:7px 12px;min-height:16px;font-weight:500; }
            QComboBox, QKeySequenceEdit { background: #252d3b; border: 1px solid #354052; border-radius: 6px; padding: 7px 9px; }
            QPushButton:hover { background: #323c4c; border-color: #927b58; }
            QPushButton:pressed { background: #404655; }
            QPushButton:disabled { background: #202630; border-color: #2c333e; color: #727c8b; }
            QPushButton#primary { background: #d9ad66; color: #231e16; border-color: #d9ad66; font-weight: 650; }
            QPushButton#primary:hover { background: #ebc483; }
            QPushButton#primary:disabled { background: #2b303a; color: #828b97; border-color: #39414e; }
            QPushButton#captureToggle { background: #d9ad66; color: #231e16; border-color: #d9ad66; font-weight:650; }
            QPushButton#captureToggle:hover { background: #ebc483; }
            QPushButton#captureToggle:disabled { background:#2b303a; color:#828b97; border-color:#39414e; }
            QPushButton#quiet { background: transparent; border: 0; color: #b1bac7; padding: 5px 2px; text-align: left; }
            QPushButton#quiet:hover { color: #ebc483; }
            QPushButton#ghost { background:transparent;border-color:transparent;color:#b4c0d0;padding:5px 8px; }
            QPushButton#ghost:hover { background:#273244;border-color:#3c4a60;color:#edcf9e; }
            QPushButton#moversToggle:checked { background:#403525;border-color:#a68859;color:#f0d7a4; }
            QCheckBox { color: #b5bfcc; padding: 3px 0; }
            QCheckBox:hover, QCheckBox:checked { color:#f0deb9; }
            QCheckBox::indicator { width:16px;height:16px;border:1px solid #687991;border-radius:4px;background:#1b2534; }
            QCheckBox::indicator:hover { border-color:#e2b66d;background:#303748; }
            QCheckBox::indicator:checked { background:#d9ad66;border-color:#f0ca8d;image:url(CHECK_ICON); }
            QCheckBox::indicator:checked:hover { background:#edc482; }
            QCheckBox::indicator:disabled { background:#242c37;border-color:#3e4856; }
            QCheckBox::indicator:checked:disabled { background:#746447;border-color:#9b8358; }
            QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }
            QFrame#card, QFrame#setup { background: #202734; border: 1px solid #303b4b; border-radius: 9px; }
            QFrame#card[clickableItem="true"]:hover { background:#253143; border-color:#54657b; }
            QFrame#card QLabel, QFrame#setup QLabel, QWidget#displayMap { background: transparent; border: none; }
            QScrollBar:vertical { background: #171c25; width: 6px; }
            QScrollBar::handle:vertical { background: #455064; border-radius: 3px; min-height: 20px; }
            QTabWidget::pane { border: 0; padding-top: 6px; }
            QTabBar::tab { background: transparent; color: #96a4b8; border: 0; border-radius: 6px; padding: 8px 18px; margin: 0 4px 3px 0; }
            QTabWidget::tab-bar { alignment: center; }
            QTabBar::tab:selected { background: #303d51; color: #f1e1c6; }
            QTabBar::tab:hover:!selected { background: #222d3d; color: #dce4ef; }
        """)
        self.setStyleSheet(self.styleSheet().replace('INTERFACE_FONT',interface_family()).replace('CHECK_ICON',str(Path(__file__).parent/'resources/check.svg').replace('\\','/')))
        self.exp_panel.set_display(self.exp_display)
        self.overlay.reduce_motion = self.reduce_motion
        self.updates=UpdateService(self.root,data_directory()/'updates-v1',self.settings,self)
        self.updates.changed.connect(self.update_update_status)
        self.updates.available.connect(self.on_update_available)
        self.updates.notice.connect(lambda title,message:self.tray.update_notice(title,message))
        self.updates.restart_requested.connect(self.install_update_restart)
        self.update_dialog=None
        self.build_settings()
        self.tray = TrayController(self)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.updates.start()
        self.service.start()
        self.reference.start()
        if snapshot:
            QTimer.singleShot(300, lambda: self.load_screenshot(snapshot))
        elif (auto_capture or kde_capture) and saved_screen_selected and self.screen_index is not None:
            QTimer.singleShot(500, self.start_kde if kde_capture else self.start_capture)
        self.render()
        QApplication.instance().screenAdded.connect(self.refresh_monitors)
        QApplication.instance().screenRemoved.connect(self.refresh_monitors)
        self.watch_display_geometry()
        if QApplication.platformName() != "offscreen":
            QTimer.singleShot(700, self.initialize_hotkey)

    def build_settings(self):
        self.settings_dialog = SettingsDialog(self)
        self.update_database_settings()

    def open_settings(self):
        self.update_capture_controls()
        self.update_database_settings()
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def update_update_status(self):
        if self.update_quit_prompt is not None and not self.updates.installation_pending:
            self.update_quit_prompt.reject()
        if not hasattr(self,'settings_button'):return
        self.settings_button.set_update_available(self.updates.offer)
        if hasattr(self,'tray'):self.tray.update()

    def on_update_available(self,version):
        if hasattr(self,'tray'):self.tray.update_available(version)

    def open_updates(self):
        self.tray.restore()
        if self.update_dialog is None:self.update_dialog=UpdateDialog(self.updates,self)
        self.update_dialog.show();self.update_dialog.raise_();self.update_dialog.activateWindow()

    def install_update_restart(self):
        compatible=__version__ in self.updates.offer['manifest'].get('capture_compatible_from',[])
        resume=bool(compatible and self.mode=='live')
        if self.updates.commit(resume):
            # Windows helpers hold runtime DLLs open. Close them before the
            # installer/directory swap, then reconnect after restart.
            self.keep_capture=resume and self.updates.target.name.startswith('linux-')
            self.close()

    def confirm_update_quit(self):
        if self.update_quit_prompt is not None:
            self.update_quit_prompt.raise_()
            self.update_quit_prompt.activateWindow()
            return
        prompt = QMessageBox(QMessageBox.Icon.Question, 'Update in progress',
                             'Quitting Lupin will cancel this update.', parent=self)
        keep = prompt.addButton('Keep updating', QMessageBox.ButtonRole.RejectRole)
        cancel = prompt.addButton('Cancel update and quit', QMessageBox.ButtonRole.DestructiveRole)
        prompt.setDefaultButton(keep)
        prompt.setEscapeButton(keep)

        def finish(_result):
            self.update_quit_prompt = None
            quit_selected = prompt.clickedButton() is cancel
            prompt.deleteLater()
            if quit_selected and not self.closing:
                self.quit_now()

        self.update_quit_prompt = prompt
        prompt.finished.connect(finish)
        prompt.open()

    def quit_now(self):
        # Installer IPC, system shutdown and confirmed user quits can proceed.
        if self.updates.installation_pending:
            self.updates.cancel()
        self.close()

    def update_database_settings(self):
        if not hasattr(self,'database_update_button'):return
        from .database_feed import describe
        reference=self.reference
        state=reference.store.metadata()
        self.database_update_button.setEnabled(not reference.busy)
        failed=bool(reference.error or reference.availability_error or reference.drop_error
                    or reference.drop_pack_error or reference.sources_error or reference.feed_error)
        self.database_update_button.motion.set_busy(reference.busy,failed=failed)
        message,details=describe(state,reference.busy,reference.feed_error or reference.error)
        if reference.availability_error:
            message+='\nSome local sources are unavailable'
        heading,_,summary=message.partition('\n')
        self.database_update_heading.setText(heading)
        self.database_update_heading.setToolTip(details)
        self.database_update_status.setText(summary)
        self.database_update_status.setVisible(bool(summary))
        self.database_update_status.setToolTip(details)

    def configure_shortcuts(self,focus='prices'):
        if focus not in ('prices','exp'):focus='prices'
        if self.hotkeys.portal:
            self.hotkey_enabled=True;self.settings.setValue('hotkey-enabled',True)
            self.initialize_hotkey();self.hotkeys.configure();return
        from .shortcut_ui import edit_shortcuts
        edit_shortcuts(self,focus)

    def update_price_layout(self,*_):
        if not hasattr(self,'price_routes') or self.updating_price_layout:return
        self.updating_price_layout=True
        try:
            movers=self.movers_button.isChecked()
            route_changed=self.price_routes.currentIndex()!=int(movers)
            self.search_panel.movers_visible=movers
            detail=bool(self.search_panel.selected or self.search_panel.pending_identity)
            active=bool(self.search_panel.query.text().strip() or detail or self.search_panel.watch_focus)
            if not self.rows and not detail and not self.search_panel.query.text().strip():active=False
            count=getattr(self, "screen_card_count", 0)
            available=bool(count or self.recent_items.rows_by_id)
            self.regular_prices.setProperty('suppressMotion',movers or route_changed)
            changed=self.price_content.apply(detail=detail,active=active,count=count,available=available,
                                             movers_return=self.search_panel.selection_source=='movers')
            if route_changed:
                self.search_panel.set_listing_active(not movers and self.tabs.currentIndex()==self.search_tab_index)
            # Prepare the destination before its first frame. The outgoing page
            # stays in the same viewport and holds its pixels through reversal.
            self.update_movers_visibility()
            self.price_routes.setCurrentIndex(int(movers))
            self.regular_prices.setProperty('suppressMotion',movers)
            if changed or route_changed:self.update_reference_context()
            self.update_shop_thumbnails()
            if self.search_panel.watched_items.expanded and not movers:self.update_watched_quotes()
        finally:
            self.updating_price_layout=False

    def update_movers_visibility(self):
        if hasattr(self, 'top_movers'):
            self.top_movers.set_active(self.isVisible() and not self.isMinimized()
                                       and self.tabs.currentIndex() == self.search_tab_index
                                       and self.movers_button.isChecked())

    def leave_movers(self):
        with QSignalBlocker(self.movers_button):
            self.movers_button.setChecked(False)

    def open_mover(self, item):
        self.leave_movers()
        self.search_panel.select_item(item, 'movers')

    def update_watched_quotes(self):
        section=self.search_panel.watched_items
        if not self.catalog:return
        for identity in section.visible_ids():
            item=next((item for item in self.catalog.items if item.game_id==identity),None)
            quote=self.service.cached(item) if item else None
            section.set_quote(identity,quote,time.time(),self.ttl)

    def update_shop_thumbnails(self):
        if not hasattr(self,'card_views'):return
        items=[]
        if (self.tabs.currentIndex()==0 and not self.movers_button.isChecked()
                and not self.scroll.isHidden() and self.catalog):
            for card in self.card_views.values():
                identity=card.property('gameItemId')
                if identity:
                    item=next((item for item in self.catalog.items if item.game_id==identity),None)
                    if item:items.append(item)
            recent=self.recent_items.visible_items()
            # Cached images do not emit a download-completed signal. Hydrate
            # new history rows immediately, then observe any missing images.
            for item in recent:self.recent_items.set_image(item.game_id,self.thumbnails.image(item.game_id))
            items+=recent
        items.extend(self.top_movers.visible_items())
        # Ambiguous visible names need their small exact-ID candidate images,
        # independently of price demand. The shared cache bounds downloads.
        candidates = list(self.identity_candidates)
        standard = self.standard_reference_item(self.tooltip_result)
        if standard and standard.cash and self.prices_active():
            candidates = self.catalog.candidates(standard.name) + candidates
        self.search_panel.set_screen_items(candidates + items)

    def on_shop_thumbnail(self,identity):
        image=self.thumbnails.image(identity)
        self.recent_items.set_image(identity,image,animate=True)
        for card in self.card_views.values():
            if card.property('gameItemId')==identity:card.thumbnail.set_image(image,animate=True)
        if self.closing or not self.catalog or not self.prices_active():return
        if any(item.game_id == identity for item in self.identity_candidates):
            pixels = self.reader.image.copy(self.reader.crop) if self.reader.crop else self.reader.image
            point=self.reader.pointer
            if point is not None and self.reader.crop:point=(point[0]-self.reader.crop.x(),point[1]-self.reader.crop.y())
            hidden=self.shop_source_exclusions(self.shop_tooltip_rect)
            if self.observations.refresh_identity(pixels,pointer=point,exclude=hidden):
                self.request_prices()
                self.render()
                return
        item = self.catalog.by_id.get(identity)
        if item and item.cash and identity_key(item.name) in self.standard_items:
            observations = self.rows + ([self.tooltip_result] if self.tooltip_result else [])
            if any(identity_key(row.get('name') or '') == identity_key(item.name) for row in observations):
                self.render()

    def on_exp_hotkey_changed(self,description):
        description=shortcut_label(description)
        self.exp_hotkey_description=description;self.settings.setValue('exp-hotkey-description',description)
        self.update_shortcut_footer()

    def toggle_prices(self):
        if self.mode!='live':
            self.prices_enabled=True;self.reader.prices_enabled=True;self.toggle_capture();return
        self.prices_enabled=not self.prices_enabled
        self.reader.prices_enabled=self.prices_enabled
        self.reader.image_sequence+=1
        if not self.prices_enabled:self.service.clear_visible()
        self.render()

    def on_exp_hotkey(self):
        if self.hotkey_dialog_open:return
        if self.mode!='live':
            self.pending_exp_start=True
            if self.screen_index is not None:self.toggle_capture()
            else:
                self.tabs.setCurrentIndex(self.exp_tab_index)
                if hasattr(self,'tray'):self.tray.restore()
            return
        self.pending_exp_start=False
        self.sync_tracking_context()
        if self.exp_panel.requested:
            self.exp_panel.toggle_pause();return
        if not self.exp_panel.connected:
            self.pending_exp_start=True;return
        self.exp_panel.start()


    def owned_capture_exclusions(self):
        image=self.reader.image
        if self.screen_index is None or image.isNull():return []
        geometry=self.screens[self.screen_index].geometry()
        rect=self.owned_capture.rectangle(image,self,(self.brand.wordmark,self.shortcuts_button),geometry)
        return [rect] if rect is not None else []

    def pickup_capture_exclusions(self):
        image=self.reader.image
        if self.screen_index is None or image.isNull():return []
        geometry=self.screens[self.screen_index].geometry()
        sx,sy=image.width()/geometry.width(),image.height()/geometry.height()
        regions=[QRect(round(x*sx),round(y*sy),round(w*sx),round(h*sy)) for x,y,w,h in getattr(self.overlay,'layout_boxes',[])]
        regions.extend(self.owned_capture_exclusions())
        offset=self.reader.crop.topLeft() if self.reader.crop else QPoint()
        for rect in (self.effective_shop_context(),self.shop_tooltip_rect):
            if rect:regions.append(rect.translated(offset))
        return regions

    def set_exp_enabled(self, enabled):
        self.exp_enabled = enabled
        self.reader.experience_enabled = enabled
        self.reader.last_experience = 0
        self.sync_tracking_reader()
        self.render()

    def sync_tracking_reader(self):
        panel=self.exp_panel
        self.reader.tracking_epoch=panel.tracking_epoch
        self.reader.pickups_enabled=bool(panel.requested and panel.connected
            and not panel.user_paused and not panel.recognition_held)

    def sync_tracking_context(self, *, refresh=True):
        # Verified anchors apply equally to automatic detection and a manual
        # reading area. A live desktop alone does not establish game coverage.
        ready=getattr(self.reader,'tracking_ready',None)
        if ready is None:
            # Legacy reader doubles have no verification interface.
            ready=(time.time()-self.last_screen<1.5 and not getattr(self.reader,'paused',False)
                   and (self.reader.game_area is not None if self.reader.auto_active else self.reader.crop is not None))
        self.exp_panel.set_connected(self.mode=='live' and bool(ready),
            frame_at=getattr(self.reader,'tracking_frame_at',None),refresh=refresh,
            reason='reading-paused' if self.mode!='live' or getattr(self.reader,'paused',False) else 'unverified')
        self.sync_tracking_reader()
        if self.exp_panel.connected and self.pending_exp_start:
            self.pending_exp_start=False
            self.exp_panel.start()

    def on_tab_changed(self, index):
        if hasattr(self,'exp_panel'):self.exp_panel.set_presentation_active(index==self.exp_tab_index)
        if hasattr(self,'database_panel'):self.database_panel.set_active(index==self.database_tab_index)
        if hasattr(self,'search_panel'):
            self.search_panel.set_listing_active(index==self.search_tab_index and not self.movers_button.isChecked())
        self.update_reference_context()
        self.update_shortcut_footer()
        self.update_price_layout()
        if hasattr(self,"search_panel"):
            panel = self.search_panel
            self.service.set_manual(panel.selected if index == self.search_tab_index else None)
        self.update_capture_controls()
        if index==self.search_tab_index:
            self.render();self.search_panel.render()

    def showEvent(self,event):
        super().showEvent(event)
        self._ever_shown=True
        if hasattr(self,'exp_panel'):self.exp_panel.set_presentation_active(self.tabs.currentIndex()==self.exp_tab_index)
        self.update_movers_visibility()
        if hasattr(self,'cards_layout'):QTimer.singleShot(0,self.render)

    def hideEvent(self,event):
        if hasattr(self,'exp_panel'):self.exp_panel.set_presentation_active(False)
        if hasattr(self, 'top_movers'):self.top_movers.set_active(False)
        super().hideEvent(event)

    def moveEvent(self,event):
        super().moveEvent(event)
        window_size.remember(self)

    def update_shortcut_footer(self, *_):
        if not hasattr(self, 'shortcut_footer'):return
        index = self.tabs.currentIndex()
        if index == self.exp_tab_index:
            chord, action = self.exp_hotkey_description, 'Start / pause / resume tracking'
        elif index == self.database_tab_index:
            chord,action='Ctrl+F','Search database'
        else:
            chord, action = self.hotkey_description or shortcut_label(self.hotkey_sequence), 'Pause / resume prices'
        self.shortcut_footer.setText(f'{shortcut_label(chord)}  ·  {action}')

    def open_reference_entry(self,key):
        self.tabs.setCurrentIndex(self.database_tab_index);self.database_panel.open_external(tuple(key))

    def update_reference_context(self):
        if not hasattr(self,'database_panel') or self.closing:return
        if self.tabs.currentIndex()==self.search_tab_index:
            card=None
            if not self.movers_button.isChecked():
                card=getattr(self.search_panel,'price_view',None) if self.search_panel.selected and not self.search_panel.detail_scroll.isHidden() else self.visible_description_card()
            entry=card.source_entry() if isinstance(card,EntryDetails) and card.isVisible() else None
            self.reference.extra.select(entry);self.reference.sources.select(entry)
        self.database_panel.observe_media()

    def visible_description_card(self):
        return next((card for card in self.card_views.values() if isinstance(card,EntryDetails) and card.isVisible()),None)

    def selected_detail_frame(self):
        card=getattr(self.search_panel,'price_view',None)
        if card is None or card.isHidden() or self.search_panel.detail_scroll.isHidden():return None
        return card.summary_card if isinstance(card,EntryDetails) else card

    def description_frame(self):
        for key,card in getattr(self,'card_views',{}).items():
            if key[0] is not True or card.isHidden():
                continue
            if isinstance(card,EntryDetails):
                return card.summary_card
            if getattr(card,'selected_mode',False):
                return card
        return None

    def screen_card_frames(self):
        return {key:QRect(card.mapTo(self.card_area.content,QPoint()),card.size())
                for key,card in getattr(self,'card_views',{}).items()
                if isinstance(key[0],bool) and not card.isHidden() and hasattr(card,'update_data')}

    def price_reference_demand(self):
        if self.tabs.currentIndex()!=self.search_tab_index or self.isMinimized() or self.movers_button.isChecked():return []
        if self.search_panel.selected and not self.search_panel.detail_scroll.isHidden():return self.search_panel.reference_demand()
        card=self.visible_description_card()
        return card.visible_urls() if card and self.tabs.currentIndex()==self.search_tab_index and not self.isMinimized() else []

    def on_card_reference_updated(self,key):
        for card in self.card_views.values():
            if isinstance(card,EntryDetails) and card.entry.key==tuple(key):card.refresh_drops()

    def on_card_reference_image(self,url):
        for card in self.card_views.values():
            if isinstance(card,EntryDetails):card.image_ready(url)

    def schedule_card_fit(self):
        if getattr(self,'card_fit_pending',False):return
        self.card_fit_pending=True;QTimer.singleShot(0,self.fit_screen_cards)

    def detail_card_resized(self,card):
        height=card.tabs.height();previous=getattr(card,'detail_height',height);card.detail_height=height
        if getattr(card,'rebinding',False):return
        if card.tabs.resizing and self.card_area.animation.state()==self.card_area.animation.State.Stopped:
            if height!=previous:self.card_area.follow_height(height-previous)
        else:self.schedule_card_fit()

    def fit_screen_cards(self):
        self.card_fit_pending=False
        if not self.closing:self.card_area.complete()

    def item_gui_context(self,item):
        if item and self.prices_active():
            rows=[row for row in self.rows if self.item_for(row)==item and row.get('price')]
            asks={asking_price(item,row['price'].get('quantity'),row['price'].get('mesos')) for row in rows}
            if len(asks)==1 and None not in asks:
                return dict(name=item.name,price=dict(rows[0]['price']),_offer_context='current')
        entry=self.recent_items.entries.get(item.game_id) if item else None
        if entry and entry['item']==item and entry.get('price'):
            return dict(name=item.name,price=dict(entry['price']),_offer_context='last_seen')
        return None

    def open_shop_card(self,item,row):
        if item is None:return
        context={key:row[key] for key in ('name','price','shop_page','shop_slot','_offer_context') if key in row}
        matches=[current for current in self.rows if self.item_for(current)==item and current.get('price')==row.get('price')
                 and current.get('shop_page')==row.get('shop_page') and current.get('shop_slot')==row.get('shop_slot')]
        context['_offer_context']='current' if self.prices_active() and len(matches)==1 else 'last_seen'
        self.search_panel.select_observed(item,context)

    def refresh_selected_offer(self):
        panel=self.search_panel
        if panel.selected is None:return
        if panel.selection_source!='shop' or not panel.selected_row:
            panel.render();return
        previous=panel.selected_row
        matches=[row for row in self.rows if self.item_for(row)==panel.selected and row.get('price')
                 and row.get('shop_page')==previous.get('shop_page') and row.get('shop_slot')==previous.get('shop_slot')]
        row={**previous,'_offer_context':'last_seen'}
        if self.prices_active() and len(matches)==1:row={**previous,'price':dict(matches[0]['price']),'_offer_context':'current'}
        if row!=panel.selected_row:panel.selected_row=row;panel.render()

    def on_reference_data(self):
        if self.closing or not hasattr(self,'database_panel'):return
        self.reference.observe_market(self.catalog,getattr(self.service,'snapshot',None),notify=False)
        standards = self.reference.store.standard_reference_items(self.catalog)
        standards_changed = standards != self.standard_items
        self.standard_items = standards
        state=self.reference.store.metadata();count=self.reference.store.released_counts()['items']
        signature=(id(self.catalog),state.get('manifest'),count,(state.get('database_feed') or {}).get('revision'))
        if signature!=self.reference_catalog_signature:
            self.reference_catalog_signature=signature;catalog=self.reference.store.catalog(self.catalog)
            self.search_panel.set_catalog(catalog,preserve=True);self.database_panel.set_catalog(catalog)
            self.exp_panel.set_pickup_catalog(catalog)
        self.top_movers.set_source(getattr(self.service,'snapshot',None), self.search_panel.catalog)
        self.search_panel.refresh_reference();self.update_reference_context()
        for card in self.card_views.values():
            if isinstance(card,EntryDetails) and not card.isHidden():card.refresh_drops()
        if standards_changed:self.render()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        window_size.remember(self)

    def on_search_item(self, item):
        if hasattr(self,'price_content'):self.price_content.select_detail(item.game_id if item else None)
        if self.tabs.currentIndex() == self.search_tab_index:
            self.service.set_manual(item)
        if item and item.game_id in self.quotes:
            self.search_panel.accept_quote(item.game_id,self.quotes[item.game_id])

    def on_watchlist_changed(self):
        self.draw_labels(time.time(), time.time()-self.last_screen > 3)

    def set_exp_overlay(self, enabled):
        self.exp_overlay = enabled
        self.settings.setValue("exp-overlay", enabled)
        for widget in (self.exp_panel.overlay_check,getattr(self,'exp_overlay_check',None)):
            if widget is not None:
                widget.blockSignals(True);widget.setChecked(enabled);widget.blockSignals(False)
        self.render()

    def set_meso_overlay(self,enabled):
        self.meso_overlay=enabled;self.settings.setValue('meso-overlay',enabled)
        for widget in (self.exp_panel.meso_overlay_check,getattr(self,'meso_overlay_check',None)):
            if widget is not None:
                widget.blockSignals(True);widget.setChecked(enabled);widget.blockSignals(False)
        self.render()

    def set_pickup_overlay(self, enabled):
        self.pickup_overlay = enabled
        self.settings.setValue('pickup-overlay', enabled)
        for widget in (self.exp_panel.pickup_overlay_check, getattr(self, 'pickup_overlay_check', None)):
            if widget is not None:
                with QSignalBlocker(widget):
                    widget.setChecked(enabled)
        self.render()

    def on_pickup_overlay_image(self):
        if not self.closing:
            self.draw_labels(time.time(), time.time() - self.last_screen > 3)

    def on_experience(self, result):
        if self.mode == "live" and self.exp_enabled:
            self.sync_tracking_context()
            self.exp_panel.feed(result)

    def on_experience_changed(self):
        self.sync_tracking_reader()
        self.draw_labels(time.time(), time.time()-self.last_screen > 3)

    def set_exp_display(self, mode):
        self.exp_display = mode
        self.settings.setValue("exp-display", mode)
        self.exp_panel.set_display(mode)
        self.render()

    def set_reduce_motion(self, reduced):
        self.reduce_motion = reduced
        self.settings.setValue("reduce-motion",reduced)
        QApplication.instance().setProperty("reduceMotion",reduced)
        self.settings_button.sync_motion()
        for indicator in self.findChildren(RefreshMotion):
            indicator.sync()
        self.overlay.reduce_motion = reduced
        self.brand.sync()
        self.database_panel.sync_motion()
        if reduced:self.price_routes.finish_slide()
        self.render()

    def set_minimize_to_tray(self, enabled):
        self.minimize_to_tray = enabled
        self.settings.setValue("minimize-to-tray", enabled)

    def set_auto_area(self, enabled):
        self.auto_game_area = enabled
        self.settings.setValue("auto-game-area", enabled)
        self.rows = []
        self.tooltip_result = None
        self.reader.set_auto_area(enabled)
        self.render()

    def on_area_changed(self):
        if self.reader.game_area is not None:self.last_identified_at=time.monotonic()
        if hasattr(self, "exp_panel"):
            self.exp_panel.interrupt_context()
            self.sync_tracking_context()
        if self.reader.auto_active and self.reader.game_area is None:
            self.rows = []
            self.tooltip_result = None
        self.render()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.update_movers_visibility()
            if self.isMinimized() and hasattr(self, "tray"):
                self.tray.schedule_minimize()

    def nativeEvent(self, event_type, message):
        if is_maximize_message(message):
            return True, 0
        return super().nativeEvent(event_type, message)

    def set_labels(self, enabled):
        self.labels_enabled = enabled
        self.reader.tooltip_enabled = enabled and self.hover_enabled
        self.hover_check.setEnabled(enabled)
        self.settings.setValue("show-prices", enabled)
        self.render()

    def troubleshoot(self):
        from . import __version__
        dialog = QDialog(self)
        dialog.setWindowTitle("Connection details")
        dialog.setMinimumWidth(400)
        layout = QVBoxLayout(dialog)
        title, description, tone, action = self.connection_state()
        layout.addWidget(label(title, "font-size: 15px; font-weight: 650"))
        layout.addWidget(label(description, wrap=True))
        timing = getattr(self.reader, "latest_latency_ms", None)
        info = f"Version {__version__} · {self.capture_kind} capture\n"
        info += f"Reading delay: {timing:.0f} ms\n" if timing is not None else "No reading timing yet\n"
        info += f"Price update interval: {self.ttl // 60} minutes"
        layout.addWidget(label(info, "color: #a6b1bf", True))
        if not self.reader.image.isNull():
            preview = QLabel()
            preview.setPixmap(QPixmap.fromImage(self.reader.image).scaled(550, 290, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            preview.setToolTip("The existing local capture; opening this preview does not request sharing again")
            layout.addWidget(preview)
        if self.last_diagnostic:
            details = label("Latest technical message: " + self.last_diagnostic, "font-size: 10px; color: #98a3b1", True)
            details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(details)
        updater=getattr(self.service,'snapshot_updater',None)
        failure=updater.fetcher.last_failure if updater else None
        if failure:
            stages=' · '.join(stage+' '+code for stage,code in failure['stages'])
            layout.addWidget(label(f"Last market failure: {failure['kind']} · exit {failure['exit_code']}"+
                                   ('\n'+stages if stages else ''),'font-size:10px;color:#98a3b1',True))
        if hasattr(self.reader, 'pickup_replay'):
            from .pickup_replay import add_replay_controls
            add_replay_controls(dialog, layout, self.reader.pickup_replay,
                                lambda: self.exp_panel.identity, self.reader.metrics)
        retry = QPushButton("Retry item names")
        retry.setEnabled(not self.catalog_loading)
        retry.clicked.connect(lambda: (self.retry_catalog(), dialog.reject()))
        layout.addWidget(retry)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()
        dialog.deleteLater()

    def initialize_hotkey(self):
        if self.hotkey_enabled:
            self.hotkeys.start(self.hotkey_sequence)
            if not self.hotkeys.portal:
                self.exp_hotkeys.start(self.exp_sequence)

    def on_hotkey(self):
        if not self.hotkey_dialog_open:
            self.toggle_prices()

    def on_hotkey_changed(self, description):
        description=shortcut_label(description)
        self.hotkey_description = description
        self.hotkey_status = ""
        self.settings.setValue("hotkey-description", description)
        self.hotkey_button.setToolTip("Pause / resume: " + description)
        self.update_shortcut_footer()

    def on_hotkey_status(self, message):
        self.hotkey_status = message
        self.hotkey_button.setToolTip(message)
        self.status_label.setText(message)

    def on_overlay_status(self,message):
        if self.closing or self.overlay_warning==message:return
        self.overlay_warning=message
        if hasattr(self,'status_badge'):self.update_capture_controls()

    def selected_display(self):
        if self.screen_index is None or self.screen_index >= len(self.screens):
            return "your display"
        return self.monitor.itemText(self.screen_index).split(" · ")[0]

    def image_matches_screen(self):
        if self.screen_index is None or self.reader.image.isNull():
            return False
        screen = self.screens[self.screen_index]
        geometry, scale = screen.geometry(), screen.devicePixelRatio()
        return (abs(self.reader.image.width() - geometry.width() * scale) <= 2
                and abs(self.reader.image.height() - geometry.height() * scale) <= 2)

    def connection_state(self):
        if self.mode == "screenshot":
            return ("Saved screenshot", "These items come from a saved image. Start reading to follow the game on your display.", "blue", "")
        if self.screen_index is None:
            return ("No display available", "Connect a display to start reading.", "amber", "")
        display = self.selected_display()
        if self.capture_error:
            return ("Screen reading needs attention", self.capture_error, "amber", "Reconnect display")
        if self.overlay_warning:
            return ('Restoring overlays' if self.overlay.recovering else 'Overlay labels need attention',
                    self.overlay_warning,'amber','' if self.overlay.recovering else 'Retry overlays')
        if self.capture_starting:
            if uses_system_picker():
                if self.session_available:return ('Resuming reading', 'Reusing the shared display.', 'blue', '')
                hint = f"In the system sharing dialog, select {display}. Full-workspace sharing also works."
                if time.monotonic() - self.starting_at > 10:
                    hint += " The dialog may be behind another window; finish it or cancel setup below."
                return ("Waiting for screen sharing", hint, "amber", "")
            return ("Starting screen reading", f"Connecting to {display}.", "amber", "")
        if self.mode == "paused":
            return ("Paused", "Labels are hidden and price lookups are paused. Resume reuses your sharing session." if self.session_available else "Labels are hidden. Resume will reconnect your display.", "muted", "")
        if self.mode == "live":
            if not self.last_screen or time.time() - self.last_screen > 8:
                return ("Waiting for a fresh screen", "The last screen is no longer current. References stay visible here, and overlay labels are hidden until reading resumes.", "amber", "Reconnect display")
            if not self.image_matches_screen():
                return ("Share the selected display", f"The shared image does not match {display}. Reconnect and choose that display, or share the full workspace, so labels can line up.", "amber", "Reconnect display")
            if self.reader.auto_active and self.reader.game_area is None:
                if time.monotonic()-self.last_identified_at<.6:
                    return ("Classic World identified", "Confirming game visibility…", "green", "")
                return ("Looking for Classic World", "Keep the bottom status bar visible and uncover the game window. The reading area follows it automatically. If needed, choose an area in Settings → Limit the reading area.", "amber", "")
            if not self.labels_enabled:
                return ("Reading · labels hidden", "Price labels are disabled. Item prices still appear in this panel; enable labels to show them beside the game.", "blue", "Show price labels")
            return ("Classic World identified" if self.reader.auto_active else "Reading selected area", "Game area located on " + display + ".", "green", "")
        instruction = (f"Click Start reading, then approve {display} in the system sharing dialog."
                       if uses_system_picker() else f"Click Start reading to read {display}.")
        return ("Ready to start", self.setup_notice or instruction, "blue", "")

    def show_status(self, message):
        self.last_diagnostic = message
        if message.startswith(("Screen sharing stopped", "OS capture:", "KDE screen capture failed", "Capture dimensions", "Invalid local capture")):
            self.capture_error = "Screen capture stopped or could not start. Check the selected display, then reconnect."
            self.capture_starting = False
            self.session_available = False
            self.mode = "paused" if self.last_screen else "idle"
            self.reader.pause(keep_stream=False)
        elif message.startswith(("Reader could not start", "Screen reader stopped", "Screen reader timed out")):
            self.capture_error = "The item reader could not start. Open Settings → Connection details, or reinstall the app if the offline self-test fails."
            self.capture_starting = False
            self.session_available = False
            self.mode = "paused" if self.last_screen else "idle"
            self.reader.pause(keep_stream=False)
        if hasattr(self, "status_label"):
            self.status_label.setText(message)
        if hasattr(self, "crop_button"):
            self.render()

    def update_capture_controls(self):
        self.setup_frame.setVisible(True)
        valid = self.screen_index is not None and 0 <= self.screen_index < len(self.screens)
        compact = valid and self.session_available and not self.capture_error
        self.monitor.set_compact(bool(compact))
        if bool(compact) != getattr(self, '_compact_capture', False):
            self._compact_capture = bool(compact)
            if compact:
                self.capture_actions.removeWidget(self.share)
                self.capture_header.addWidget(self.share)
                self.capture_actions.removeWidget(self.cancel_setup)
                self.capture_header.addWidget(self.cancel_setup)
                self.capture_header.setStretch(1,0)
                self.capture_setup.setContentsMargins(10,6,10,6)
            else:
                self.capture_header.removeWidget(self.share)
                self.capture_actions.insertWidget(0,self.share,1)
                self.capture_header.removeWidget(self.cancel_setup)
                self.capture_actions.addWidget(self.cancel_setup)
                self.capture_header.setStretch(1,1)
                self.capture_setup.setContentsMargins(12,12,12,12)
        self.share.setEnabled(valid and not self.capture_starting)
        self.share.setText("Starting reading…" if self.capture_starting else "Pause reading" if self.mode == "live" else "Resume reading" if self.mode == "paused" and self.session_available else "Start reading")
        self.share.setToolTip('Choose a display first' if not valid else
            'Pause or resume screen capture, prices and tracking. Manual search and Database remain available. The Prices shortcut only toggles pricing.')
        self.monitor.setEnabled(not self.capture_starting)
        self.monitor.setVisible(True)
        self.share.setVisible(not (compact and self.capture_starting))
        self.cancel_setup.setVisible(self.capture_starting)
        title, detail, tone, action = self.connection_state()
        self.status_badge.setText(title)
        self.status_badge.setToolTip(detail)
        status_style=f"color: {COLORS[tone]}; font-weight: 650; font-size: {12 if compact else 13}px"
        if self.status_badge.styleSheet()!=status_style:self.status_badge.setStyleSheet(status_style)
        self.capture_info.setText(detail)
        self.capture_info.setVisible(True)
        self.setup_details.setVisible(bool(self.capture_error or self.capture_starting and not self.session_available or action))
        self.recovery_button.setVisible(bool(action))
        self.recovery_button.setText(action)
        if hasattr(self, "crop_button"):
            self.crop_button.setEnabled(not self.reader.image.isNull() and self.mode in ("live", "screenshot") and not self.capture_starting)
        if hasattr(self, "kde_button"):
            self.kde_button.setEnabled(valid and not self.capture_starting)
        if hasattr(self, "tray"):
            self.tray.update()

    def cancel_capture_setup(self):
        if not self.capture_starting:
            return
        self.mode = "idle"
        self.capture_starting = False
        self.session_available = False
        self.capture_error = ""
        self.setup_notice = "Sharing setup was canceled. Start reading whenever you are ready."
        self.reader.pause(keep_stream=False)
        self.rows = []
        self.tooltip_result = None
        self.render()

    def recover(self):
        if self.recovery_button.text() == 'Retry overlays':
            self.overlay.retry()
            return
        if self.screen_index is None:
            return
        if self.recovery_button.text() == "Show price labels":
            self.labels_check.setChecked(True)
            return
        self.reader.pause(keep_stream=False)
        self.session_available = False
        self.mode = "idle"
        self.capture_error = ""
        self.start_capture()

    def retry_catalog(self):
        if self.catalog_loading:
            return
        self.catalog_loading = True
        self.catalog_error = ""
        self.search_panel.catalog_error = ""
        self.search_panel.hint.setText("Getting item names…")
        self.search_panel.retry_button.hide()
        self.service.start()
        self.render()

    def toggle_capture(self):
        if self.screen_index is None or self.capture_starting:
            return
        if self.mode == "live":
            self.pause()
        elif self.capture_kind == "kde":
            self.start_kde()
        else:
            self.start_capture()

    def start_capture(self):
        if self.screen_index is None:
            return
        self.shared_display.reset()
        self.settings.setValue("monitor-name", self.screens[self.screen_index].name())
        resume = self.mode == "paused" and self.session_available
        self.capture_starting = True
        self.starting_at = time.monotonic()
        self.capture_error = ""
        self.setup_notice = ""
        self.mode = "live"
        self.capture_kind = "portal"
        self.rows = []
        self.tooltip_result = None
        self.last_screen = 0
        if not resume:
            self.reader.crop = None
        self.reader.image = QImage()
        desktop = QRect()
        for screen in self.screens:
            desktop = desktop.united(screen.geometry())
        self.reader.start(self.screens[self.screen_index].geometry(), desktop)
        self.render()

    def align_shared_display(self):
        # Wayland can return a monitor other than the one requested. The
        # subscription tag only identifies the request, even at equal sizes.
        stream = getattr(self.reader, 'stream', None)
        if (self.mode != "live" or self.capture_kind != "portal" or self.capture_starting
                or len(self.screens) < 2 or self.screen_index is None
                or getattr(stream, 'workspace_cropped', None) is not False
                or not uses_system_picker() or self.reader.crop is not None
                or self.exp_panel.requested or self.closing or self.isMinimized()
                or not self.isVisible() or not self.windowHandle() or not self.windowHandle().isExposed()):
            self.shared_display.reset()
            return
        panel = self.screen()
        selected = self.screens[self.screen_index]
        if (panel not in self.screens or panel == selected
                or panel.geometry().intersects(selected.geometry()) or self.monitor.view().isVisible()):
            self.shared_display.reset()
            return
        if not self.shared_display.confirmed(self, selected, panel, self.reader.image,
                                             self.reader.last_frame, time.monotonic()):
            return
        # Keep the approved portal stream. The normal dropdown callback
        # explicitly ends sharing, so resubscribe in place and invalidate
        # coordinates and in-flight reads from the old display generation.
        self.screen_index = self.screens.index(panel)
        with QSignalBlocker(self.monitor):
            self.monitor.setCurrentIndex(self.screen_index)
        self.reader.pointer = None
        self.clear_tooltip()
        self.shop_price_entry.clear()
        self.observations.retire_source()
        self.start_capture()

    def set_screen(self, index):
        previous = self.screen_index
        selected = self.monitor.itemData(index)
        changed = selected != previous
        if changed and self.mode in ("live", "paused"):
            self.reader.pause(keep_stream=False)
            self.mode = "idle"
            self.session_available = False
            self.capture_starting = False
            self.rows = []
            self.tooltip_result = None
            self.last_screen = 0
        self.screen_index = selected
        if changed:
            self.reader.crop = None
            self.capture_error = ""
            self.setup_notice = ""
        if selected is not None:
            self.settings.setValue("monitor-name", self.screens[selected].name())
        elif changed:
            self.settings.setValue("monitor-name", "")
        self.render()

    def watch_display_geometry(self):
        previous = getattr(self, "geometry_screens", [])
        for screen in self.screens:
            if screen not in previous:screen.geometryChanged.connect(self.refresh_monitors)
        self.geometry_screens = list(self.screens)

    def refresh_monitors(self, *args):
        previously_selected = self.screen_index is not None and 0 <= self.screen_index < len(self.screens)
        selected_name = self.settings.value("monitor-name", "")
        if previously_selected:
            try:selected_name = self.screens[self.screen_index].name()
            except RuntimeError:pass
        was_live = self.mode == "live"
        self.screens = sorted(QApplication.screens(), key=lambda screen: (screen.geometry().x(), screen.geometry().y()))
        self.watch_display_geometry()
        self.monitor.blockSignals(True)
        self.monitor.clear()
        chosen = None
        for index, (screen, description) in enumerate(zip(self.screens, display_labels(self.screens))):
            self.monitor.addItem(description, index)
            self.monitor.setItemData(index, screen.name(), Qt.ItemDataRole.ToolTipRole)
            if screen.name() == selected_name and (previously_selected or selected_name):
                chosen = index
        lost_selection = previously_selected and chosen is None
        if chosen is None:
            primary = QApplication.primaryScreen()
            chosen = self.screens.index(primary) if primary in self.screens else 0 if self.screens else None
        self.monitor.setCurrentIndex(chosen if chosen is not None else -1)
        self.monitor.blockSignals(False)
        self.screen_index = chosen
        if (lost_selection or chosen is None) and self.mode in ("live", "paused"):
            self.reader.pause(keep_stream=False)
            self.mode = "idle"
            self.capture_starting = self.session_available = False
            self.rows = []
            self.tooltip_result = None
            self.setup_notice = "The previous display disconnected. Check the selected display, then click Start reading."
        elif was_live:
            self.start_kde() if self.capture_kind == "kde" else self.start_capture()
        self.render()

    def start_kde(self):
        if self.screen_index is None:
            return
        resume = self.mode == "paused" and self.session_available
        self.capture_starting = True
        self.starting_at = time.monotonic()
        self.capture_error = ""
        self.setup_notice = ""
        self.mode = "live"
        self.capture_kind = "kde"
        self.rows = []
        self.tooltip_result = None
        self.last_screen = 0
        self.reader.image = QImage()
        if not resume:
            self.reader.crop = None
        desktop = QRect()
        for screen in self.screens:
            desktop = desktop.united(screen.geometry())
        self.reader.start_kde(self.screens[self.screen_index].geometry(), desktop)
        self.render()

    def pause(self):
        self.exp_panel.set_connected(False,frame_at=getattr(self.reader,'tracking_frame_at',None),reason='reading-paused')
        if self.capture_starting:
            self.cancel_capture_setup()
            return
        self.mode = "paused"
        self.reader.pause(keep_stream=self.capture_kind == "portal")
        self.capture_starting = False
        self.session_available = True
        self.render()

    def set_hover(self, enabled):
        self.hover_enabled = enabled
        self.settings.setValue("tooltip-prices", enabled)
        self.reader.tooltip_enabled = enabled and self.labels_enabled
        self.reader.shop_fingerprint = None
        self.clear_tooltip()
        self.reader.image_sequence += 1
        self.render()

    def clear_tooltip(self):
        # Revoking the visible reference also revokes the scheduler's reason
        # to skip an unchanged frame if the pointer returns to this item.
        self.tooltip_result = None
        self.tooltip_context = None
        self.tooltip_reference.clear()
        self.reader.tooltip_rect = None
        self.reader.tooltip_fingerprint = None
        self.reader.tooltip_association = None
        self.reader.tooltip_title_proof = None

    def on_pointer(self, x, y):
        if self.screen_index is None:
            self.reader.pointer = None
            return
        geometry = self.screens[self.screen_index].geometry()
        image = self.reader.image
        if not self.labels_enabled or self.mode != "live" or image.isNull() or not geometry.contains(QPoint(x, y)):
            self.reader.pointer = None
            pixels=image.copy(self.reader.crop) if self.reader.crop else image
            held_link=(self.labels_enabled and self.mode=='live' and (self.tooltip_result or {}).get('pinned')
                       and self.tooltip_reference.current(pixels,None,exclude=self.annotation_exclusions()) is not None)
            if self.tooltip_result and not held_link:
                self.clear_tooltip()
                self.render()
            return
        point = (round((x - geometry.x()) * image.width() / geometry.width()),
                 round((y - geometry.y()) * image.height() / geometry.height()))
        if point != self.reader.pointer:
            previous = self.reader.pointer
            context_point = (point[0] - self.reader.crop.x(), point[1] - self.reader.crop.y()) if self.reader.crop else point
            self.observations.cursor_exclusions(context_point)
            outside = (self.reader.auto_active and
                       (self.reader.game_area is None or not self.reader.game_area.contains(QPoint(*point))))
            jumped = previous is not None and max(abs(point[0] - previous[0]), abs(point[1] - previous[1])) > 64
            pinned=bool((self.tooltip_result or {}).get('pinned'))
            clear = (outside and not pinned) or (jumped and not pinned) or (pointer_in_shop(context_point, self.effective_shop_context()) and self.tooltip_context is None and not pinned)
            if self.tooltip_context and not self.tooltip_context.contains_pointer(context_point):clear=True
            had_tooltip = bool(self.tooltip_result and clear)
            if clear:
                self.clear_tooltip()
            self.reader.pointer = point
            self.reader.image_sequence += 1
            if self.shop_description:
                pixels=image.copy(self.reader.crop) if self.reader.crop else image
                if not self.shop_description_matches(pixels,context_point):self.clear_shop_description()
            if had_tooltip:
                self.request_prices()
                self.render()

    def effective_shop_context(self):
        # Table visibility is independent of whether its current rows have
        # finished OCR. A pending page is still a shop for hover routing.
        area=self.shop_rows.area
        if self.shop_open and area:
            return QRect(*(area[key] for key in ('x','y','width','height')))
        return getattr(self.reader,'shop_context',None)

    def needs_shop_name_read(self,pointer):
        # A description can touch several rows after scrolling. Recovery must
        # cover their current native text, independently of the hovered slot.
        # One fresh row can finish viewport reacquisition while the ordinary
        # detector omits its neighbours entirely. Keep the bounded line cache
        # available under a verified pane, rather than treating that subset as
        # a complete page. Unchanged captures still skip the reader itself.
        area=self.effective_shop_context()
        pane_touches=bool(self.shop_open and area is not None and any(
            area.intersects(panel) for panel in self.observations.native_exclusions(self.shop_tooltip_rect)))
        return bool(pane_touches or self.shop_browsing.pending or not self.rows or any(
            self.item_for(row) is None or row.get('nameOnly') and not row.get('price')
            for row in self.rows))

    def item_for(self, row):
        return self.observations.item_for(row)

    def identify_shop_row(self, native, image, *, pointer=None, exclude=()):
        return self.observations.identify_shop_row(native,image,pointer=pointer,exclude=exclude)

    def shop_source_exclusions(self, panel=None):
        hidden = list(self.annotation_exclusions())
        image=self.reader.image.copy(self.reader.crop) if self.reader.crop else self.reader.image
        point=self.reader.pointer
        if point is not None and self.reader.crop:point=(point[0]-self.reader.crop.x(),point[1]-self.reader.crop.y())
        # Capture checks scrolling before delivering image_ready. Supply the
        # same frame's modal geometry there, without committing UI state early.
        entry=self.shop_price_entry.peek(image,self.effective_shop_context(),hidden,pointer=point)
        if entry is not None:hidden.append(entry)
        hidden.extend(self.observations.cursor_exclusions(point))
        hidden.extend(self.observations.native_exclusions(panel))
        return hidden

    def shop_container_matches(self, image, panel=None):
        return self.observations.container_matches(image,panel,self.annotation_exclusions())

    def restore_shop_visible(self, image, rows):
        point=self.reader.pointer
        if point is not None and self.reader.crop:point=(point[0]-self.reader.crop.x(),point[1]-self.reader.crop.y())
        return self.observations.restore_visible(image,rows,pointer=point,
            exclude=self.shop_source_exclusions(self.shop_tooltip_rect))

    def retire_shop_source(self):
        self.shop_price_entry.clear()
        self.observations.retire_source()
        self.reader.shop_context=self.reader.shop_rect=self.reader.shop_fingerprint=None
        self.reader.request_rescan()

    def refresh_identity_candidates(self):
        self.observations.refresh_identity_candidates()

    def missing_reference_text(self, item, row=None, quote=None):
        if item is None:
            candidates = self.catalog.candidates((row or {}).get('name'), (row or {}).get('tier')) if self.catalog else ()
            return 'FM • item ambiguous' if len(candidates) > 1 else 'FM • item not identified'
        reason = market_lookup_reason(self.service,item)
        return {'no-sales': 'FM • no observed sales',
                'variant-mismatch': 'FM • item variant unverified',
                'unit-mismatch': 'FM • price units unverified',
                'missing': 'FM • no market reference'}.get(reason, 'FM • reference unavailable')

    def lookup_reason_for(self, item):
        return market_lookup_reason(self.service,item) if item is not None else ''

    def card_identity(self, row):
        identity = self.shop_identity(row)
        if identity is not None:return identity
        if self.catalog and self.catalog.candidates(row.get('name'), row.get('tier')):
            return ('ambiguous', row.get('name'), row.get('tier'))
        return None

    def on_shop_viewport_changed(self, *, render=True):
        self.observations.viewport_changed()
        self.card_sightings.discard(False)
        self.reader.request_rescan()
        if render:
            self.request_prices()
            self.render()

    def retire_npc_shop(self,rectangle):
        if rectangle is None or not self.shop_rows.area:return False
        active=QRect(*(self.shop_rows.area[key] for key in ('x','y','width','height')))
        if not rectangle.intersects(active):return False
        self.shop_price_entry.clear();self.observations.retire_source()
        self.shop_rows.reset();self.shop_browsing.reset()
        return True

    def on_npc_shop_changed(self,rectangle):
        if self.retire_npc_shop(rectangle):
            self.request_prices(refresh=False);self.draw_labels(time.time(),False);self.render()

    def observe_shop_price_entry(self,image,exclude=()):
        previous=self.shop_price_entry.rectangle
        pointer=self.reader.pointer
        if pointer is not None and self.reader.crop:pointer=(pointer[0]-self.reader.crop.x(),pointer[1]-self.reader.crop.y())
        changed=self.shop_price_entry.observe(image,self.effective_shop_context(),exclude,pointer=pointer)
        metrics=getattr(self.reader,'metrics',None)
        if changed and metrics is not None:metrics.record('form.present' if self.shop_price_entry.rectangle is not None else 'form.closed')
        if previous is not None and self.shop_price_entry.rectangle is None:
            self.reader.request_rescan(preserve_shop_cache=True)
        return changed

    def on_image(self, image):
        if self.mode not in ("live", "screenshot"):return
        was_starting=self.capture_starting
        self.capture_starting=False
        self.session_available=self.mode=="live"
        self.capture_error=""
        self.last_screen=time.time()-max(0,time.monotonic()-self.reader.last_frame)
        self.sync_tracking_context(refresh=False)
        pixels=image.copy(self.reader.crop) if self.reader.crop else image
        entry_changed=self.observe_shop_price_entry(pixels,self.annotation_exclusions())
        frame_exclude=(*self.annotation_exclusions(),*((self.shop_price_entry.rectangle,) if self.shop_price_entry.rectangle is not None else ()))
        pointer=self.reader.pointer
        if pointer is not None and self.reader.crop:pointer=(pointer[0]-self.reader.crop.x(),pointer[1]-self.reader.crop.y())
        cleared_tooltip=False
        proved_description=bool(self.tooltip_reference.context is not None or self.tooltip_reference.title is not None)
        held=self.tooltip_reference.current(pixels,pointer,exclude=self.annotation_exclusions()) if self.tooltip_result and proved_description else None
        if self.tooltip_result and proved_description and held is None:
            self.clear_tooltip()
            self.request_prices();cleared_tooltip=True
        moved_description=held is not None and held!=self.tooltip_result
        if held is not None:
            self.tooltip_result=held;self.tooltip_context=self.tooltip_reference.context
            self.reader.tooltip_association=self.tooltip_context;self.reader.tooltip_title_proof=self.tooltip_reference.title
            self.reader.tooltip_rect=QRect(*(held['area'][key] for key in ('x','y','width','height')))
        if moved_description:self.draw_labels(time.time(),False)
        if self.shop_price_entry.blocking:
            # A verified native form occludes the table; it is neither a new
            # page nor evidence that a previous item was removed. Retain the
            # last observations without refreshing any source/offer proof.
            # Independent exposed table rims still have to prove the shop;
            # a form or pending reply must not retain labels after it closes.
            if self.shop_open and not self.observations.container_matches(pixels,self.shop_tooltip_rect,
                    (*frame_exclude,*self.observations.cursor_exclusions(pointer))):
                self.retire_shop_source()
                self.request_prices();self.draw_labels(time.time(),False)
                self.update_capture_controls();self.render()
                return
            if entry_changed or cleared_tooltip:self.draw_labels(time.time(),False)
            self.update_capture_controls()
            if was_starting or cleared_tooltip:self.render()
            return
        frame=self.observations.validate_frame(pixels,pointer=pointer,shop_context=self.effective_shop_context(),
            exclude=frame_exclude,source_exclusions=self.shop_source_exclusions)
        if frame.container_lost:
            # A closed shop cannot suppress an inventory occupying its old
            # rectangle while the full-frame reader is catching up.
            self.reader.shop_context=self.reader.shop_rect=self.reader.shop_fingerprint=None
        if frame.panel_changed:
            self.reader.shop_tooltip_bounds=self.shop_tooltip_rect
            if self.shop_tooltip_rect is None:self.reader.request_rescan()
        if frame.retired:
            self.reader.request_rescan()
            self.request_prices()
        if entry_changed:self.draw_labels(time.time(),False)
        self.update_capture_controls()
        if was_starting or cleared_tooltip or frame.changed:self.render()

    def on_reading(self, result):
        if self.mode not in ("live", "screenshot"):
            return
        epoch = result.get('shopViewportEpoch')
        stale_shop=bool(result.get('_shop_stale') or type(epoch) is int and epoch!=self.shop_browsing.epoch)
        deferred_shop=bool(result.get('_shop_deferred'))
        if stale_shop and result.get('hover') and association_state(result.get('tooltipAssociation'))!='inventory-primary':
            return
        if stale_shop or deferred_shop:
            # Shop viewport authority is independent of a current inventory
            # source/title proof from the same immutable capture.
            result={**result,'shop':None,'hover':None}
        self.ocr_ms = result.get("atMs")
        shop = result.get("shop")
        request=result.get('_submitted_request')
        prepared=result.get('_prepared_description_bounds')
        if isinstance(request,SubmittedRequest):image=request.source_image()
        else:
            image = getattr(self.reader,"submitted_image",self.reader.image)
            if self.reader.crop:image = image.copy(self.reader.crop)
        tooltip=result.get('tooltip')
        tooltip=tooltip if isinstance(tooltip,dict) else {}
        supplied_panel=native_panel(result.get('tooltipPanel'),tooltip.get('found'),image,self.annotation_exclusions())
        hover=result.get('hover')
        hover=hover if isinstance(hover,dict) else {}
        shop_tooltip=hover.get('tooltip')
        shop_tooltip=shop_tooltip if isinstance(shop_tooltip,dict) else {}
        exclusions=self.annotation_exclusions()
        if self.shop_price_entry.rectangle is not None:exclusions=(*exclusions,self.shop_price_entry.rectangle)
        latest=self.reader.image.copy(self.reader.crop) if self.reader.crop else self.reader.image
        npc_area=result.get('_npc_shop_area')
        npc_retired=self.retire_npc_shop(QRect(*npc_area)) if npc_area is not None else False
        read_pointer = result.get("pointerAtRead", self.reader.pointer)
        pointer = self.reader.pointer
        read_point = read_pointer
        if self.reader.crop:
            if pointer is not None:pointer=(pointer[0]-self.reader.crop.x(),pointer[1]-self.reader.crop.y())
            if read_point is not None:read_point=(read_point[0]-self.reader.crop.x(),read_point[1]-self.reader.crop.y())
        association=result.get('tooltipAssociation');state=association_state(association)
        context=source_context=None
        if state=='inventory-primary':
            source_context=TooltipAssociation.from_result(result,image,pointer=read_point)
            context=source_context.at_current_position(latest,pointer,exclude=self.annotation_exclusions()) if source_context is not None and source_context.contains_pointer(read_point) else None
            if context is None:state='rejected'
        native = (shop_tooltip or {}).get('found') or ((tooltip or {}).get('found') if shop or self.shop_open else None)
        reuse_panel=False
        proof=self.observations.shop_description_proof
        if native and proof and self.shop_tooltip_rect is not None and state!='inventory-primary':
            try:
                title=QRect(*(native['area'][key] for key in ('x','y','width','height')))
                reuse_panel=(title==proof['name'] and
                    self.observations.description_matches(image,read_point,shop_context=self.effective_shop_context(),exclude=exclusions) and
                    self.observations.description_matches(latest,pointer,shop_context=self.effective_shop_context(),exclude=exclusions))
            except (KeyError,TypeError,ValueError):pass
        bounds=(context.panel if context is not None and state=='inventory-primary' else
                self.shop_tooltip_rect if reuse_panel else
                supplied_panel if supplied_panel is not None else
                description_bounds(image,native.get('area'),exclusions,prepared=prepared,request=request) if native else None)
        # A known list slot supplies identity when our own price labels hide
        # the title. It cannot anchor a panel by itself: independently visible
        # native body pixels and the same shop's exposed guards are required.
        if bounds is None and native and hover and self.shop_rows._page_proven:
            point=result.get('pointerAtRead',self.reader.pointer)
            if point is not None and self.reader.crop:point=(point[0]-self.reader.crop.x(),point[1]-self.reader.crop.y())
            source,_=self.shop_source_row(self.rows,point,point)
            item=self.item_for(source)
            if item:
                candidate=description_bounds(image,native.get('area'),exclusions,source_verified=True)
                if candidate is not None and self.shop_rows.tooltip_guards_match(latest,candidate,exclusions):bounds=candidate
        if bounds is not None and not still_present(latest,bounds,exclusions):bounds=None
        if bounds is None and self.shop_open and self.shop_tooltip_rect is not None and still_present(latest,self.shop_tooltip_rect,exclusions):
            bounds=self.shop_tooltip_rect
        if bounds is not None and self.shop_tooltip_rect is not None:
            if all(abs(a-b)<=3 for a,b in zip(bounds.getRect(),self.shop_tooltip_rect.getRect())):
                bounds=self.shop_tooltip_rect
        bounds_changed=bounds!=self.shop_tooltip_rect
        self.shop_tooltip_rect=bounds
        self.reader.shop_tooltip_bounds=bounds
        if bounds is None or state=='inventory-primary':self.observations.shop_tooltip_from_shop=False
        elif self.shop_source_row(self.rows,read_point,read_point)[0] is not None:
            self.observations.shop_tooltip_from_shop=True
        entry_changed=self.observe_shop_price_entry(latest,self.annotation_exclusions())
        old_entry_reply=bool(self.shop_price_entry.closed_at is not None and isinstance(request,SubmittedRequest)
            and request.started_at<self.shop_price_entry.closed_at)
        shop_read=(self.observations.observe_shop(shop,image,latest,pointer=pointer,read_point=read_point,
            panel=bounds,exclude=exclusions,source_exclude=self.shop_source_exclusions(bounds))
            if not stale_shop and not deferred_shop and not old_entry_reply and self.shop_price_entry.rectangle is None else None)
        entry_restored=self.shop_price_entry.accept(request.started_at if isinstance(request,SubmittedRequest) else time.monotonic(),
            verified=bool(not stale_shop and shop_read is not None and shop_read.shop is not None
                          and not shop_read.retry and self.shop_rows._page_proven),
            closed=bool(not stale_shop and shop_read is not None and not self.shop_open))
        self.reader.shop_tooltip_bounds=self.shop_tooltip_rect
        if shop_read is not None and shop_read.retry:
            self.reader.request_rescan()
        if shop_read is not None and shop_read.viewport_changed:
            self.card_sightings.discard(False)
            self.reader.request_rescan()
        rows=self.rows
        result={**result,'shop':shop_read.shop if shop_read is not None else None}
        found = tooltip.get("found") if isinstance(tooltip, dict) else None
        separate_header=False
        if found and bounds is not None:
            try:
                header=QRect(*(found['area'][key] for key in ('x','y','width','height')))
                separate_header=header.width()>=40 and header.height()>=8 and image.rect().contains(header) and not bounds.intersects(header)
            except (KeyError,TypeError,ValueError):pass
        eligible = self.hover_enabled and pointer is not None and (state=='inventory-primary' or
            not result.get("hover") and not pointer_in_shop(pointer, self.effective_shop_context())
            and (not self.observations.shop_tooltip_from_shop or separate_header))
        if state=='rejected':eligible=False
        raw_found=found
        found = found if eligible else None
        title_proof=None
        title_current=False
        bound_inventory=bool(state=='inventory-primary' and context is not None
                             and context.header is not None and context.title is not None
                             and context.title.semantic)
        if found:
            found = self.tooltip_names.resolve(found,image,self.catalog,source_bound=bound_inventory)
            name = found.get("name")
            area = found.get("area") or {}
            read_point = read_pointer
            if read_point is not None and self.reader.crop:
                read_point = (read_point[0] - self.reader.crop.x(), read_point[1] - self.reader.crop.y())
            try:
                box = QRect(int(area["x"]), int(area["y"]), int(area["width"]), int(area["height"]))
                # This is the name line, not the whole tooltip. Tall tooltips
                # can place it well above the pointer near the screen's edge.
                near = read_point is not None and box.adjusted(-640, -640, 640, 640).contains(QPoint(*read_point))
                popup=context.panel if context is not None else (
                    supplied_panel if supplied_panel is not None and supplied_panel.contains(box) else
                    bounds if bounds is not None and bounds.contains(box) else description_bounds(image,area,exclusions,prepared=prepared,request=request))
                pinned=bool(found.get('pinned') and popup and still_present(latest,popup,exclusions))
                moved = read_point is None or max(abs(pointer[0] - read_point[0]), abs(pointer[1] - read_point[1])) > 64
                if context is not None and state=='inventory-primary':near=True;moved=False
                elif popup is not None and not found.get('pinned'):
                    # A newly sampled pointer can precede the captured game
                    # cursor. An old popup far from that source must not be
                    # reattached to the new inventory/equipment item.
                    near=bool(near and read_point is not None and popup.adjusted(-64,-64,64,64).contains(QPoint(*read_point)))
                known = bool(name and (self.catalog is None or self.catalog.candidates(name, found.get("tier"))))
                cursor_masks=self.observations.cursor_exclusions(pointer)
                # A freshly opened pane can occupy the previous cursor path.
                # Use only the current hand here. The bound title proof also
                # checks its captured hand and every exposed stroke. Shop and
                # generic comparisons keep the full cursor trail.
                title_exclude=tuple(exclusions)+(cursor_masks[:1] if bound_inventory else cursor_masks)
                if context is not None and state=='inventory-primary':
                    # The association checks the cell/header/frame and its
                    # source-bound title raster together. Do not independently
                    # reject the same title's scenery-blended antialias pixels.
                    title_proof=context.title
                    title_current=bool(title_proof and source_context is not None and source_context.title is not None
                        and box==QRect(*source_context.title.rect) and source_context.matches(image,read_point,exclude=tuple(QRect(*rect) for rect in request.annotations) if isinstance(request,SubmittedRequest) else exclusions)
                        and context.matches(latest,pointer,exclude=self.annotation_exclusions())
                        and title_proof.matches(latest,panel=popup,pointer=pointer,exclude=title_exclude,antialias=True))
                else:
                    title_proof=capture_title(image,box,panel=popup,pointer=read_point,exclude=title_exclude)
                    title_current=bool(title_proof and title_proof.matches(latest,panel=popup,pointer=pointer,exclude=title_exclude))
                if not known and near and not moved and not result.get('tooltipRetried') and hasattr(self.reader,'retry_tooltip'):
                    source_bound=state=='inventory-primary'
                    if not source_bound or title_current:
                        self.reader.retry_tooltip(name_key(found,image,source_bound=bound_inventory),
                                                  source_bound=source_bound)
                # A tight marker-free crop can be narrower than the usual
                # 40px title. Require an independently bound exact catalog ID.
                short_title=(bound_inventory and 20<=box.width()<40 and name and self.catalog
                             and len(self.catalog.names.get(identity_key(name), ()))==1)
                if not (known and title_current and (box.width() >= 40 or short_title) and box.height() >= 8
                        and (pinned or near and not found.get('pinned')) and (pinned or not moved)):
                    found = None
                else:
                    found = {**found, "_pointer": list(read_pointer),**({'_association_token':context.token} if context is not None else {})}
                    if context is not None and state=='inventory-primary':
                        found.pop('pinned',None)
                        found={**found,'area':dict(zip(('x','y','width','height'),context.title.rect)),
                               '_pointer':list(self.reader.pointer)}
            except (KeyError, TypeError, ValueError):
                found = None
        previous=self.tooltip_reference.current(latest,pointer,exclude=self.annotation_exclusions()) if self.hover_enabled else None
        if (found is not None and previous is not None and self.tooltip_reference.context is not None
                and context is not None and context.token==self.tooltip_reference.context.token):
            old_item=self.item_for(previous);new_item=self.item_for(found)
            if old_item is not None and (new_item is None or new_item.game_id!=old_item.game_id):
                # Exact unchanged title/source pixels outweigh a new OCR guess.
                # It must not replace the item or establish circulation for it.
                found=raw_found=None;context=None;title_proof=None
                metrics=getattr(self.reader,'metrics',None)
                if metrics is not None:metrics.record('description.ocr_conflict')
        # Only this fresh native read may establish circulation. The following
        # retention step can preserve presentation but is never release proof.
        self.observe_native_availability(result,image,latest,rows=rows,
            description=raw_found if found is not None else None,association=source_context if state=='inventory-primary' else None)
        # A failed fresh OCR attempt is not contrary screen evidence. Existing
        # inventory proof still checks this frame's cell/header/primary title
        # and both panels, independently of the returned metadata or shop epoch.
        prior_context=self.tooltip_reference.context
        independently_bound=bool(prior_context is not None and prior_context.header is not None and prior_context.title is not None)
        held_description=(self.hover_enabled and (independently_bound or (self.tooltip_reference.found or {}).get('pinned'))
                          and self.tooltip_reference.current(latest,pointer,exclude=self.annotation_exclusions()) is not None)
        newly_read=found is not None
        found=self.tooltip_reference.observe(found,latest,pointer,
            allow=bool(held_description or eligible and (not raw_found or not raw_found.get('name') or found is not None)),
            context=context if state=='inventory-primary' else None,title=title_proof,exclude=self.annotation_exclusions(),
            prepared=prepared,request=request)
        self.tooltip_context=self.tooltip_reference.context if found else None
        self.reader.tooltip_title_proof=self.tooltip_reference.title if found else None
        self.reader.tooltip_association=self.tooltip_context
        if found is not None and not newly_read:
            metrics=getattr(self.reader,'metrics',None)
            if metrics is not None:metrics.record('description.retained')
        if found:
            self.reader.tooltip_rect=QRect(*(found['area'][key] for key in ('x','y','width','height')))
        elif source_context is not None and not title_current:
            # A blocked first presentation cannot mark the captured title as
            # reusable. Let the next fresh frame retry after the mask clears.
            self.reader.tooltip_fingerprint=None
        if found and separate_header:self.observations.shop_tooltip_from_shop=False
        previous_description=self.shop_description
        read_point=read_pointer
        if read_point is not None and self.reader.crop:read_point=(read_point[0]-self.reader.crop.x(),read_point[1]-self.reader.crop.y())
        previous_description_proof=self.shop_description_proof
        if shop_read is not None and not shop_read.retry:
            self.update_shop_description(shop_tooltip.get('found'),rows,image,latest,pointer,read_point,
                                         allow=bool(hover) and state!='inventory-primary')
        if (self.shop_description and self.shop_description_proof is not previous_description_proof
                and isinstance(shop_tooltip.get('found'),dict)):
            self.observe_native_availability(result,image,latest,description=shop_tooltip['found'])
        changed = npc_retired or entry_changed or entry_restored or bounds_changed or (shop_read is not None and shop_read.changed) or found != self.tooltip_result or self.shop_description!=previous_description
        self.tooltip_result = found
        quotes_changed=self.request_prices(refresh=False)
        self.update_price_status()
        if changed or quotes_changed:
            # The independent canvas can paint already cached references
            # before the control panel lays out item cards and recent history.
            self.draw_labels(time.time(),time.time()-self.last_screen>3)
            self.render(update_overlay=False)

    def observe_native_availability(self,result,image,latest,*,rows=(),description=None,association=None):
        """Promote fresh, exact native item identities after independent pixel guards."""
        reader=self.reader;now=time.monotonic();stamp=result.get('atMs')
        if (self.mode!='live' or self.closing or not self.catalog or not getattr(reader,'auto_active',False)
                or getattr(reader,'live_source',False) is not True or reader.crop is not None
                or getattr(reader,'paused',False) or type(stamp) is not int or stamp<=0
                or not 0<=now-stamp/1000<=3 or not 0<=now-getattr(reader,'last_frame',0)<=3
                or not 0<=now-getattr(reader,'last_locator_check',0)<=3
                or stamp>reader.last_frame*1000+1 or image.isNull() or latest.isNull() or image.size()!=latest.size()):return False
        game=getattr(reader,'game_area',None);guards=getattr(reader,'game_guards',())
        if not isinstance(game,QRect) or game.isEmpty() or not image.rect().contains(game) or not latest.rect().contains(game):return False
        if not 2<=len(guards)<=12:return False
        for rect,digest in guards:
            if (not isinstance(rect,QRect) or not game.contains(rect)
                    or not reader.guard_matches(image,rect,digest) or not reader.guard_matches(latest,rect,digest)):return False
        captured_at=time.time()-(now-stamp/1000);exclusions=self.annotation_exclusions();changed=False

        def rectangle(value):
            if not isinstance(value,dict):return None
            parts=[value.get(k) for k in ('x','y','width','height')]
            if any(type(n) is not int for n in parts) or parts[2]<12 or parts[3]<8:return None
            rect=QRect(*parts)
            return rect if game.contains(rect) else None

        def observe(native,surface):
            nonlocal changed
            if not isinstance(native,dict) or any(native.get(k) for k in ('covered','retained','reference_only','listing_old','presentation_held')):return
            name=native.get('name')
            if not isinstance(name,str):return
            matches=self.catalog.names.get(identity_key(name),[])
            if len(matches)!=1:return
            item=matches[0];tier=native.get('tier') if item.tier is not None else None
            # Native row enums are lowercase; descriptions carry the tier in
            # their full title and have no separate tier field.
            tiers={value.casefold():value for value in ('Lesser','Intermediate','Greater','Chaos')}
            if tier is not None:
                if not isinstance(tier,str) or tier.casefold() not in tiers:return
                tier=tiers[tier.casefold()]
            elif item.tier is not None:
                if not identity_key(name).endswith(':'+item.tier.casefold()):return
                tier=item.tier
            if tier!=item.tier:return
            changed=self.reference.observe_screen(self.catalog,game_id=item.game_id,visible_name=name,tier=tier,
                surface=surface,captured_at=captured_at,game_verified=True,panel_verified=True,mode=self.mode,notify=False) or changed

        shop=result.get('shop');state=self.shop_rows
        if (isinstance(shop,dict) and state.active and state._page_proven and state.guards
                and shop.get('area')==state.area
                and all(state.guard_matches(frame,rect,proof,exclusions) for frame in (image,latest) for rect,proof in state.guards)):
            native_rows=shop.get('rows') or []
            for row in rows:
                if not isinstance(row,dict) or any(row.get(k) for k in ('covered','retained','reference_only','listing_old','presentation_held')):continue
                price=row.get('price');rect=rectangle(row.get('area'))
                if not isinstance(price,dict) or any(type(price.get(k)) is not int or price[k]<=0 for k in ('quantity','mesos')):continue
                if (rect is None or row.get('shop_page')!=state.page_revision or row.get('shop_slot')!=state.relative_slot(row)
                        or any(rect.intersects(hidden) for hidden in exclusions) or image.copy(rect)!=latest.copy(rect)):continue
                native=next((value for value in native_rows if isinstance(value,dict) and value.get('area')==row.get('area')
                    and value.get('name')==row.get('name') and value.get('price')==price and value.get('tier')==row.get('tier')),None)
                if native is not None:observe(native,'shop-row')

        if isinstance(description,dict):
            rect=rectangle(description.get('area'))
            if (rect is not None and rect.width()>=40 and rect.height()<=32
                    and not any(rect.intersects(hidden) for hidden in exclusions)):
                if association is not None:
                    current=association.at_current_position(latest,reader.pointer,exclude=exclusions)
                    target=current.regions[0] if current is not None and current.regions else None
                    read_point=result.get('pointerAtRead',reader.pointer)
                    submitted=result.get('_submitted_request')
                    original_masks=tuple(QRect(*r) for r in submitted.annotations) if isinstance(submitted,SubmittedRequest) else exclusions
                    proven=bool(association.regions and association.regions[0]==rect and target is not None and game.contains(target)
                        and not any(target.intersects(hidden) for hidden in exclusions)
                        and association.matches(image,read_point,exclude=original_masks)
                        and image.copy(rect)==latest.copy(target))
                else:
                    panel=description_bounds(image,description.get('area'),exclusions,
                        prepared=result.get('_prepared_description_bounds'),request=result.get('_submitted_request'))
                    proven=bool(panel is not None and game.contains(panel) and panel.contains(rect) and still_present(latest,panel,exclusions)
                                and image.copy(rect)==latest.copy(rect))
                if proven:observe(description,'item-description')
        if changed and not getattr(self,'native_availability_refresh_pending',False):
            self.native_availability_refresh_pending=True
            def refresh():
                self.native_availability_refresh_pending=False
                if not self.closing:self.on_reference_data()
            QTimer.singleShot(0,refresh)
        return changed

    def clear_shop_description(self):
        return self.observations.clear_description()

    def shop_description_matches(self,image,pointer):
        return self.observations.description_matches(image,pointer,shop_context=self.effective_shop_context(),
            exclude=self.annotation_exclusions())

    @staticmethod
    def shop_source_row(rows,pointer,read_point):
        return PriceObservations.source_row(rows,pointer,read_point)

    def update_shop_description(self,native,rows,image,latest,pointer,read_point,*,allow):
        self.observations.update_description(native,rows,image,latest,pointer,read_point,allow=allow,
            shop_context=self.effective_shop_context(),exclude=self.annotation_exclusions())

    def annotation_exclusions(self):
        if self.screen_index is None or self.reader.image.isNull():return []
        geometry=self.screens[self.screen_index].geometry()
        sx,sy=self.reader.image.width()/geometry.width(),self.reader.image.height()/geometry.height()
        ox,oy=(self.reader.crop.x(),self.reader.crop.y()) if self.reader.crop else (0,0)
        return [QRect(round(x*sx)-ox,round(y*sy)-oy,round(w*sx),round(h*sy)) for x,y,w,h in getattr(self.overlay,'layout_boxes',[])]

    def on_catalog(self, catalog):
        self.catalog = catalog
        self.catalog_loading = False
        self.catalog_error = ""
        self.on_reference_data()
        if catalog.warning:
            self.last_diagnostic = catalog.warning
        self.request_prices()
        self.render()

    def shop_identity(self,row):
        return self.observations.shop_identity(row)

    def prices_active(self):
        return bool(self.prices_enabled and self.catalog and self.mode in ("live", "screenshot")
                    and (self.mode != "live" or self.last_screen and time.time() - self.last_screen <= 8)
                    and (not self.reader.auto_active or self.reader.game_area is not None))

    def request_prices(self,*,refresh=True):
        if not self.prices_active():
            self.service.clear_visible()
            return False
        observations = ([self.tooltip_result] if self.tooltip_result else []) + self.rows
        items = []
        for row in observations:
            if not row.get('name'):
                continue
            item = self.item_for(row)
            if item:
                items.append(item)
        # Snapshot lookups deliver synchronously. A new six-item shop should
        # update its views once, rather than rebuilding the page six times
        # before the first complete overlay can be submitted.
        collecting=getattr(self,'_collecting_quotes',False)
        revision=getattr(self,'_quote_revision',0)
        self._collecting_quotes=True
        try:self.service.observe(items)
        finally:self._collecting_quotes=collecting
        changed=getattr(self,'_quote_revision',0)!=revision
        if changed and not collecting:
            self.database_panel.update_market()
            self.update_price_status()
            if refresh:self.render()
        return changed

    def on_price_state(self):
        if not self.closing:
            self.reference.observe_market(self.catalog,getattr(self.service,'snapshot',None))
            self.database_panel.update_market()
            snapshot=getattr(self.service,'snapshot',None)
            self.top_movers.set_source(snapshot, self.search_panel.catalog)
            generation=(snapshot.meta or {}).get('checked_at') if snapshot else None
            if self.catalog and generation is not None and generation!=self.quote_generation:
                self.quote_generation=generation
                selected=self.search_panel.selected
                identities=set(self.quotes)
                identities.update(item.game_id for row in self.rows+([self.tooltip_result] if self.tooltip_result else [])
                    if (item:=self.item_for(row)) is not None)
                if selected:identities.add(selected.game_id)
                for item in self.catalog.items:
                    if item.game_id not in identities:continue
                    quote=self.service.reference(item)
                    self.quotes[item.game_id]=quote
                    self.search_panel.accept_quote(item.game_id,quote)
            item = self.search_panel.selected
            self.search_panel.set_state(self.service.state_for() if item else "")
            self.update_price_status()
            self.render()

    def on_quote(self, item_id, quote):
        self.quotes[item_id] = quote
        self._quote_revision=getattr(self,'_quote_revision',0)+1
        self.errors.pop(item_id, None)
        self.search_panel.accept_quote(item_id,quote)
        if getattr(self,'_collecting_quotes',False):return
        self.database_panel.update_market()
        self.update_price_status()
        self.render()

    def on_error(self, item_id, message):
        self.errors[item_id] = message
        self.last_diagnostic = message
        self.search_panel.accept_error(item_id,message)
        if not item_id:
            retrying = getattr(self.service, "catalog_retrying", False)
            self.catalog_loading = retrying
            self.catalog_error = "" if retrying else catalog_error_text(message)
            self.search_panel.show_catalog_error(message, retrying=retrying)
        self.update_price_status()
        self.render()

    def update_price_status(self):
        observations = self.rows + ([self.tooltip_result] if self.tooltip_result else [])
        failed = any((item := self.item_for(row))
                     and item.game_id in self.errors for row in observations)
        snapshot = self.service.snapshot_summary() if hasattr(self.service, "snapshot_summary") else ""
        updater=getattr(self.service,'snapshot_updater',None)
        source_old=bool(updater and updater.source_old())
        warning=bool(updater and (updater.error or source_old))
        self.search_panel.set_market_status(snapshot, warning)
        button = self.search_panel.market_refresh
        if not updater or not getattr(updater,'enabled',True):
            button.motion.reset()
        else:
            button.motion.set_busy(getattr(updater,'busy',False),failed=bool(updater.error))
        button.setEnabled(bool(updater and updater.can_refresh()))
        wait = updater.manual_wait() if updater else 0
        button.setToolTip(f'Check again in {wait} seconds.' if wait else 'Check MesoWatch for a newer reference for all items.')
        self.status_label.setText("Some market references are unavailable; cached prices are kept." if failed else snapshot or "Market references cached locally")

    def tick(self):
        self.align_shared_display()
        self.update_price_status()
        self.sync_tracking_context()
        self.weekly_usage.consider(self.mode == 'live' and getattr(self.reader, 'tracking_ready', False))
        self.render()
        if self.tabs.currentIndex() == self.search_tab_index:
            self.search_panel.render()
        if self.mode in ("live", "screenshot") or self.tabs.currentIndex() == self.search_tab_index:
            self.request_prices()

    def refresh_market(self):
        self.service.refresh_market()

    def quote_for(self, item):
        quote = self.quotes.get(item.game_id) if item else None
        if (quote and quote.game_id == item.game_id and quote.world == WORLD
                and quote.condition == "clean" and quote.per_set == item.per_set):
            return quote
        return None

    def standard_reference_item(self, row):
        if not row or '_item_id' in row:
            return None
        return self.standard_items.get(identity_key(row.get('name') or ''))

    def screen_quote(self, item, row):
        """Keep a standard price hint separate from the observed item's identity."""
        if item:
            return self.quote_for(item), None
        standard = self.standard_reference_item(row)
        if standard is None:
            return None, None
        if standard.cash and not same_artwork(self.catalog.candidates(standard.name), self.thumbnails.image):
            return None, None
        result = market_lookup(self.service, standard)
        quote = result.quote
        if (result.reason == 'priced' and quote and number(quote.price) and quote.game_id == standard.game_id
                and quote.world == WORLD and quote.condition == 'clean' and quote.per_set == standard.per_set):
            return quote, standard
        return None, None

    def empty_card(self):
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(8)
        if not self.prices_enabled:
            title,detail='Prices paused',f'Press {self.hotkey_description or self.hotkey_sequence} to resume prices.'
        elif self.mode == "idle":
            title = "Let's find your first price" if not self.first_price_seen else "Ready when you are"
            detail = "Choose a display above, then click Start reading. You can also search for an item above without screen sharing."
        elif self.mode == "paused":
            title, detail = "Reading is paused", "Resume to show price labels again."
        elif self.capture_starting:
            title, detail = (("Finish screen sharing", "Use the OS chooser to share the selected display or the full workspace.")
                             if uses_system_picker() else ("Connecting to the display", "Waiting for the first image…"))
        elif self.catalog_error:
            title, detail = "Item names are unavailable", self.catalog_error
        elif self.catalog_loading:
            title, detail = "Getting item names ready", "The first launch downloads the Classic World item list. Saved item names are reused on later launches."
        elif self.mode == "live" and self.reader.auto_active and self.reader.game_area is None:
            title, detail = "Waiting for the game area", "Keep the bottom status bar visible. The minimap can be moved or closed. You can also select an area under Settings → Limit the reading area."
        elif self.mode == "screenshot":
            title, detail = "No items found in this image", "Use a clear screenshot with full item names and visible prices. Live reading is available from Start reading above."
        elif self.shop_open and not self.rows:
            title,detail="Shop detected · no listings","Open a populated shop or hover an inventory item to see market prices."
        else:
            title, detail = "Ready to price an item", "Open a Classic World player shop, or hover over an item in inventory / equipment. Keep its name and shop price visible."
        layout.addWidget(label(title, "font-size: 15px; font-weight: 650; color: #e8d2ac", True))
        layout.addWidget(label(detail, "color: #b4bfcc; font-size: 12px", True))
        if self.catalog_error and not self.catalog_loading:
            retry = QPushButton("Retry item names")
            retry.clicked.connect(self.retry_catalog)
            layout.addWidget(retry)
        return frame

    def render(self,*,update_overlay=True):
        if not isValid(self) or getattr(self,'closing',False):return
        if not hasattr(self, "cards_layout"):
            return
        if not self.prices_active():
            self.service.clear_visible()
        self.update_capture_controls()
        now = time.time()
        screen_old = not self.last_screen or now - self.last_screen > 8
        if self.shop_description:
            image=self.reader.image.copy(self.reader.crop) if self.reader.crop else self.reader.image
            pointer=self.reader.pointer
            if pointer and self.reader.crop:pointer=(pointer[0]-self.reader.crop.x(),pointer[1]-self.reader.crop.y())
            if self.mode!='live' or not self.prices_active() or not self.shop_description_matches(image,pointer):self.clear_shop_description()
        observations = self.rows + ([self.tooltip_result] if self.tooltip_result else [])
        normal_card_rows=self.card_sightings.observe(self.rows,self.tooltip_result,
            retain=self.mode=='live' and not screen_old and self.prices_enabled,
            context=(self.screen_index,self.reader.crop.getRect() if self.reader.crop else None),
            page=self.shop_rows.page_revision,identity=self.card_identity)
        card_rows=[]
        for row,hovered in normal_card_rows:
            presentation=self.shop_rows.presentation_for(row) if not hovered and not row.get('price') else None
            card_rows.append(({**row,'price':presentation,'_offer_context':'last_seen'} if presentation else row,hovered))
        card_rows=self.card_sightings.distinct_offers(card_rows,self.item_for)
        self.screen_card_count=len(card_rows)
        active={item.game_id for row,_ in card_rows if (item:=self.item_for(row))}
        if self.catalog:
            if self.mode in ('live','screenshot') and not screen_old and self.prices_enabled:self.recent_items.observe(observations,self.catalog,now,active=active)
            else:self.recent_items.active=active
        paint_prices=(self.tabs.currentIndex()==self.search_tab_index and not self.isMinimized()
                      and (not getattr(self,'_ever_shown',False) or self.isVisible()))
        if not paint_prices:
            if update_overlay:self.draw_labels(now,screen_old)
            return
        self.refresh_selected_offer()
        if self.catalog:
            self.recent_items.refresh(self.service,self.ttl,now)
        structure=tuple((hovered,item.game_id if (item:=self.item_for(row)) else row.get('name'))
                        for row,hovered in card_rows)
        if not structure:
            structure=('empty',self.mode,self.shop_open,self.capture_starting,self.catalog_error,self.catalog_loading,self.reader.game_area is not None,bool(self.recent_items.rows_by_id))
        previous=getattr(self,'screen_card_structure',None)
        structure_changed=previous!=structure
        if structure_changed:self.card_area.begin()
        self.screen_card_structure=structure
        # Keep the UI small at rest. Rebuild only when content/state changes or
        # the five-second age bucket changes; screen frames never rebuild cards.
        visible=[]
        references=[]
        for row,hovered in card_rows:
            item=self.item_for(row)
            quote, standard = self.screen_quote(item, row)
            references.append((item, quote, standard))
            price=row.get('price') or {}
            visible.append((hovered,item.game_id if item else row.get('name'),row.get('tier'),
                            price.get('quantity'),price.get('mesos'),quote,standard,
                            row.get('shop_page'),row.get('shop_slot'),row.get('_offer_context'),
                            bool(item and item.game_id in self.errors),
                            quote.cache_valid(now,self.ttl) if quote else False,
                            quote.fresh(now,self.ttl) if quote else False,
                            age_text(now-quote.observed_at) if quote and quote.observed_at is not None else '',
                            self.service.state_for() if item else '',
                            self.lookup_reason_for(item)))
        card_key = (tuple(visible),structure,
                    self.mode, self.shop_open, screen_old, self.capture_starting, self.catalog_loading,
                    self.catalog_error, id(self.catalog), self.ttl,self.prices_enabled,bool(self.recent_items.rows_by_id),self.reader.game_area is not None)
        if card_key != getattr(self, "card_key", None):
            self.card_key = card_key
            position = self.scroll.verticalScrollBar().value()
            used = set()
            ordered = []
            if structure_changed:self.card_area.setProperty('suppressMotion',True)
            if not card_rows and not self.recent_items.rows_by_id:
                key = ("empty",self.mode,self.shop_open,self.capture_starting,self.catalog_error,self.catalog_loading,
                       self.reader.game_area is not None)
                used.add(key)
                if key not in self.card_views:self.card_views[key]=self.empty_card()
                ordered.append(self.card_views[key])
            desired=[];occurrences={}
            for row,hovered in card_rows:
                item=self.item_for(row)
                identity=(hovered,item.game_id if item else row.get('name'))
                occurrence=occurrences.get(identity,0);occurrences[identity]=occurrence+1
                desired.append((*identity,occurrence))
            replacements={key:card for key,card in self.card_views.items() if key not in desired and hasattr(card,'update_data')
                          and not isinstance(card,EntryDetails) and not getattr(card,'selected_mode',False)}
            detail_replacements={key:card for key,card in self.card_views.items()
                                 if key not in desired and isinstance(card,EntryDetails) and card.entry.kind=='items'}
            for key, (row, hovered), (item, quote, standard) in zip(desired, card_rows, references):
                data = dict(item=item, row=row, quote=quote, now=now, ttl=self.ttl,
                                  paused=self.mode == "paused" or not self.prices_enabled, old_capture=self.mode == "live" and screen_old,
                                  lookup_error=bool(item and item.game_id in self.errors), hovered=hovered,
                                  context_name='Linked item' if hovered and row.get('pinned') else None,
                                  lookup_state=self.service.state_for() if item else "",
                                  lookup_reason=self.lookup_reason_for(item),
                                  open_source=self.open_source)
                if standard:data['standard'] = standard
                used.add(key)
                detailed=bool(hovered and item)
                if detailed:data['context_name']=item_caption(item)
                record=item_record(self.search_panel,item) if detailed else None
                if key in self.card_views and detailed and not matches_item_card(self.card_views[key],item,record):
                    old=self.card_views[key]
                    if not (record and isinstance(old,EntryDetails) and old.rebind_item(*record,automatic=True,**data)):
                        self.card_views.pop(key);self.cards_layout.removeWidget(old);retire_widget(self,old)
                if key in self.card_views:
                    card = self.card_views[key]
                    card.update_data(**data,selected=detailed)
                else:
                    old_key=next((old_key for old_key in replacements if old_key[0] is hovered),None) if not detailed else None
                    if old_key is not None:
                        card=replacements.pop(old_key);self.card_views.pop(old_key)
                        card.update_data(**data);self.card_views[key]=card
                    elif detailed:
                        old_detail=next(iter(detail_replacements),None) if record else None
                        if old_detail is not None:
                            card=detail_replacements.pop(old_detail);self.card_views.pop(old_detail)
                            card.rebind_item(*record,automatic=True,**data);self.card_views[key]=card
                        elif record and self.spare_detail_card is not None:
                            card=self.spare_detail_card;self.spare_detail_card=None
                            if matches_item_card(card,item,record):
                                card.tabs.setCurrentIndex(0);card.sources_activated=False;card.update_data(**data)
                            else:card.rebind_item(*record,automatic=True,**data)
                            card.set_active(True)
                            self.card_views[key]=card
                        else:
                            card=self.card_views[key]=make_item_card(self.search_panel,item,record,automatic=True,**data)
                            card.tabs.bind_viewport(self.scroll.viewport())
                            card.detail_height=card.tabs.height()
                            card.tabs.height_changed.connect(lambda card=card:self.detail_card_resized(card))
                    else:
                        if self.spare_shop_cards:
                            card=self.spare_shop_cards.pop();card.update_data(**data)
                        else:
                            card=price_card(watchlist=self.watchlist,**data)
                            card.activated.connect(self.open_shop_card)
                        self.card_views[key]=card
                        card.set_selectable(not hovered and item is not None)
                if not detailed and hasattr(card,'set_selectable'):card.set_selectable(not hovered and item is not None)
                ordered.append(card)
                card.setProperty('gameItemId',item.game_id if item else None)
                card.thumbnail.setVisible(item is not None)
                if item:card.thumbnail.set_image(self.thumbnails.image(item.game_id))
            for key in list(self.card_views):
                if key not in used:
                    card = self.card_views.pop(key)
                    self.cards_layout.removeWidget(card)
                    if isinstance(card,EntryDetails) and card.entry.kind=='items':
                        card.set_active(False);card.hide()
                        card.summary_card.content_row={}
                        if self.spare_detail_card is not None:retire_widget(self,self.spare_detail_card)
                        self.spare_detail_card=card
                    elif hasattr(card,'selected_mode') and not card.selected_mode and len(self.spare_shop_cards)<4:
                        card.hide();card.content_row={};self.spare_shop_cards.append(card)
                    else:retire_widget(self,card)
            for index,card in enumerate(ordered):
                if self.cards_layout.indexOf(card)!=index:self.cards_layout.insertWidget(index,card)
                # Reparenting into a layout hides a newly created widget until
                # Qt's queued show event. Show it after insertion so this frame's
                # height measurement includes the actual card, not just summary.
                card.show()
            # An empty wrapper must not reserve a cached size-hint while the
            # outgoing card waits for deferred deletion. History owns this space
            # as soon as the GUI grace expires, without a new game-area event.
            if card_rows:
                self.screen_heading.setText(f'On-screen items · {len(card_rows)}')
            self.screen_heading.setVisible(bool(card_rows))
            self.card_list.setVisible(bool(ordered))
            self.card_area.setProperty('suppressMotion',False)
            self.card_area.complete()
            self.scroll.verticalScrollBar().setValue(position)
            self.update_reference_context()
        self.update_price_layout()
        if update_overlay:self.draw_labels(now, screen_old)

    def draw_labels(self, now, screen_old):
        self.overlay.capture_at=getattr(self.reader,'last_price_capture_at',0)
        if self.screen_index is None:
            self.pickup_artwork.for_item(None)
            self.watch_encounters.apply([], self.watchlist.ids)
            self.overlay.update([0, 0, 1, 1], [], hover_enabled=False)
            return
        geometry = self.screens[self.screen_index].geometry()
        annotations = []
        ready_price = False
        # Whole-screen pixels establish an unambiguous coordinate space. A shared
        # window alone has no globally readable position under Wayland.
        image = self.reader.image
        dpr = self.screens[self.screen_index].devicePixelRatio()
        screen_matches = (not image.isNull() and abs(image.width() - geometry.width() * dpr) <= 2
                          and abs(image.height() - geometry.height() * dpr) <= 2)
        game_visible = not self.reader.auto_active or self.reader.game_area is not None
        if self.prices_enabled and self.labels_enabled and self.mode == "live" and not screen_old and screen_matches and self.catalog and game_visible:
            sx, sy = geometry.width() / image.width(), geometry.height() / image.height()
            crop = self.reader.crop
            offset_x, offset_y = (crop.x(), crop.y()) if crop else (0, 0)
            entry=self.shop_price_entry.rectangle if self.shop_open else None
            entry_box=([round((entry.x()+offset_x)*sx),round((entry.y()+offset_y)*sy),
                        round(entry.width()*sx),round(entry.height()*sy)] if entry is not None else None)
            for row in self.rows:
                if not row.get('name'):
                    continue
                area = row["area"]
                item = self.item_for(row)
                quote, standard = self.screen_quote(item, row)
                state = self.service.state_for() if item or standard else ""
                status = reference_status(quote, state, now, self.ttl)
                price = row.get("price") or {}
                verdict = compare(item, price.get("quantity"), price.get("mesos"), quote, now, self.ttl)
                compatible=bool(item and quote and quote.game_id==item.game_id and quote.world==WORLD
                    and quote.condition=='clean' and quote.per_set==item.per_set and quote.fresh(now,self.ttl))
                presentation=self.shop_rows.presentation_for(row) if compatible else None
                presentation_held=bool(presentation and not row.get('price'))
                if presentation_held:
                    verdict=compare(item,presentation.get('quantity'),presentation.get('mesos'),quote,now,self.ttl)
                if quote and quote.price is not None and (standard or quote.fresh(now,self.ttl)):
                    ready_price = ready_price or quote.fresh(now,self.ttl)
                    text = listing_text(mesos(quote.price),status,
                                        clean=bool(item and item.equipment and not item.cash),
                                        standard=bool(standard),held=presentation_held,
                                        old=row.get('listing_old'),name_only=row.get('nameOnly'),
                                        verdict=verdict.label)
                elif quote and quote.price is None:
                    text = self.missing_reference_text(item, row, quote)
                    if state in ("queued", "refreshing"):
                        text += " • " + state
                elif quote:
                    text = listing_text(mesos(quote.price),status,
                                        clean=bool(item and item.equipment and not item.cash))
                elif item:
                    text = "FM " + status if state else self.missing_reference_text(item,row)
                else:
                    text = self.missing_reference_text(item, row)
                slot=row.get('shop_slot') or self.shop_rows.relative_slot(row)
                if slot is None:continue
                page=row.get('shop_page',self.shop_rows.page_revision)
                annotations.append({"x": round((area["x"] + area["width"] + offset_x) * sx) + 24,
                                    "y": round((area["y"] + offset_y + area["height"] / 2) * sy) - 12,
                                    "name": item.name if item else row.get("name") or "Unresolved item",
                                    "text": text, "color": COLORS[verdict.tone],
                                    "key": f"shop:{page}:{item.game_id if item else row.get('name')}:{tuple(slot)}",
                                    "shop_page":page,"shop_slot":list(slot),"presentation_held":presentation_held,
                                    "viewport_epoch": self.shop_browsing.epoch,
                                    "item_id": item.game_id if item else None,
                                    "content_id":[item.game_id if item else row.get('name'),quote.price if quote else None],
                                    "animate_move": True,"kind":"shop","shop_entry":entry_box,
                                    "deal_delta":f"{verdict.delta:+.0f}%" if verdict.delta is not None else ""})
        if self.prices_enabled and self.labels_enabled and self.hover_enabled and self.tooltip_result and self.mode == "live" and not screen_old and screen_matches and self.catalog and game_visible:
            found = self.tooltip_result
            area = found["area"]
            item = self.item_for(found)
            quote, standard = self.screen_quote(item, found)
            state = self.service.state_for() if item or standard else ""
            status = reference_status(quote, state, now, self.ttl)
            sx, sy = geometry.width() / image.width(), geometry.height() / image.height()
            crop = self.reader.crop
            ox, oy = (crop.x(), crop.y()) if crop else (0, 0)
            if quote and quote.price is not None:
                fresh = quote.fresh(now, self.ttl)
                ready_price = ready_price or fresh
                variant = ' • standard variant' if standard else ' • clean' if item and item.equipment and not item.cash else ''
                text = f"FM {mesos(quote.price)} mesos{variant} • {status}"
                if fresh and (quote.sample_count < 5 or quote.uncertain):
                    text += " • few reports"
            else:
                text = self.missing_reference_text(item, found, quote) if quote or not state else "FM " + status
                if quote and state in ("queued", "refreshing"):
                    text += " • " + state
                fresh = False
            # An accepted hover can display an exact price or a qualified
            # standard reference. Only exact identities participate in watch alerts.
            point = found.get("_pointer")
            reference = item or standard
            if reference and point is not None:
                region = self.reader.game_area if self.reader.auto_active else self.reader.crop or image.rect()
                key = item.game_id if item else f'standard:{standard.game_id}'
                annotations.append({"name": reference.name, "key": key,
                                    "kind": "item", "item_id": item.game_id if item else None,
                                    "content_id":[key,quote.price if quote else None],
                                    "text": text, "color": COLORS["blue" if item and fresh else "muted"],
                                    "x": round((area["x"] + ox) * sx),
                                    "y": max(7, round((area["y"] + oy) * sy) - 40),
                                    "follow_pointer": [geometry.x() + round(point[0] * sx), geometry.y() + round(point[1] * sy)],
                                    "pointer_region": [geometry.x() + round(region.x() * sx), geometry.y() + round(region.y() * sy),
                                                       round(region.width() * sx), round(region.height() * sy)]})
                if self.tooltip_context is not None:
                    # Our own card must not cover the inventory cell or the
                    # native pixels that authorize this reference.
                    slot=self.tooltip_context.slot
                    annotations[-1]['source_bound']=True
                    annotations[-1]['pointer_region']=[geometry.x()+round((slot.x()+ox)*sx),geometry.y()+round((slot.y()+oy)*sy),
                        max(1,round(slot.width()*sx)),max(1,round(slot.height()*sy))]
                    protected=(self.tooltip_context.source,self.tooltip_context.panel,
                               *((self.tooltip_context.comparison,) if self.tooltip_context.comparison is not None else ()))
                    primary=self.tooltip_context.panel
                    annotations[-1]['description_box']=[round((primary.x()+ox)*sx),round((primary.y()+oy)*sy),
                        max(1,round(primary.width()*sx)),max(1,round(primary.height()*sy))]
                    if self.tooltip_context.comparison is not None:
                        comparison=self.tooltip_context.comparison
                        annotations[-1]['comparison_box']=[round((comparison.x()+ox)*sx),round((comparison.y()+oy)*sy),
                            max(1,round(comparison.width()*sx)),max(1,round(comparison.height()*sy))]
                    annotations[-1]['avoid_regions']=[[
                        round((rect.x()+ox)*sx),round((rect.y()+oy)*sy),
                        max(1,round(rect.width()*sx)),max(1,round(rect.height()*sy))]
                        for rect in protected]
                    annotations[-1]['bounds']=[round(region.x()*sx),round(region.y()*sy),
                        round(region.width()*sx),round(region.height()*sy)]
                else:
                    # A single inventory/equipped description has no paired
                    # source context. Its price card must still avoid its
                    # native frame/title while the pointer and popup move;
                    # covering those pixels can invalidate our next reading.
                    proof=getattr(self.reader,'tooltip_title_proof',None)
                    native_panel=QRect(*proof.panel) if proof is not None and proof.panel is not None else None
                    if native_panel is None:
                        retained_panel=getattr(self.tooltip_reference,'panel',None)
                        if retained_panel is not None and still_present(image,retained_panel,self.annotation_exclusions()):
                            # Brief OCR retention verifies this panel separately;
                            # keep its geometry without lending it any new name.
                            native_panel=QRect(retained_panel)
                    protected=native_panel or QRect(*(area[k] for k in ('x','y','width','height')))
                    if native_panel is not None:
                        annotations[-1]['description_box']=[round((native_panel.x()+ox)*sx),round((native_panel.y()+oy)*sy),
                            max(1,round(native_panel.width()*sx)),max(1,round(native_panel.height()*sy))]
                    annotations[-1]['avoid_regions']=[[
                        round((protected.x()+ox)*sx),round((protected.y()+oy)*sy),
                        max(1,round(protected.width()*sx)),max(1,round(protected.height()*sy))]]
                    annotations[-1]['bounds']=[round(region.x()*sx),round(region.y()*sy),
                        round(region.width()*sx),round(region.height()*sy)]
                if found.get('pinned'):
                    annotations[-1].pop('follow_pointer');annotations[-1].pop('pointer_region')
                    annotations[-1]['bounds']=[round(region.x()*sx),round(region.y()*sy),
                                                round(region.width()*sx),round(region.height()*sy)]
        visible_tracking = {'experience': self.exp_overlay, 'meso-gain': self.meso_overlay,
                            PICKUP_KEY: self.pickup_overlay}
        pickup_label = None
        if self.exp_enabled and self.exp_panel.connected and any(visible_tracking.values()) and self.mode == "live" and game_visible and screen_matches and not screen_old:
            area = getattr(self.reader,'tracking_area',None) or (self.reader.game_area if self.reader.auto_active else self.reader.crop)
            if area:
                sx,sy=geometry.width()/image.width(),geometry.height()/image.height()
                bounds=[round(area.x()*sx),round(area.y()*sy),round(area.width()*sx),round(area.height()*sy)]
                guard_name='game_guards' if self.reader.auto_active else 'manual_game_guards'
                guards=[rect for rect,_ in getattr(self.reader,guard_name,[])]
                rows = [row for row in self.exp_panel.overlay_rows(include_pickups=self.pickup_overlay)
                        if visible_tracking[row['key']]]
                tracking = tracking_rows(rows, bounds, guards, scale_x=sx, scale_y=sy)
                pickup_label = next((row for row in tracking if row['key'] == PICKUP_KEY), None)
                annotations = tracking + annotations
        item_id = pickup_label['item_id'] if pickup_label and not pickup_label['pickup_compact'] else None
        icon = self.pickup_artwork.for_item(item_id)
        if pickup_label is not None:
            pickup_label['item_icon'] = icon
        self.watch_encounters.apply(annotations, self.watchlist.ids, page=self.shop_rows.page_revision)
        self.overlay.shop_viewport_epoch = self.shop_browsing.epoch
        self.overlay.shop_viewport_pending = self.shop_browsing.pending
        self.overlay.update(list(geometry.getRect()), annotations, hover_enabled=self.prices_enabled and self.labels_enabled and self.mode == "live" and game_visible and screen_matches and not screen_old)
        if annotations and ready_price and not self.first_price_seen:
            self.first_price_seen = True
            self.settings.setValue("first-price-seen", True)
            self.update_capture_controls()

    def on_overlay_painted(self,report):
        metrics=getattr(self.reader,'metrics',None)
        if metrics is None:return
        painted=report.get('painted_at');sent=report.get('sent_at');captured=report.get('captured_at')
        if type(painted) in (int,float) and type(sent) in (int,float) and 0<=painted-sent<10:
            metrics.record('overlay.send_to_paint',duration_ms=(painted-sent)*1000)
        if type(painted) in (int,float) and type(captured) in (int,float) and captured>0 and 0<=painted-captured<10:
            metrics.record('overlay.capture_to_paint',duration_ms=(painted-captured)*1000)

    def open_source(self, url):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url))

    def open_screenshot(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open a Classic World shop screenshot", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            self.load_screenshot(path)

    def load_screenshot(self, path):
        self.mode = "screenshot"
        self.capture_starting = False
        self.session_available = False
        self.capture_error = ""
        self.rows = []
        self.tooltip_result = None
        self.reader.load_image(path)
        self.render()

    def crop(self):
        if self.reader.image.isNull():
            self.show_status("Share a screen or open a screenshot first")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Crop captured pixels")
        layout = QVBoxLayout(dialog)
        layout.addWidget(label("Drag around the game in this preview. This selects pixels in our app.", wrap=True))
        canvas = CropCanvas(self.reader.image)
        layout.addWidget(canvas)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Reset)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        def reset():
            self.rows = []
            self.tooltip_result = None
            self.reader.set_crop(None)
            dialog.reject()
            self.render()
        buttons.button(QDialogButtonBox.StandardButton.Reset).clicked.connect(reset)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.rows = []
            self.tooltip_result = None
            self.reader.set_crop(canvas.selection())
            self.render()

    def about(self):
        QMessageBox.information(self, APP_NAME, "Reads OS-shared pixels and draws this independent window.\n\nNo game hooks, memory, files, messages, input or packet access. Screenshots remain local.\n\nOCR: Minerva (MIT), pinned at 7e1aa7d. OCR model: ocrs, CC BY-SA 4.0. Catalog: OSMS Data Explorer. Prices: MesoWatch Classic World. Equipment uses the unscrolled reference.\n\nLupin checks MesoWatch at launch and every 30 minutes. Refresh market requests an earlier check. History and Top Movers use a shared daily archive. Search and overlays read the saved prices. Deal colors require enough recent sales.\n\nThe weekly usage count sends the week and a rotating random code after a live read of Classic World. Turn it off under Settings → General → Privacy.")

    def closeEvent(self, event):
        if self.closing:
            event.accept()
            return
        if self.updates.installation_pending and not QApplication.instance().isSavingSession():
            event.ignore()
            self.confirm_update_quit()
            return
        self.closing = True
        if self.update_quit_prompt is not None:
            self.update_quit_prompt.reject()
        window_size.save(self, self.settings)
        self.timer.stop()
        self.weekly_usage.close()
        self.updates.close()
        self.pickup_artwork.for_item(None)
        self.exp_panel.close_session()
        self.hotkeys.close()
        self.exp_hotkeys.close()
        self.reader.close(keep_stream=self.keep_capture)
        self.top_movers.close()
        self.service.close()
        self.thumbnails.close()
        self.settings_dialog.workbook.job.close()
        self.reference.close();self.database_panel.close()
        self.overlay.close()
        if hasattr(self, "tray"):
            self.tray.close()
        event.accept()
        self.closed.emit()
