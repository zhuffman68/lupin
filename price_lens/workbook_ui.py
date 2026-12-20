"""An explicit workbook review. The selected file and results stay local."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QDialog, QDialogButtonBox, QFileDialog, QLabel, QListWidget, QVBoxLayout

from .background_job import LatestJob
from .reference_drop_notes import load_local_drop_notes
from .reference_workbook import apply_workbook, review_workbook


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
        detail=QLabel('Choose an English workbook you have permission to use. '
                      'Review the changes before applying them. Your file stays on this device.')
        detail.setWordWrap(True)
        body.addWidget(detail)
        controls=QHBoxLayout()
        link=QPushButton('Workbook terms ↗')
        link.clicked.connect(lambda:open_source('https://gms-hub.com/en/terms/'))
        controls.addWidget(link)
        self.button=QPushButton('Import file…')
        self.button.clicked.connect(self.choose)
        controls.addWidget(self.button)
        body.addLayout(controls)
        self.job=LatestJob('lupin-workbook',self)
        self.job.completed.connect(self.review_finished)
        self.review=None
        self.busy=False
        self.applying=False

    def set_busy(self,busy):
        self.busy=busy
        self.button.setEnabled(not busy)

    def reset_review(self):
        self.review=None
        self.applying=False

    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,'Choose GMS Hub monster workbook','',
                                           'Excel workbook (*.xlsx)')
        if path:
            self.start(Path(path))

    def start(self,path):
        if self.busy or self.service.closed or not path:return
        if not self.service.store.value('generation'):
            self.status.setText('Finish the first database download before adding reports.')
            return
        self.reset_review()
        self.set_busy(True)
        self.status.setText('Checking the workbook…')
        database=self.service.store.path
        self.job.submit(lambda token:review_workbook(path,database))

    def review_finished(self,result):
        if self.service.closed:return
        self.set_busy(False)
        store=self.service.store
        if result.error:
            self.reset_review()
            self.status.setText('Could not verify this workbook · saved reports kept')
        elif self.applying:
            self.reset_review()
            store.local_drop_notes=result.value
            self.status.setText(summary(store))
            self.service.updated.emit()
        else:
            review=result.value
            if not (review.added or review.removed or review.changed):
                self.status.setText(f'{review.total:,} reports · no changes in the {review.date} workbook')
            elif self.isVisible():
                self.review=review
                self.show_review()
            else:
                self.status.setText('Import cancelled · saved reports kept')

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
            return
        self.apply_review(review)

    def apply_review(self,review):
        self.applying=True
        self.status.setText('Applying local reports…')
        self.set_busy(True)
        database=self.service.store.path
        def apply(token):
            apply_workbook(review,token.check)
            return load_local_drop_notes(database)
        self.job.submit(apply)
