"""An explicit workbook review. The selected file and results stay local."""
from pathlib import Path
import time
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QPushButton, QDialog, QDialogButtonBox, QFileDialog, QLabel, QListWidget, QVBoxLayout

from .background_job import LatestJob
from .refresh_ui import RefreshButton
from .http_json import get_bytes, request_scope
from .reference_drop_notes import load_local_drop_notes
from .reference_workbook import apply_workbook, fetch_workbook, review_workbook


def summary(store):
    reports=[r for (kind,_),rows in store.local_drop_notes.items() if kind=='monsters'
             for r in rows if r.get('origin')=='workbook']
    if not reports:
        return 'No local workbook yet'
    return f"{len(reports):,} workbook reports · {max(r['checked_on'] for r in reports)}"


class WorkbookImport(QDialog):
    def __init__(self,parent,service,open_source,settings,launch):
        super().__init__(parent)
        self.service=service
        self.setWindowTitle('Local drop reports')
        self.resize(440,254)
        body=QVBoxLayout(self)
        body.setContentsMargins(16,16,16,16)
        body.setSpacing(10)
        self.status=QLabel(summary(service.store))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.setStyleSheet('font-size:13px;font-weight:600;color:#efcf92;')
        body.addWidget(self.status)
        detail=QLabel('Check the English GMS Hub workbook for community reports from NiaDB. '
                      'Review changes before saving them on this device. Nothing is uploaded.')
        detail.setWordWrap(True)
        detail.setMinimumHeight(4*detail.fontMetrics().lineSpacing())
        body.addWidget(detail)
        self.settings=settings
        self.launch=launch
        self.download=RefreshButton('Check GMS Hub')
        self.download.setObjectName('primary')
        self.download.clicked.connect(self.check_now)
        body.addWidget(self.download)
        self.auto=QCheckBox('Check daily for workbook changes')
        self.auto.setChecked(settings.value('auto-drop-workbook',False,type=bool))
        self.auto.toggled.connect(self.toggle)
        body.addWidget(self.auto)
        controls=QHBoxLayout()
        link=QPushButton('GMS Hub ↗')
        link.clicked.connect(lambda:open_source('https://gms-hub.com/en/monsters/'))
        controls.addWidget(link)
        self.button=QPushButton('Import file…')
        self.button.clicked.connect(self.choose)
        controls.addWidget(self.button)
        body.addLayout(controls)
        self.job=LatestJob('lupin-workbook',self)
        self.job.completed.connect(self.review_finished)
        self.review=None
        self.automatic=False
        self.applying=False
        self.busy=False
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.schedule)
        service.updated.connect(self.schedule)
        self.schedule()

    def toggle(self,enabled):
        self.settings.setValue('auto-drop-workbook',enabled)
        self.schedule()

    def schedule(self):
        self.timer.stop()
        if (self.service.closed or not self.auto.isChecked() or self.busy or self.review
                or not self.service.store.value('generation')):
            return
        if self.service.busy:
            self.timer.start(60000)
            return
        try:age=time.time()-float(self.settings.value('drop-workbook-at',0))
        except (ValueError,TypeError):age=86400
        if 0<=age<86400:
            self.timer.start(max(1000,round((86400-age)*1000)))
        else:
            self.start(None,automatic=True)

    def check_now(self):
        if self.review is not None:
            self.show_review()
        else:
            self.start(None)

    def set_busy(self,busy,failed=False):
        self.download.motion.set_busy(busy,failed)
        self.busy=busy
        self.button.setEnabled(not busy)
        self.download.setEnabled(not busy)

    def reset_review(self):
        self.review=None
        self.launch.setText('Drop reports…')
        self.download.setText('Check GMS Hub')
        self.applying=False

    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,'Choose GMS Hub monster workbook','',
                                           'Excel workbook (*.xlsx)')
        if path:
            self.start(Path(path))

    def start(self,path,automatic=False):
        if self.busy or self.service.closed:return
        if not self.service.store.value('generation'):
            self.status.setText('Finish the first database download before adding reports.')
            return
        self.reset_review()
        self.automatic=automatic
        self.set_busy(True)
        self.status.setText('Checking the workbook…')
        database=self.service.store.path
        if path:
            self.job.submit(lambda token:review_workbook(path,database))
        else:
            self.settings.setValue('drop-workbook-at',time.time())
            def download(token):
                with request_scope(token):
                    return fetch_workbook(database,get_bytes,token.check)
            self.job.submit(download)

    def review_finished(self,result):
        if self.service.closed:return
        self.set_busy(False,failed=result.error is not None)
        store=self.service.store
        if result.error:
            reason=str(result.error) if type(result.error) is ValueError else 'Check failed. Try importing the English .xlsx file'
            self.status.setText(reason+' · saved reports kept')
            self.reset_review()
        elif self.applying:
            self.reset_review()
            store.local_drop_notes=result.value
            self.status.setText(summary(store))
            self.service.updated.emit()
        else:
            review=result.value
            if not (review.added or review.removed or review.changed):
                self.status.setText(f'{review.total:,} reports · no changes in the {review.date} workbook')
            else:
                self.review=review
                self.status.setText(f'{review.date} · {len(review.added):,} added · '
                                    f'{len(review.changed):,} changed · {len(review.removed):,} removed')
                self.download.setText('Review changes…')
                self.launch.setText('Review drops…')
                if not self.automatic and self.isVisible():
                    self.show_review()
        self.schedule()

    def show_review(self):
        review=self.review
        dialog=QDialog(self)
        dialog.setWindowTitle('Review local drops')
        dialog.resize(455,410)
        layout=QVBoxLayout(dialog)
        heading=QLabel(f'{review.total:,} reports · {review.monsters} monsters · {review.date}')
        heading.setStyleSheet('font-size:14px;font-weight:650;color:#efcf92;')
        layout.addWidget(heading)
        layout.addWidget(QLabel(f'{len(review.added):,} added  ·  {len(review.changed):,} changed  ·  '
                                f'{len(review.removed):,} removed'))
        changes=QListWidget()
        for label,rows in (('Remove',review.removed),('Change',review.changed),('Add',review.added)):
            changes.addItems([label+'   '+row for row in rows])
        if not changes.count():changes.addItem('No relationship changes')
        layout.addWidget(changes)
        notice=QLabel('Replaces only your local workbook. Personal notes and shared reports stay intact.')
        notice.setWordWrap(True)
        layout.addWidget(notice)
        actions=QDialogButtonBox(QDialogButtonBox.StandardButton.Apply | QDialogButtonBox.StandardButton.Cancel)
        actions.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(dialog.accept)
        actions.rejected.connect(dialog.reject)
        actions.button(QDialogButtonBox.StandardButton.Cancel).setDefault(True)
        layout.addWidget(actions)
        accepted=dialog.exec()
        dialog.deleteLater()
        if not accepted or self.service.closed:
            self.reset_review()
            self.status.setText(summary(self.service.store))
            self.schedule()
            return
        self.applying=True
        self.status.setText('Applying local reports…')
        self.set_busy(True)
        database=self.service.store.path
        def apply(token):
            apply_workbook(review,token.check)
            return load_local_drop_notes(database)
        self.job.submit(apply)
