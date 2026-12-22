"""Presentation for automatic EXP watching; no sampling or accounting lives here."""
from PySide6.QtCore import QSize,QTimer,Qt
from PySide6.QtGui import QIcon,QImage
from pathlib import Path
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QDialogButtonBox,QFrame,QGridLayout,QHBoxLayout,
    QHeaderView,QLabel,QLineEdit,QPushButton,QTableWidget,QTableWidgetItem,QVBoxLayout,QWidget,QSizePolicy)
from .domain import clipped_name
from .motion import MotionLabel,RollingLabel,fade_away,reveal
from .reference_widgets import thumbnail
from .thumbnails import ItemImage, ThumbnailReveals, placeholder_icon, source_url


TRACKING_HEADING_HEIGHT = 20
TRACKING_VALUE_HEIGHT = 32
TRACKING_COLUMNS = (0, 2, 4)


def label(value="",name="",parent=None):
    widget=MotionLabel(value,parent)
    widget.setWordWrap(True);widget.setObjectName(name)
    return widget


def number(value="",name=""):
    widget=RollingLabel(value);widget.setObjectName(name);return widget


class LatestPickup(QWidget):
    ICON_SIZE = 24
    IMAGE_SCOPE = 'training-item-card'

    def __init__(self, media, parent=None):
        super().__init__(parent)
        self.setObjectName('latestPickup')
        self.media = media
        self.identity = None
        self.url = ''
        self.observed_url = ''

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.content = QWidget(self)
        self.content.setObjectName('pickupReceipt')
        row = QHBoxLayout(self.content)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.icon = ItemImage(size=self.ICON_SIZE,framed=False)
        row.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignVCenter)
        self.name = QLabel('—')
        self.name.setObjectName('pickupName')
        self.name.setTextFormat(Qt.TextFormat.PlainText)
        self.name.setWordWrap(True)
        self.name.setFixedHeight(TRACKING_VALUE_HEIGHT)
        self.name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        row.addWidget(self.name, 1)
        self.quantity = number('', 'pickupQuantity')
        self.quantity.setFixedWidth(62)
        self.quantity.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.quantity.setAccessibleName('Latest pickup quantity')
        row.addWidget(self.quantity)
        layout.addWidget(self.content)
        if media is not None:
            media.ready.connect(self.image_ready)

    def present(self, receipt, item):
        identity = receipt.identity if receipt is not None else None
        name = item.name if item is not None else receipt.name if receipt is not None else '—'
        changed = identity != self.identity
        if changed:
            fade_away(self.content)
        self.identity = identity
        if self.name.text() != name:
            self.name.setText(name)
            self.name.setToolTip(name if receipt is not None else '')
        if changed:
            self.quantity.setProperty('suppressMotion', True)
        self.quantity.setText(f'×{receipt.quantity:,}' if receipt is not None else '')
        url = source_url(item.game_id) if item is not None else ''
        if self.url != url:
            self.url = url
            self.update_icon(self.isVisible())
        if changed:
            self.quantity.setProperty('suppressMotion', False)
            reveal(self.content)

    def update_icon(self, visible, *, animate=False):
        if self.media is None:
            return
        url = self.url if visible else ''
        if url != self.observed_url:
            self.observed_url = url
            self.media.observe((url,) if url else (), owner=self.IMAGE_SCOPE)
        image = self.media.image(url, scoped=True) if url else QImage()
        self.icon.set_image(image, animate=animate)

    def image_ready(self, url):
        if url == self.observed_url and self.isVisible():
            self.update_icon(True, animate=True)

    def showEvent(self, event):
        super().showEvent(event)
        self.update_icon(True)

    def hideEvent(self, event):
        self.update_icon(False)
        super().hideEvent(event)


class PickupDetails(QDialog):
    def __init__(self, parent, images, catalog_item, *, image_scope):
        super().__init__(parent)
        self.images = images
        self.catalog_item = catalog_item
        self.image_scope = image_scope
        self.image_urls = ()
        self.image_arrivals = set()
        self.image_timer = QTimer(self)
        self.image_timer.setSingleShot(True)
        self.image_timer.timeout.connect(self.refresh_images)
        self.setWindowTitle('Items picked up')
        self.resize(455, 330)
        layout = QVBoxLayout(self)
        self.caption = label('', 'expMuted')
        layout.addWidget(self.caption)
        self.table = QTableWidget(0, 3, self)
        self.table.setHorizontalHeaderLabels(['Item', 'Type', 'Quantity'])
        self.table.horizontalHeaderItem(0).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setIconSize(QSize(22, 22))
        self.artwork = ThumbnailReveals(self.table)
        self.table.verticalHeader().hide()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in (1, 2):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        layout.addWidget(close)
        self.rows = ()
        if self.images is not None:
            self.images.ready.connect(self.image_ready)
            scrollbar = self.table.verticalScrollBar()
            scrollbar.valueChanged.connect(self.schedule_images)
            scrollbar.rangeChanged.connect(self.schedule_images)

    def present(self, items, quantity):
        rows = tuple(sorted(items, key=lambda item: (item.name.casefold(), item.category)))
        missing = (quantity or 0) - sum(item.quantity for item in rows)
        summary = ('Waiting for pickup log' if quantity is None else
                   'No item pickups seen' if quantity == 0 else f'{quantity:,} picked up')
        if missing > 0:
            summary += f' · {missing:,} beyond the list limit'
        self.caption.setText(summary)
        if rows == self.rows:
            return
        previous = self.rows
        self.rows = rows
        self.table.setRowCount(len(rows))
        for row, item in enumerate(rows):
            for column, value in enumerate((item.name, item.category.title(), f'{item.quantity:,}')):
                cell = self.table.item(row, column)
                if cell is None:
                    cell = QTableWidgetItem()
                    self.table.setItem(row, column, cell)
                if column == 0 and (row >= len(previous) or item.identity != previous[row].identity):
                    self.clear_icon(cell)
                if cell.text() != value:
                    cell.setText(value)
                    if column == 0:
                        cell.setToolTip('Name shortened in the game log' if clipped_name(value) else value)
                    if column == 2:
                        cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.schedule_images()

    def clear_icon(self, cell):
        cell.setData(Qt.ItemDataRole.UserRole, None)
        cell.setIcon(placeholder_icon(22,self.table.devicePixelRatioF()))

    def catalog_changed(self):
        for row in range(len(self.rows)):
            self.clear_icon(self.table.item(row, 0))
        self.schedule_images()

    def schedule_images(self, *_):
        if self.images is not None and self.isVisible():
            self.image_timer.start(0)

    def refresh_images(self):
        if not self.isVisible():
            return
        arrivals = self.image_arrivals
        self.image_arrivals = set()
        viewport = self.table.viewport()
        first = self.table.rowAt(0)
        last = self.table.rowAt(viewport.height() - 1)
        if last < 0:
            last = len(self.rows) - 1
        visible = []
        if first >= 0:
            for row in range(first, min(last + 1, first + 16)):
                item = self.catalog_item(self.rows[row])
                visible.append((self.table.item(row, 0), source_url(item.game_id) if item else ''))
        urls = tuple(dict.fromkeys(url for _, url in visible if url))
        if urls != self.image_urls:
            self.image_urls = urls
            self.images.observe(urls, owner=self.image_scope)
        for cell, url in visible:
            image = self.images.image(url, scoped=True) if url else None
            key = (url, image.cacheKey(), self.devicePixelRatioF()) if image is not None and not image.isNull() else None
            if key != cell.data(Qt.ItemDataRole.UserRole):
                if key is None:
                    self.clear_icon(cell)
                else:
                    cell.setData(Qt.ItemDataRole.UserRole, key)
                    art = thumbnail(self.images, url, self.table.iconSize().width(), key[2], image=image)
                    index = self.table.indexFromItem(cell)
                    if url in arrivals:
                        art = self.artwork.icon(index, art, placeholder_icon(22, key[2]))
                    cell.setIcon(art)
                    self.artwork.changed(index)

    def image_ready(self, url):
        if url in self.image_urls:
            self.image_arrivals.add(url)
            self.schedule_images()

    def showEvent(self, event):
        super().showEvent(event)
        self.schedule_images()

    def hideEvent(self, event):
        self.image_timer.stop()
        self.image_arrivals.clear()
        if self.image_urls:
            self.image_urls = ()
            self.images.observe((), owner=self.image_scope)
        super().hideEvent(event)


def training_card(layout):
    card = QFrame()
    card.setObjectName('trainingCard')
    body = QVBoxLayout(card)
    body.setContentsMargins(16, 9, 16, 10)
    body.setSpacing(4)
    layout.addWidget(card)
    return body


def metric_heading(title):
    row = QHBoxLayout()
    row.setSpacing(6)
    heading = label(title, 'trackingHeading')
    heading.setWordWrap(False)
    heading.setFixedHeight(TRACKING_HEADING_HEIGHT)
    row.addWidget(heading)
    row.addStretch()
    return row, heading


def metric_grid(figures, *, latest=None):
    grid = QGridLayout()
    grid.setHorizontalSpacing(0)
    grid.setVerticalSpacing(2)
    for column in TRACKING_COLUMNS:
        grid.setColumnStretch(column, 1)
    # Keep both gutters even when the receipt spans the rate columns.
    for gutter in (1, 3):
        grid.setColumnMinimumWidth(gutter, 14)
    captions = []
    titles = ('Session gain', 'Per minute', 'Per hour') if latest is None else ('Session total',)
    for column, title, figure in zip(TRACKING_COLUMNS, titles, figures):
        caption = label(title, 'expEyebrow')
        caption.setWordWrap(False)
        figure.setMinimumWidth(0)
        figure.setFixedHeight(TRACKING_VALUE_HEIGHT)
        figure.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        figure.setProperty('trainingTotal', column == 0)
        grid.addWidget(caption, 0, column)
        grid.addWidget(figure, 1, column)
        captions.append(caption)
    if latest is not None:
        grid.addWidget(label('Latest pickup', 'expEyebrow'), 0, 2, 1, 3)
        grid.addWidget(latest, 1, 2, 1, 3)
    return grid, captions


def build(panel, layout):
    panel.setObjectName("experiencePage")
    panel.setStyleSheet("""
        QWidget#experiencePage { background: transparent; }
        QFrame#trainingCard { background: #222b39; border: none; border-radius: 10px; }
        QWidget#latestPickup, QWidget#pickupReceipt { background: transparent; border: none; }
        QFrame#trainingCard QLabel { border: none; background: transparent; }
        QLabel#expEyebrow { color: #afbbcb; font-size: 11px; }
        QLabel#trackingHeading { color: #edf1f7; font-size: 13px; font-weight: 650; }
        QLabel#expIdentity { font-size: 13px; font-weight: 600; color: #edf1f7; }
        QLabel#expLevel { font-size:11px; color:#c5cfdd; background:#283344; border-radius:5px; padding:3px 7px; }
        QLabel#expMap, QLabel#expMuted { color: #adbacb; font-size: 11px; }
        QLabel#trackingNotice { color: #e6cd9e; font-size: 12px; }
        QLabel#trainingExpValue { color: #f1c989; font-size: 17px; font-weight: 500; }
        QLabel#trainingMesoValue { color: #bcdbaf; font-size: 17px; font-weight: 500; }
        QLabel#trainingExpValue[trainingTotal="true"], QLabel#trainingMesoValue[trainingTotal="true"] { font-size: 25px; font-weight: 650; }
        QLabel#pickupFigure { color: #edf1f7; font-size: 25px; font-weight: 650; }
        QLabel#pickupName, QLabel#pickupQuantity { color: #dde5ef; font-size: 12px; }
        QPushButton[trainingSessionControl="true"] { padding: 6px 9px; }
        QPushButton#trainingAction { background:#2d394a; color:#e0e7f0; border:1px solid transparent; border-radius:6px; padding:3px 9px; font-size:11px; }
        QPushButton#trainingAction[cardAction="true"] { min-height: 0; padding: 2px 9px; }
        QPushButton#trainingAction:hover { background:#38465a; border-color:#65778f; }
        QPushButton#trainingAction:disabled { color:#8591a1; background:#282f3b; }
        QLabel#trackingClock { font-size: 32px; font-weight: 600; color: #f1f4f9; }
        QLabel#expPosition { font-size: 13px; font-weight: 600; color: #e2e9f2; }
        QComboBox, QLineEdit { background: #1b2330; color: #e4eaf3; border: 1px solid #3b485c; border-radius: 6px; padding: 7px 9px; }
        QDialog { background: #171e29; }
        QTableWidget { color: #dce4ef; background: #1c2532; alternate-background-color: #202b3a; border: 1px solid #354255; border-radius: 7px; selection-background-color: #39475c; }
        QHeaderView::section { background: #273344; color: #aebbd0; border: none; padding: 8px 6px; font-size: 10px; }
        QTableWidget::item { padding: 6px; border-bottom: 1px solid #2d394b; }
    """)
    layout.setContentsMargins(0, 5, 0, 0)
    layout.setSpacing(6)
    clock = QHBoxLayout()
    clock.setContentsMargins(16, 0, 16, 0)
    clock.setSpacing(10)
    panel.elapsed = number('—', 'trackingClock')
    panel.elapsed.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    panel.elapsed.setProperty('reserveText', '99:59:59')
    panel.elapsed.setAccessibleName('Tracking duration')
    panel.elapsed.setFixedWidth(152)
    clock.addWidget(panel.elapsed)
    controls = QHBoxLayout()
    panel.start_button = QPushButton('Start tracking')
    panel.start_button.setObjectName('primary')
    panel.start_button.clicked.connect(panel.start)
    panel.pause_button = QPushButton('Pause tracking')
    panel.pause_button.setObjectName('primary')
    panel.pause_button.clicked.connect(panel.toggle_pause)
    panel.stop_button = QPushButton('Stop and save')
    panel.stop_button.clicked.connect(panel.stop)
    panel.save_button = panel.stop_button
    for button in (panel.start_button, panel.pause_button, panel.stop_button):
        button.setProperty('trainingSessionControl', True)
        button.setMinimumHeight(34)
        controls.addWidget(button, 1)
    clock.addLayout(controls, 1)
    layout.addLayout(clock)

    identity = QHBoxLayout()
    identity.setContentsMargins(16, 0, 16, 0)
    identity.setSpacing(7)
    panel.character = label('', 'expIdentity')
    panel.character.setWordWrap(False)
    panel.character.setProperty('elideRight', True)
    panel.character.setMinimumWidth(0)
    panel.character.setMaximumWidth(132)
    panel.level_label = label('', 'expLevel')
    panel.level_label.setWordWrap(False)
    panel.level_label.setIndent(0)
    panel.level_label.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    panel.level_label.setProperty('currencyIcon', False)
    panel.map_label = label('', 'expMap')
    panel.map_label.setWordWrap(False)
    panel.map_label.setProperty('elideRight', True)
    panel.map_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    panel.map_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    panel.history_button = QPushButton('History')
    panel.history_button.setObjectName('trainingAction')
    identity.addWidget(panel.character)
    identity.addWidget(panel.level_label)
    identity.addWidget(panel.map_label, 1)
    identity.addWidget(panel.history_button)
    layout.addLayout(identity)

    panel.rates_note = label('Rates based on the last 5 minutes', 'expMuted')
    panel.rates_note.setContentsMargins(16, 0, 16, 0)
    panel.rates_note.setToolTip('Rates use up to five minutes of tracked time. Pauses and unreadable EXP intervals are excluded.')
    layout.addWidget(panel.rates_note)

    exp_body = training_card(layout)
    exp_header, panel.exp_heading = metric_heading('EXP')
    panel.eta_caption = label('Level — · ETA', 'expMuted')
    panel.eta_caption.setWordWrap(False)
    exp_header.addWidget(panel.eta_caption)
    panel.eta = number('—', 'expPosition')
    panel.eta.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    panel.eta.setFixedWidth(68)
    exp_header.addWidget(panel.eta)
    exp_body.addLayout(exp_header)
    exp_values = [number('—', 'trainingExpValue') for _ in range(3)]
    panel.gain, panel.rate, panel.hour_rate = exp_values
    grid, (_, panel.minute_caption, panel.hour_caption) = metric_grid(exp_values)
    panel.raw_figures = tuple(number('—', 'expMuted') for _ in range(3))
    for column, raw in zip(TRACKING_COLUMNS, panel.raw_figures):
        raw.setMinimumWidth(0)
        raw.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        raw.hide()
        grid.addWidget(raw, 2, column)
    exp_body.addLayout(grid)

    meso_body = training_card(layout)
    meso_header, panel.meso_heading = metric_heading('MESO')
    panel.meso_heading.setProperty('currencyIcon', False)
    meso_body.addLayout(meso_header)
    meso_values = [number('—', 'trainingMesoValue') for _ in range(3)]
    panel.meso_gain, panel.meso_rate, panel.meso_hour = meso_values
    grid, panel.meso_captions = metric_grid(meso_values)
    for caption in panel.meso_captions[1:]:
        caption.setToolTip('Meso pace uses up to five active minutes of confirmed pickups, with a ten-second minimum.')
    meso_body.addLayout(grid)

    items_body = training_card(layout)
    items_header, _ = metric_heading('ITEMS')
    panel.items_count = number('—', 'pickupFigure')
    panel.items_count.setAccessibleName('Confirmed items picked up')
    panel.items_button = QPushButton('View pickups')
    panel.items_button.setObjectName('trainingAction')
    panel.items_button.setProperty('cardAction', True)
    panel.items_button.setFixedHeight(TRACKING_HEADING_HEIGHT)
    panel.items_button.clicked.connect(panel.open_item_pickups)
    items_header.addWidget(panel.items_button)
    items_body.addLayout(items_header)
    panel.latest_pickup = LatestPickup(panel.pickup_media)
    grid, _ = metric_grid((panel.items_count,), latest=panel.latest_pickup)
    items_body.addLayout(grid)

    panel.state = label('', 'trackingNotice')
    panel.state.setWordWrap(False)
    panel.state.setProperty('elideRight', True)
    panel.state.setContentsMargins(16, 0, 16, 0)
    panel.state.setMinimumHeight(17)
    status_policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    status_policy.setRetainSizeWhenHidden(True)
    panel.state.setSizePolicy(status_policy)
    layout.addWidget(panel.state)

    options_row = QHBoxLayout()
    options_row.setContentsMargins(16, 0, 16, 0)
    options_row.setSpacing(16)
    options_row.addWidget(label('Show in game', 'expMuted'))
    panel.overlay_check = QCheckBox('EXP')
    panel.overlay_check.setAccessibleName('Show EXP overlay')
    panel.overlay_check.setToolTip('Show EXP gain, pace and level-up ETA at the bottom left of the game.')
    panel.overlay_check.setChecked(True)
    panel.overlay_check.toggled.connect(panel.overlay_changed.emit)
    panel.meso_overlay_check = QCheckBox('Meso')
    panel.meso_overlay_check.setAccessibleName('Show meso overlay')
    panel.meso_overlay_check.setToolTip('Show meso pickups and rates at the bottom left of the game.')
    panel.meso_overlay_check.setChecked(True)
    panel.meso_overlay_check.toggled.connect(panel.meso_overlay_changed.emit)
    panel.pickup_overlay_check = QCheckBox('Items')
    panel.pickup_overlay_check.setAccessibleName('Show item overlay')
    panel.pickup_overlay_check.setToolTip('Show the pickup total and latest item above the training overlays.')
    panel.pickup_overlay_check.toggled.connect(panel.pickup_overlay_changed.emit)
    for checkbox in (panel.overlay_check, panel.meso_overlay_check, panel.pickup_overlay_check):
        options_row.addWidget(checkbox)
    options_row.addStretch()
    layout.addLayout(options_row)
    context = QHBoxLayout()
    context.setContentsMargins(16, 0, 16, 0)
    context.setSpacing(10)
    panel.map_input = QLineEdit()
    panel.map_input.setMaxLength(160)
    panel.map_input.setPlaceholderText("Use the detected map")
    panel.map_input.setAccessibleName("Training map or session label")
    panel.notes = QLineEdit()
    panel.notes.setMaxLength(240)
    panel.notes.setPlaceholderText('Weapon, party, buffs…')
    for caption, field in (('Map label', panel.map_input), ('Notes', panel.notes)):
        column = QVBoxLayout()
        column.setSpacing(3)
        column.addWidget(label(caption, 'expMuted'))
        column.addWidget(field)
        context.addLayout(column, 1)
    layout.addLayout(context)
    panel.map_input.textEdited.connect(panel.edit_context)
    panel.notes.textEdited.connect(panel.edit_context)
    panel.best = label('', 'expMuted')
    panel.best.setWordWrap(False)
    panel.best.setProperty('elideRight', True)
    panel.best.setContentsMargins(16, 0, 16, 0)
    panel.best.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    layout.addWidget(panel.best)
    layout.addStretch()

    panel.history_dialog = QDialog(panel)
    panel.history_dialog.setWindowTitle("Training history")
    panel.history_dialog.resize(720,460)
    history = QVBoxLayout(panel.history_dialog)
    history.setContentsMargins(20,20,20,20)
    history.setSpacing(12)
    history.addWidget(label("Training history", "expIdentity"))
    panel.history_hint = label('', 'expMuted')
    panel.history_hint.setWordWrap(True)
    history.addWidget(panel.history_hint)
    filters = QHBoxLayout()
    panel.filter = QComboBox()
    panel.filter.currentIndexChanged.connect(panel.refresh_history)
    filters.addWidget(panel.filter,1)
    panel.compare_button = QPushButton('Compare maps')
    panel.compare_button.setCheckable(True)
    panel.compare_button.toggled.connect(panel.refresh_history)
    filters.addWidget(panel.compare_button)
    panel.history_items_button = QPushButton('Items picked up')
    panel.history_items_button.setEnabled(False)
    panel.history_items_button.clicked.connect(panel.open_saved_pickups)
    filters.addWidget(panel.history_items_button)
    panel.journal_button=QPushButton('Drop journal')
    panel.journal_button.setEnabled(panel.history is not None)
    panel.journal_button.clicked.connect(panel.open_journal)
    filters.addWidget(panel.journal_button)
    panel.export_button = QPushButton("Export CSV…")
    panel.export_button.clicked.connect(panel.export)
    filters.addWidget(panel.export_button)
    history.addLayout(filters)
    panel.table = QTableWidget(0,6)
    history_headers(panel)
    panel.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    panel.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    panel.table.itemSelectionChanged.connect(panel.update_history_item_button)
    panel.table.setShowGrid(False)
    panel.table.setAlternatingRowColors(True)
    panel.table.verticalHeader().hide()
    panel.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
    for column in range(1,6):panel.table.horizontalHeader().setSectionResizeMode(column,QHeaderView.ResizeMode.ResizeToContents)
    history.addWidget(panel.table,1)
    close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    close.rejected.connect(panel.history_dialog.reject)
    history.addWidget(close)
    panel.history_button.clicked.connect(panel.history_dialog.open)


def history_headers(panel):
    panel.table.setHorizontalHeaderLabels(['Map / date','Level','Time',
        'EXP gain' if panel.display_mode=='raw' else 'Progress gain','Per minute','Picked up'])
    header=panel.table.horizontalHeaderItem(5)
    header.setIcon(QIcon(str(Path(__file__).parent/'resources/meso.svg')))
    header.setToolTip('Meso pickups; older runs used wallet changes')
