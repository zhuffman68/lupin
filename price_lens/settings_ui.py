"""Compact, immediately applied preferences using Lupin's normal page controls."""
import shutil
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout,
    QLabel, QPushButton, QVBoxLayout, QWidget,
)

from . import __version__, window_size
from .motion import AnimatedTabs, StableScrollArea
from .shortcut_defaults import label as shortcut_label
from .update_ui import UpdatePanel
from .refresh_ui import RefreshButton


MUTED = 'color:#a6b1bf;font-size:11px;'


def text(value, style='', *, wrap=False):
    widget = QLabel(value)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(wrap)
    if style:
        widget.setStyleSheet(style)
    return widget


def button(title, callback, *, quiet=False):
    widget = QPushButton(title)
    widget.setAutoDefault(False)
    if quiet:
        widget.setObjectName('ghost')
    widget.clicked.connect(callback)
    return widget


def check(title, value, callback, parent):
    widget = QCheckBox(title, parent)
    widget.setChecked(value)
    widget.toggled.connect(callback)
    return widget


def field(layout, title, control):
    row = QHBoxLayout()
    row.setSpacing(12)
    row.addWidget(text(title), 1)
    row.addWidget(control)
    layout.addLayout(row)


class SettingsDialog(QDialog):
    """One reusable, modeless dialog. Opening it never starts a reader or job."""

    def __init__(self, window):
        super().__init__(window)
        self.host = window
        self.setWindowTitle('Lupin settings')
        self.setObjectName('settingsDialog')
        self.setMinimumSize(460, 430)
        available = window.screen().availableGeometry()
        self.resize(min(520, available.width()-32), min(660, available.height()-64))
        self.setStyleSheet('''
            QTabWidget::pane { border:0; padding-top:0; }
            QTabWidget::tab-bar { alignment:center; }
            QTabBar::tab { padding:8px 9px; margin-right:2px; }
            QCheckBox { background:transparent; }
            QSpinBox {
                background:#252d3b;color:#e7edf5;border:1px solid #45536a;
                border-radius:6px;padding:5px 7px;
            }
            QSpinBox:focus, QComboBox:focus { border-color:#d9ad66; }
            QSpinBox:disabled { color:#68788e;border-color:#354052; }
            QSpinBox::up-button {
                subcontrol-origin:border;subcontrol-position:top right;
                width:18px;height:15px;border:0;border-top-right-radius:6px;background:#303d51;
            }
            QSpinBox::down-button {
                subcontrol-origin:border;subcontrol-position:bottom right;
                width:18px;height:15px;border:0;border-bottom-right-radius:6px;background:#303d51;
            }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover { background:#45536a; }
            QSpinBox::up-arrow { image:url("ARROW_UP");width:8px;height:5px; }
            QSpinBox::down-arrow { image:url("ARROW_DOWN");width:8px;height:5px; }
            QComboBox::drop-down { border:0;width:25px; }
            QComboBox::down-arrow { image:url("ARROW_DOWN");width:10px;height:6px; }
        '''.replace('ARROW_UP', (Path(__file__).parent/'resources/chevron-up.svg').as_posix())
           .replace('ARROW_DOWN', (Path(__file__).parent/'resources/chevron-down.svg').as_posix()))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 14)
        outer.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(text('Settings', 'font-size:23px;font-weight:700;'))
        header.addStretch()
        target = getattr(getattr(window, 'updates', None), 'target', None)
        preview = target is not None and not target.installable
        header.addWidget(text('Lupin '+__version__+(' · Source preview' if preview else ''), MUTED))
        outer.addLayout(header)
        self.tabs = AnimatedTabs(self)
        outer.addWidget(self.tabs, 1)
        self.pages = {}
        for name in ('General', 'Prices', 'Tracking', 'Updates'):
            scroll = StableScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            contents = QWidget()
            layout = QVBoxLayout(contents)
            layout.setContentsMargins(0, 10, 0, 0)
            layout.setSpacing(12)
            scroll.setWidget(contents)
            self.tabs.addTab(scroll, name)
            self.pages[name] = (scroll, layout)
        self.general()
        self.prices()
        self.tracking()
        self.updates()
        for _, layout in self.pages.values():
            layout.addStretch()
        footer = QHBoxLayout()
        footer.addWidget(button('About Lupin', lambda:self.open_tool(window.about), quiet=True))
        footer.addStretch()
        footer.addWidget(text('Changes apply immediately', MUTED))
        self.done_button = button('Done', self.accept)
        self.done_button.setObjectName('primary')
        footer.addWidget(self.done_button)
        outer.addLayout(footer)
        for manager in (window.hotkeys, window.exp_hotkeys):
            manager.changed.connect(self.sync_shortcuts)

    def card(self, page, title, help_text=''):
        frame = QFrame()
        frame.setObjectName('card')
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(text(title, 'font-size:14px;font-weight:650;color:#e8dfcf;'))
        if help_text:
            layout.addWidget(text(help_text, MUTED, wrap=True))
        self.pages[page][1].addWidget(frame)
        return layout

    def general(self):
        w = self.host
        layout = self.card('General', 'Appearance')
        w.motion_check = check('Reduce motion', w.reduce_motion, w.set_reduce_motion, self)
        w.tray_check = check('Minimize to the system tray', w.minimize_to_tray, w.set_minimize_to_tray, self)
        row = QHBoxLayout()
        row.addWidget(w.motion_check)
        row.addWidget(w.tray_check)
        row.addStretch()
        layout.addLayout(row)

        layout.addWidget(button('Reset window size', lambda:window_size.reset(w), quiet=True),
                         0, Qt.AlignmentFlag.AlignLeft)
        layout = self.card('General', 'Privacy')
        usage = check('Share weekly usage count', w.weekly_usage.enabled, w.weekly_usage.set_enabled, self)
        usage_detail = 'Sends only the week and a code that changes each week, so each copy of Lupin counts once.'
        usage.setAccessibleDescription(usage_detail)
        usage.setToolTip(usage_detail)
        layout.addWidget(usage)
        layout.addWidget(text('Only shares that Lupin was used this week.', MUTED, wrap=True))

        layout = self.card('General', 'Shortcuts')
        row = QHBoxLayout()
        self.shortcut_summary = text('', MUTED, wrap=True)
        row.addWidget(self.shortcut_summary, 1)
        w.hotkey_button = button('Edit shortcuts…', self.edit_shortcuts)
        row.addWidget(w.hotkey_button)
        layout.addLayout(row)
        self.sync_shortcuts()

        layout = self.card('General', 'Screen reading')
        w.auto_area_check = check('Find the Classic World area automatically', w.auto_game_area, w.set_auto_area, self)
        w.auto_area_check.setToolTip('A manually selected reading area takes priority until reset.')
        layout.addWidget(w.auto_area_check)
        row = QHBoxLayout()
        w.crop_button = button('Limit reading area…', lambda:self.open_tool(w.crop))
        w.diagnostics_button = button('Connection details…', lambda:self.open_tool(w.troubleshoot))
        row.addWidget(w.crop_button)
        row.addWidget(w.diagnostics_button)
        layout.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(button('Open screenshot…', lambda:self.open_tool(w.open_screenshot), quiet=True))
        if shutil.which('spectacle'):
            w.kde_button = button('Use KDE capture', lambda:self.open_tool(w.start_kde), quiet=True)
            row.addWidget(w.kde_button)
        row.addStretch()
        layout.addLayout(row)

    def prices(self):
        w = self.host
        layout = self.card('Prices', 'Price overlays')
        w.labels_check = check('Show market prices beside items', w.labels_enabled, w.set_labels, self)
        layout.addWidget(w.labels_check)
        w.hover_check = check('Show inventory and equipment prices', w.hover_enabled, w.set_hover, self)
        w.hover_check.setEnabled(w.labels_enabled)
        layout.addWidget(w.hover_check)
        layout.addWidget(text('Hover cards work outside a shop’s item list, including while a shop is open. Shop items keep their listing labels.', MUTED, wrap=True))

        self.card('Prices', 'Market prices', 'Lupin checks MesoWatch at launch and every 30 minutes. Use Refresh market in Prices to check sooner.')

    def tracking(self):
        w = self.host
        layout = self.card('Tracking', 'Game overlays', 'Separate cards sit at the bottom left of Classic World. They appear only while tracking is running or paused.')
        w.exp_overlay_check = check('Show EXP overlay', w.exp_overlay, w.set_exp_overlay, self)
        w.meso_overlay_check = check('Show meso overlay', w.meso_overlay, w.set_meso_overlay, self)
        w.pickup_overlay_check = check('Show item overlay', w.pickup_overlay, w.set_pickup_overlay, self)
        layout.addWidget(w.exp_overlay_check)
        layout.addWidget(w.meso_overlay_check)
        layout.addWidget(w.pickup_overlay_check)
        w.overlay_pace_combo=QComboBox()
        for title,mode in (('Last 5 minutes','recent'),('Session average','session'),('Both hourly rates','both')):
            w.overlay_pace_combo.addItem(title,mode)
        w.overlay_pace_combo.setCurrentIndex(max(0,w.overlay_pace_combo.findData(w.exp_panel.overlay_pace)))
        w.overlay_pace_combo.currentIndexChanged.connect(lambda *_:w.set_overlay_pace(w.overlay_pace_combo.currentData()))
        field(layout,'Overlay rates',w.overlay_pace_combo)
        layout = self.card('Tracking', 'EXP figures')
        w.exp_display_combo = QComboBox()
        for value, title in (('percent', 'Percentage'), ('raw', 'Raw EXP'), ('both', 'Percentage + raw EXP')):
            w.exp_display_combo.addItem(title, value)
        w.exp_display_combo.setCurrentIndex(w.exp_display_combo.findData(w.exp_display))
        w.exp_display_combo.currentIndexChanged.connect(lambda *_:w.set_exp_display(w.exp_display_combo.currentData()))
        field(layout, 'Display as', w.exp_display_combo)
        layout.addWidget(text('Start or pause a session on the Training tab.', MUTED, wrap=True))

    def updates(self):
        w = self.host
        layout = self.card('Updates', 'Application')
        w.update_panel = UpdatePanel(w.updates, self, settings=True)
        w.update_panel.title.hide()
        layout.addWidget(w.update_panel)
        layout = self.card('Updates', 'Local database', 'Checks at launch and every six hours. Only changed files download. Saved entries work offline.')
        summary = QHBoxLayout()
        w.database_update_heading = text('', 'font-size:13px;font-weight:650;color:#efcf92', wrap=True)
        summary.addWidget(w.database_update_heading,1)
        report=button('View report ↗',lambda:w.open_source('https://github.com/zhuffman68/lupin/blob/database-data/REVIEW.md'),quiet=True)
        report.setToolTip('Open the latest public source checks and records needing review on GitHub')
        summary.addWidget(report)
        layout.addLayout(summary)
        w.database_update_status = text('', 'font-size:12px;color:#cad4e4', wrap=True)
        layout.addWidget(w.database_update_status)
        w.database_update_button = RefreshButton('Check for database updates')
        w.database_update_button.clicked.connect(w.reference.check_now)
        from .workbook_ui import WorkbookImport
        reports=QPushButton('Drop reports…')
        self.workbook=WorkbookImport(self,w.reference,w.open_source,w.settings,reports)
        reports.clicked.connect(self.workbook.open)
        controls=QHBoxLayout()
        controls.addWidget(w.database_update_button,1)
        controls.addWidget(reports)
        layout.addLayout(controls)

    def sync_shortcuts(self):
        w = self.host
        values = (('Prices', w.hotkey_description or w.hotkey_sequence),
                  ('Tracking', w.exp_hotkey_description or w.exp_sequence))
        value = '\n'.join(f'{title}  {shortcut_label(chord)}' for title, chord in values)
        if not w.hotkey_enabled:
            value = 'Global shortcuts are off\n'+value
        if value != self.shortcut_summary.text():
            self.shortcut_summary.setText(value)

    def edit_shortcuts(self):
        self.host.configure_shortcuts()
        self.sync_shortcuts()

    def open_tool(self, callback):
        self.hide()
        callback()

    def showEvent(self, event):
        self.sync_shortcuts()
        super().showEvent(event)
