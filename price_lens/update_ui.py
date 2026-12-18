"""Update settings and a compact install sheet; no changes to the main layout."""
from datetime import datetime
import re
from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QCheckBox,QDialog,QHBoxLayout,QLabel,QProgressBar,QPushButton,QSpinBox,QVBoxLayout,QWidget
from . import __version__
from .motion import MotionLabel
from .refresh_ui import RefreshButton
from .updates import RELEASES


def release_summary(offer):
    text=(offer or {}).get('release',{}).get('body','')
    if not isinstance(text,str):return ''
    # The full release page carries the README donation artwork.  Keep that
    # footer out of the compact, plain-text review, including short releases
    # whose four-line allowance would otherwise reach the HTML/image blocks.
    footer=re.search(r'^\s*(?:<h[1-6]\b[^>]*>\s*|#{1,6}\s*)?Buy monkey a beer\b',text,re.I|re.M)
    if footer:text=text[:footer.start()]
    text=re.sub(r'<!--.*?(?:-->|$)','',text,flags=re.S)
    text=re.sub(r'</?[a-z][^>]*>','',text,flags=re.I)
    lines=[]
    for line in text.splitlines():
        line=re.sub(r'!\[[^\]]*\]\([^)]+\)','',line)
        if not line.strip() or line.lstrip().startswith('#'):continue
        line=re.sub(r'^\s*[-*]\s+','',line.strip())
        line=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',line).replace('**','').replace('`','')
        lines.append(line)
        if len(lines)==4:break
    value='\n'.join(lines)
    return value if len(value)<=360 else value[:357].rsplit(' ',1)[0]+'…'


class UpdatePanel(QWidget):
    def __init__(self,service,parent=None,*,settings=False):
        super().__init__(parent);self.service=service;self.settings_mode=settings
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(8)
        self.title=QLabel('Lupin updates');self.title.setStyleSheet('font-size:16px;font-weight:650');layout.addWidget(self.title)
        self.status=MotionLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        self.current=QLabel('Currently installed: Lupin '+__version__);self.current.setStyleSheet('color:#a6b1bf;font-size:11px');self.current.setVisible(not settings);layout.addWidget(self.current)
        self.summary=QLabel();self.summary.setTextFormat(Qt.TextFormat.PlainText);self.summary.setWordWrap(True)
        self.summary.setStyleSheet('color:#c4ceda;font-size:12px');layout.addWidget(self.summary)
        if not settings:self.status.setStyleSheet('font-size:23px;font-weight:700;color:#f0d9b0')
        self.detail=QLabel();self.detail.setTextFormat(Qt.TextFormat.PlainText);self.detail.setWordWrap(True);self.detail.setStyleSheet('color:#a6b1bf;font-size:11px');layout.addWidget(self.detail)
        if settings:
            self.status.setStyleSheet('font-size:14px;font-weight:650;color:#e4bd7b')
            self.launch=QCheckBox('Check for updates on launch');self.launch.setChecked(service.settings.value('update-on-launch',True,type=bool))
            def launch_changed(value):
                service.settings.setValue('update-on-launch',value);service.configure()
            self.launch.toggled.connect(launch_changed);layout.addWidget(self.launch)
            row=QHBoxLayout();row.setSpacing(12)
            self.interval=QSpinBox();self.interval.setRange(15,10080);self.interval.setSuffix(' min');self.interval.setMinimumWidth(105)
            value=service.settings.value('update-interval-minutes',360,type=int);self.interval.setValue(value if value else 360)
            self.periodic=QCheckBox('Check every');self.periodic.setToolTip('Check for application updates while Lupin is open.')
            self.periodic.setChecked(bool(value));self.interval.setEnabled(bool(value))
            self.interval.setAlignment(Qt.AlignmentFlag.AlignRight)
            def configure(*_):
                self.interval.setEnabled(self.periodic.isChecked());service.settings.setValue('update-interval-minutes',self.interval.value() if self.periodic.isChecked() else 0);service.configure()
            self.interval.valueChanged.connect(configure);self.periodic.toggled.connect(configure)
            row.addWidget(self.periodic,1);row.addWidget(self.interval);layout.addLayout(row)
        self.progress=QProgressBar();self.progress.setRange(0,100);layout.addWidget(self.progress)
        if not settings:self.progress.setFixedHeight(6);self.progress.setTextVisible(False)
        self.actions=QHBoxLayout();self.actions.setSpacing(8)
        self.check=RefreshButton('Check now');self.check.clicked.connect(service.check)
        self.install=QPushButton('Download && install');self.install.setObjectName('primary');self.install.clicked.connect(service.download_install)
        self.cancel=QPushButton('Cancel');self.cancel.clicked.connect(service.cancel)
        self.notes=QPushButton('Release notes');self.notes.setObjectName('ghost');self.notes.clicked.connect(lambda:QDesktopServices.openUrl(QUrl(RELEASES)))
        if settings:
            self.actions.addWidget(self.check);self.actions.addWidget(self.cancel)
            self.actions.addStretch();self.actions.addWidget(self.notes)
            cache_row=QHBoxLayout();self.cache_size=MotionLabel('')
            self.clear_cache=QPushButton('Clear');self.clear_cache.setObjectName('ghost')
            self.clear_cache.setToolTip('Remove downloaded installers. A later update may need a full download.')
            self.clear_cache.clicked.connect(service.clear_cache)
            cache_row.addWidget(self.cache_size,1);cache_row.addWidget(self.clear_cache);layout.addLayout(cache_row)
        else:
            self.actions.addWidget(self.notes);self.actions.addStretch()
            for button in (self.check,self.cancel,self.install):
                button.setMinimumHeight(34);self.actions.addWidget(button)
        layout.addLayout(self.actions)
        if settings:
            layout.addWidget(self.install)
            for control in (self.check,self.install,self.cancel,self.notes):control.setAutoDefault(False)
        service.changed.connect(self.refresh);self.refresh()

    def refresh(self):
        s=self.service;offer=s.offer;new=offer['manifest']['version'] if offer else ''
        if self.settings_mode:
            if not s.busy:self.cached_bytes=s.cache_bytes()
            size=getattr(self,'cached_bytes',0)
            self.cache_size.setText(f'Cached installers · {size/1048576:,.0f} MiB')
            self.clear_cache.setEnabled(bool(size) and not s.busy and not s.committed)
        value=(f'Lupin {__version__} → {new}' if self.settings_mode else f'Lupin {new}') if offer else f'Lupin {__version__}'
        if s.state=='checking':value='Checking for updates…'
        elif s.state=='downloading':value='Downloading Lupin '+new+'…'
        elif s.state=='preparing':value='Preparing installation…'
        elif s.state=='cancelling':value='Cancelling…'
        elif s.state=='installing':value='Restarting to install…'
        elif s.last_checked and not offer and not s.error:value+=' · up to date'
        self.status.setText(value)
        self.title.setText('Lupin updates' if self.settings_mode or not offer else 'Update available')
        self.current.setVisible(not self.settings_mode and bool(offer))
        summary=release_summary(offer) if not self.settings_mode else ''
        self.summary.setText(summary);self.summary.setVisible(bool(summary))
        detail=s.error
        if not detail and offer:detail=f"Up to {offer['package']['bytes']/1_000_000:.1f} MB · Lupin restarts after installation"
        if s.state=='downloading':detail=f'{s.progress[0]/1_000_000:.1f} / {s.progress[1]/1_000_000:.1f} MB downloaded'
        if not detail and s.last_checked:detail='Last checked '+datetime.fromtimestamp(s.last_checked).strftime('%b %d, %H:%M')
        if s.state=='preparing':detail='Approve the system authentication prompt to continue. Cancelling keeps Lupin open.' if s.target.name.startswith('linux-') else 'Verifying the installer before closing Lupin.'
        if not s.target.installable:detail=(detail+'\n' if detail else '')+'Automatic installation is available in packaged builds.'
        self.detail.setText(detail);self.progress.setVisible(s.state=='downloading')
        count,total=s.progress;self.progress.setValue(round(count/max(1,total)*100))
        self.install.setVisible(bool(offer));self.install.setEnabled(s.target.installable and not s.busy and not s.committed)
        self.check.setVisible(self.settings_mode or not offer or bool(s.error))
        if s.state=='cancelling':
            self.check.motion.reset()
        else:
            self.check.motion.set_busy(s.state=='checking',failed=bool(s.error))
        self.check.setEnabled(not s.busy and not s.committed);self.cancel.setVisible(s.busy);self.notes.setVisible(bool(offer))


class UpdateDialog(QDialog):
    def __init__(self,service,parent=None):
        super().__init__(parent);self.setWindowTitle('Lupin update');self.setMinimumWidth(430)
        layout=QVBoxLayout(self);layout.setContentsMargins(22,20,22,20)
        self.panel=UpdatePanel(service,self);layout.addWidget(self.panel)
        self.later=QPushButton('Later');self.later.setMinimumHeight(34);self.later.setDefault(True)
        self.later.clicked.connect(self.reject);self.panel.install.setAutoDefault(False)
        self.panel.actions.insertWidget(self.panel.actions.indexOf(self.panel.install),self.later)
        self.resize(460,self.sizeHint().height())
