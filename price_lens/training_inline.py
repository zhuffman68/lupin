"""Inline disclosure and bounded table layout for the single Training viewport."""
from PySide6.QtCore import Qt, QTimer, QEvent, QObject, QPoint, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QWidget,
                               QVBoxLayout, QScrollArea, QSizePolicy)
from .motion import enabled, visibility


def scroll_to(widget, top=False):
    """Reveal the expanded content without stealing keyboard focus."""
    area = widget.parentWidget()
    while area and not isinstance(area, QScrollArea):
        area = area.parentWidget()
    if not area or not widget.isVisible():
        return
    y = widget.mapTo(area.widget(), QPoint()).y()
    bar = area.verticalScrollBar()
    end = y if top else min(y, max(bar.value(), y + widget.height() - area.viewport().height()))
    end = min(bar.maximum(), max(0, end))
    if end == bar.value():
        return
    old = getattr(area, 'training_scroll', None)
    if old:
        old.stop()
        old.deleteLater()
    if not enabled(widget):
        bar.setValue(end)
        return
    animation = area.training_scroll = QPropertyAnimation(bar, b'value', area)
    animation.setDuration(165)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    animation.setStartValue(bar.value())
    animation.setEndValue(end)
    animation.start()


class Fold(QFrame):
    """Keep the header still and clip the body during the height animation."""
    def __init__(self, title, body):
        super().__init__()
        self.setObjectName('fold')
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        self.button = QPushButton()
        self.button.setAccessibleName(title)
        self.button.setCheckable(True)
        self.button.setObjectName('foldButton')
        self.button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.summary = QLabel(self.button)
        self.summary.setObjectName('foldSummary')
        self.summary.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.summary.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        heading = QHBoxLayout(self.button)
        heading.setContentsMargins(194, 0, 12, 0)
        heading.addWidget(self.summary)
        layout.addWidget(self.button)
        self.title = title
        self.body = body
        self.clip = QWidget()
        self.clip.setProperty('sectionDuration', 165)
        self.clip.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Maximum)
        inner = QVBoxLayout(self.clip)
        inner.setContentsMargins(8, 2, 8, 8)
        if body is not None:inner.addWidget(body)
        self.clip.hide()
        layout.addWidget(self.clip)
        self.button.setText('▸   '+title)
        self.button.toggled.connect(self.toggle)

    def toggle(self, opened):
        self.button.setText(('▾   ' if opened else '▸   ')+self.title)
        self.summary.setVisible(not opened)
        self.before(opened)
        visibility(self.clip,opened)
        if opened:
            QTimer.singleShot(185 if enabled(self) else 0,self,self.reveal)

    def reveal(self):
        if self.button.isChecked():
            scroll_to(self)


class InlineRows(QObject):
    """Each table exposes one short page. All wheel motion belongs to Training."""
    def __init__(self, table, layout, limit=6, height=36):
        super().__init__(table)
        self.table=table
        self.limit=limit
        self.page=0
        self.bar=QWidget()
        controls=QHBoxLayout(self.bar)
        controls.setContentsMargins(0,0,0,0)
        self.note=QLabel()
        self.note.setObjectName('expMuted')
        controls.addWidget(self.note,1)
        for name,step in [('Previous',-1),('Next',1)]:
            b=QPushButton(name)
            b.setObjectName('trainingAction')
            b.clicked.connect(lambda _,step=step:self.display(self.page+step))
            controls.addWidget(b)
            if step<0:self.previous=b
            else:self.next=b
        layout.addWidget(self.bar)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.verticalHeader().setDefaultSectionSize(height)
        table.viewport().installEventFilter(self)
        self.display()

    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Wheel:
            event.ignore()
            return True
        return False

    def display(self,page=0):
        table=self.table
        n=table.model().rowCount()
        self.page=max(0,min(page,(n-1)//self.limit))
        start=self.page*self.limit
        end=min(n,start+self.limit)
        table.setUpdatesEnabled(False)
        for i in range(n):
            table.setRowHidden(i,not start<=i<end)
        table.setVisible(bool(n))
        header=table.horizontalHeader()
        top=0 if header.isHidden() else header.sizeHint().height()
        table.setFixedHeight(top+table.verticalHeader().length()+2*table.frameWidth()+2)
        table.setUpdatesEnabled(True)
        self.bar.setVisible(n>self.limit)
        self.note.setText(f'{start+1}–{end} of {n}')
        self.previous.setEnabled(start>0)
        self.next.setEnabled(end<n)
        if hasattr(self,'changed'):self.changed()
