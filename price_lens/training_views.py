"""Single Training dashboard with inline charts, rewards and history."""
from datetime import datetime
from statistics import median
import sqlite3
import time

from PySide6.QtCore import Qt, QRect, QEvent, QObject, QTimer
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QComboBox,
    QFrame, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QButtonGroup,
    QLineEdit, QSpinBox, QCompleter, QStyledItemDelegate, QSizePolicy)

from .experience import clock_text, duration_text
from .experience_widgets import label, number
from .motion import visibility
from .reference_widgets import row_surface, thumbnail
from .training_chart import TrainingChart
from .training_comparison import compare_maps, excluded
from .training_stats import (EXP,PCT,MESO,ITEMS,combined_items,elapsed,hourly,loot_values,
                             period_rows,raw_time,series,sessions,summarize)
from .domain import key
from . import gui_currency
from .training_inline import Fold, InlineRows, scroll_to

COLORS = {EXP:'#edc582',PCT:'#edc582',MESO:'#a8dba4',ITEMS:'#99caff'}
NAMES = {PCT:'EXP %',EXP:'EXP',MESO:'Meso',ITEMS:'Items'}


def button(title, action=None):
    b=QPushButton(title)
    b.setObjectName('trainingAction')
    if action:b.clicked.connect(action)
    return b


def text(value='', style='expMuted'):
    w=label(value,style)
    w.setWordWrap(False)
    w.setProperty('elideRight',True)
    w.setMinimumWidth(0)
    w.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
    return w


def picker(values):
    box=QComboBox()
    box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    box.setMinimumContentsLength(1)
    for title,data in values:box.addItem(title,data)
    return box


def row(layout,*widgets):
    r=QHBoxLayout();r.setSpacing(5)
    for widget in widgets:
        if isinstance(widget,tuple):r.addWidget(*widget)
        elif widget is None:r.addStretch()
        else:r.addWidget(widget)
    layout.addLayout(r)
    return r


def card(layout):
    box=QFrame();box.setObjectName('analyticsCard')
    inner=QVBoxLayout(box);inner.setContentsMargins(12,8,12,8);inner.setSpacing(5)
    layout.addWidget(box)
    return inner


def switch(parent, choices, selected, callback):
    group=QButtonGroup(parent)
    for name,value in choices:
        b=button(name)
        group.addButton(b,value)
        b.setCheckable(True)
        b.setChecked(value==selected)
    group.idClicked.connect(callback)
    return group


def figures(layout,labels,columns=2):
    grid=QGridLayout();grid.setSpacing(3);result=[]
    for i,title in enumerate(labels):
        column=i%columns
        grid.setColumnStretch(column,1)
        cap=text(title)
        fig=number('—','analyticsValue')
        fig.setMinimumWidth(0)
        grid.addWidget(cap,2*(i//columns),column)
        grid.addWidget(fig,2*(i//columns)+1,column)
        result.append((cap,fig))
    layout.addLayout(grid)
    return result


def put(fields,values):
    for (cap,fig),value in zip(fields,values):
        fig.setText(value)
        fig.setToolTip(cap.text()+'  ·  '+value)


def fmt(value,metric,approx=False):
    if value is None:return '—'
    return ('≈' if approx else '')+(f'{value:,.2f}%' if metric==PCT else f'{value:,.0f}')


def rate_for(r,metric):
    if metric==MESO:
        if r.get('meso_basis')!='pickups':return None
        return hourly(r.get('mesos'),r.get('meso_seconds',0))
    if metric==ITEMS:
        return hourly(r.get('item_quantity'),r.get('item_seconds',r.get('meso_seconds',0)))
    if metric==EXP:return hourly(r['exp'],raw_time(r))
    return hourly(r['progress'],r['seconds'])


def stamp(row):
    return datetime.fromtimestamp(row['started']).strftime('%b %d · %H:%M')


UNITS={EXP:' EXP',PCT:'%',MESO:' mesos',ITEMS:' items'}


class PaceGraph(QFrame):
    """Use one graph for live pace and separate inline graphs for old runs."""
    def __init__(self, panel):
        super().__init__()
        self.setObjectName('analyticsCard')
        self.panel=panel
        self.parts=[]
        self.runs=[]
        self.total={}
        self.receipts=[]
        self.selection=None
        self.options=[]
        layout=QVBoxLayout(self)
        layout.setContentsMargins(11,7,11,6)
        layout.setSpacing(3)
        self.metrics=switch(self,[(title,i) for i,title in NAMES.items()],PCT,self.refresh)
        self.mode=picker([('Per hour',False),('Total',True)])
        self.range_box=picker([('15 min',900),('30 min',1800),('1 hour',3600),('Full run',0)])
        self.range_box.setCurrentIndex(3)
        for combo in (self.mode,self.range_box):
            combo.currentIndexChanged.connect(self.refresh)
            combo.setFixedWidth(86)
        self.item=picker([])
        self.item.currentIndexChanged.connect(self.refresh)
        self.caption=text()
        self.caption.setProperty('quietUpdates',True)
        self.context=text()
        self.context.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        self.graph=TrainingChart(self.caption)
        self.graph.setMinimumHeight(56)
        for b in self.metrics.buttons():
            b.setStyleSheet('QPushButton#trainingAction{ padding:2px 6px; }')
        self.controls=row(layout,*self.metrics.buttons(),(self.item,1),None,self.mode,self.range_box)
        self.item.setMinimumWidth(50)
        self.item.view().setMinimumWidth(245)
        self.item.setAccessibleName('Item to graph')
        self.item.hide()
        layout.addWidget(self.graph,1)
        row(layout,(self.caption,6),(self.context,4))
        self.metrics.button(EXP if panel.display_mode=='raw' else PCT).setChecked(True)

    def present(self,parts,total,receipts,runs=(),identity=None):
        self.parts=parts
        self.total=total
        self.receipts=receipts
        self.runs=runs
        self.selection=identity
        options=[(r.name,r.identity) for r in receipts]
        if options!=self.options:
            self.options=options
            current=self.item.currentData()
            self.item.blockSignals(True)
            self.item.clear()
            self.item.addItem('All items',None)
            for name,ident in options:self.item.addItem(name,ident)
            self.item.setCurrentIndex(next((i for i in range(1,self.item.count())
                                           if self.item.itemData(i)==current),0))
            self.item.blockSignals(False)
        self.refresh()

    def refresh(self,*_):
        metric=self.metrics.checkedId()
        if not self.total or metric<0:return
        cumulative=self.mode.currentData()
        choose=metric==ITEMS and bool(self.receipts)
        self.item.setVisible(choose)
        self.metrics.button(ITEMS).setVisible(not choose)
        self.controls.setStretch(5,0 if choose else 1)
        if choose:self.item.setToolTip(self.item.currentText())
        item=self.item.currentData() if choose else None
        average=rate_for(self.total,metric)
        if item:
            count=sum(r.quantity for r in self.receipts if r.identity==tuple(item))
            average=hourly(count,self.total['item_seconds'])
        unit=UNITS[metric]+('' if cumulative else '/hr')
        span=self.range_box.currentData()
        self.range_box.setVisible(not self.runs)
        names=None
        markers=[]
        if self.runs:
            names=[stamp(r) for r in reversed(self.runs)]
            fields={EXP:'exp',PCT:'progress',MESO:'mesos',ITEMS:'item_quantity'}
            points=[]
            for i,r in enumerate(reversed(self.runs)):
                gain=r.get(fields[metric])
                if metric==MESO and r.get('meso_basis')!='pickups':gain=None
                points.append((i,gain if cumulative else rate_for(r,metric)))
            span=0
            note=f'Last {len(points)} runs' if len(points)>1 else 'Last run'
            empty='No saved measurements for this metric'
        else:
            curve=series(self.parts,metric,cumulative=cumulative,item=item)
            markers=curve.markers
            points=curve.points
            note=('Best 5m  '+fmt(curve.best,metric)+'/hr' if curve.best is not None else '')
            empty='Measuring pace…' if self.panel.requested else 'Start tracking to see your pace'
        self.context.setText(note)
        self.context.setToolTip(note)
        self.graph.set_series(points,None if cumulative else average,COLORS[metric],unit,empty,
            markers=markers,names=names,span=span,key=(metric,item,cumulative,span,self.selection))


class Loot(QWidget):
    def __init__(self,panel,*,saved=False):
        super().__init__()
        self.panel=panel
        self.saved=saved
        self.catalog=None
        self.records={}
        self.receipts=[]
        self.total={}
        self.valuation_key=None
        self.details=None
        layout=QVBoxLayout(self)
        layout.setContentsMargins(5,4,5,4);layout.setSpacing(8)
        if not saved:
            self.goal=QLineEdit()
            self.goal.setMaxLength(200)
            self.goal.setPlaceholderText('Item to collect')
            self.goal.setClearButtonEnabled(True)
            self.quantity=QSpinBox()
            self.quantity.setRange(1,999999);self.quantity.setValue(100)
            self.quantity.setAccessibleName('Target quantity')
            self.quantity.setMinimumWidth(96)
            self.target_status=text()
            self.goal.textChanged.connect(self.update_target)
            self.quantity.valueChanged.connect(self.update_target)
            row(layout,(self.goal,1),self.quantity)
            layout.addWidget(self.target_status)
        self.estimate=picker([('Market',2),('NPC',1)])
        self.estimate.setFixedWidth(104)
        self.estimate.currentIndexChanged.connect(self.show_estimates)
        row(layout,(text('Loot estimate','expIdentity'),1),self.estimate)
        self.valuation=figures(layout,['Picked up','Item value','Combined / hr'],3)
        self.top=text()
        layout.addWidget(self.top)

    def present(self,receipts,total):
        self.receipts=receipts
        self.total=total
        if not self.saved:self.update_target()
        if self.details is None:
            from .experience_widgets import PickupDetails
            scope='training-saved-pickups' if self.saved else 'training-live-pickups'
            self.details=PickupDetails(self,self.panel.pickup_media,self.panel.mesos.catalog_item,image_scope=scope)
            self.layout().addWidget(self.details)
        self.details.present(receipts,total.get('item_quantity'))
        self.show_estimates()

    def update_target(self):
        title=key(self.goal.text())
        if not title:
            self.target_status.setText('Choose an item and a target quantity.')
            return
        count=sum(r.quantity for r in self.receipts if key(r.name)==title)
        goal=self.quantity.value()
        gain=hourly(count,self.total.get('item_seconds',0),10)
        eta='Target reached' if count>=goal else ('ETA '+duration_text((goal-count)*3600/gain)
                                                  if gain else 'Waiting for pickups')
        self.target_status.setText(f'{count:,} / {goal:,}   ·   {eta}')

    def reprice(self):
        self.valuation_key=None
        self.records.clear()
        if self.details:self.details.catalog_changed()
        if self.isVisible():self.show_estimates()

    def show_estimates(self,*_):
        if not self.total:return
        p=self.panel
        live=not self.saved
        if live and self.catalog is not p.mesos.catalog:
            self.catalog=p.mesos.catalog
            names=sorted({item.name for item in self.catalog.items}) if self.catalog else []
            complete=QCompleter(names,self.goal)
            complete.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            complete.setFilterMode(Qt.MatchFlag.MatchContains)
            self.goal.setCompleter(complete)
        cache_key=(id(p.mesos.catalog),tuple(self.receipts),int(time.time()/60))
        if cache_key!=self.valuation_key:
            self.valuation_key=cache_key
            lookup=p.mesos.catalog_item
            identities={item.game_id for receipt in self.receipts if (item:=lookup(receipt))}
            missing=identities-self.records.keys()
            if p.journal_store and missing:
                try:
                    records=p.journal_store.entries('items',missing)
                    self.records.update({i:records.get(i) for i in missing})
                except (sqlite3.Error,OSError):pass
            self.estimates=loot_values(self.receipts,lookup,p.market_quote,self.records,time.time())
        which=self.estimate.currentData()
        amounts=[(r[which],r[0].name) for r in self.estimates if r[which] is not None]
        value=sum(amount for amount,name in amounts) if amounts else None
        cash=self.total['mesos']
        combined=hourly((cash or 0)+(value or 0),self.total['meso_seconds'],10) if cash is not None else None
        put(self.valuation,[fmt(n,MESO)+(' mesos' if n is not None else '') for n in (cash,value,combined)])
        top=sorted(amounts,reverse=True)
        info=[f'{name}   {v:,}' for v,name in top]
        missing='Waiting for item pickups' if not self.receipts else 'No matching prices for these pickups'
        self.top.setText((f'{len(top)} of {len(self.receipts)} priced   ·   '+info[0]) if top else missing)
        self.top.setToolTip('Current local estimates · unpriced items excluded\n'+'\n'.join(info[:20]))
        self.valuation[1][1].setToolTip('Current local prices · unpriced items excluded')
        self.valuation[0][1].setToolTip('Confirmed meso pickups')
        self.valuation[2][1].setToolTip((f'Estimated total   {cash+(value or 0):,} mesos\n' if cash is not None else '')+
                                        'Direct pickups plus estimated item value per hour, before expenses.')

        if self.details:self.details.show_values(self.estimates,which)


class RunDetails(QWidget):
    def __init__(self,panel):
        super().__init__()
        self.panel=panel
        self.data=[]
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0);layout.setSpacing(5)
        self.heading=text('','expIdentity')
        self.map_picker=picker([])
        self.map_picker.currentIndexChanged.connect(self.select_segment)
        layout.addWidget(self.heading)
        layout.addWidget(self.map_picker)
        self.fields=figures(layout,['Gained','EXP / hr','Meso / hr'],3)
        self.note=text()
        layout.addWidget(self.note)
        self.plot=PaceGraph(panel)
        self.plot.graph.setFixedHeight(125)
        layout.addWidget(self.plot)
        self.loot=Loot(panel,saved=True)
        layout.addWidget(self.loot)
        self.hide()

    def present(self,group):
        try:self.data=self.panel.history.details([r['id'] for r in group['parts']])
        except (sqlite3.Error,ValueError,OSError) as error:
            self.panel.storage_error='Could not load session: '+str(error)
            return
        if not self.data:return
        self.map_picker.blockSignals(True)
        self.map_picker.clear()
        self.map_picker.addItem('Entire session')
        for i,(r,_) in enumerate(self.data,1):
            self.map_picker.addItem(f"{i} · {r['map_name']} · {clock_text(elapsed(r))}")
        self.map_picker.blockSignals(False)
        self.map_picker.setVisible(len(self.data)>1)
        self.select_segment(0)
        visibility(self,True)
        QTimer.singleShot(170,self,lambda:scroll_to(self))

    def select_segment(self,index):
        parts=self.data[index-1:index] if index else self.data
        rows=[r for r,_ in parts]
        total=summarize(rows)
        first=rows[0]
        self.heading.setText(f"{first['map_name']}  ·  {stamp(first)}")
        self.heading.setToolTip(self.heading.text())
        put(self.fields,[fmt(total['exp'],EXP,total['approximate_exp']),
                         fmt(rate_for(total,EXP),EXP,total['approximate_exp']),fmt(rate_for(total,MESO),MESO)])
        notes=' · '.join(dict.fromkeys(r['notes'] for r in rows if r.get('notes')))
        self.note.setText(f"{total['progress']:+.2f}%  ·  {clock_text(elapsed(total))}  ·  {total['lost']:.2f}% lost"+('  ·  '+notes if notes else ''))
        self.note.setToolTip(self.note.text())
        receipts=combined_items(rows)
        self.plot.setVisible(any(data for r,data in parts))
        self.plot.present([(r['map_name'],r['start_level'],data) for r,data in parts],total,receipts,identity=first['id'])
        self.loot.present(receipts,total)
        self.panel.saved_pickup_details=self.loot.details

class RunDelegate(QStyledItemDelegate):
    """One painted row per session, with stable columns at narrow widths."""
    def paint(self,painter,option,index):
        values=index.data(Qt.ItemDataRole.UserRole)
        if not values:return
        title,subtitle,exp,cash=values
        painter.save()
        try:
            box=option.rect.adjusted(1,3,-2,-3)
            row_surface(painter,option,box)
            icon=index.data(Qt.ItemDataRole.DecorationRole)
            if isinstance(icon,QIcon):
                icon.paint(painter,QRect(box.left()+9,box.center().y()-15,30,30))
            def draw(y,x,width,value,tone,large=False,right=False):
                font=painter.font();font.setPixelSize(12 if large else 11);font.setBold(large)
                painter.setFont(font);painter.setPen(QColor(tone))
                align=Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft
                line=painter.fontMetrics().elidedText(value,Qt.TextElideMode.ElideRight,max(1,width))
                painter.drawText(QRect(x,box.y()+y,width,18),align|Qt.AlignmentFlag.AlignVCenter,line)
            start=box.left()+46
            draw(9,start,box.width()-184,title,'#e7ecf5',True)
            draw(31,start,box.width()-184,subtitle,'#aab8cb')
            draw(9,box.right()-134,124,exp,'#ecca8b',True,True)
            if cash!='—':
                gui_currency.paint_icon(painter,QRect(box.right()-24,box.y()+33,14,14))
            draw(31,box.right()-134,106,cash,'#b4d8aa',False,True)
        finally:painter.restore()


class TrainingViews(QObject):
    """Control the inline sections. A single list serves history and map rankings."""
    def __init__(self,panel,layout):
        super().__init__(panel)
        self.panel=p=panel
        self.rows=[]
        self.idle_runs=[]
        self.last=None
        self.icon_urls={}
        self.icons={}
        self.opened=None
        self.stats=PaceGraph(p)
        layout.addWidget(self.stats)
        self.loot=Loot(p)
        self.loot_fold=Fold('Loot value and target',self.loot)
        self.history=QWidget()
        self.history_fold=Fold('Training history',self.history)
        self.map_fold=Fold('Compare maps',None)
        self.sections=(self.loot_fold,self.history_fold,self.map_fold)
        for fold in self.sections:
            layout.addWidget(fold)
            fold.before=lambda opened,f=fold:self.toggle(f,opened)
        layout.addStretch()
        p.history_button=self.history_fold.button
        p.compare_button=self.map_fold.button
        self.build_history()
        p.setStyleSheet(p.styleSheet()+"""
            QFrame#analyticsCard, QFrame#fold {background:#222b39;border:none;border-radius:9px;}
            QFrame#analyticsCard QLabel, QFrame#fold QLabel {background:transparent;border:none;}
            QLabel#analyticsValue {font-size:15px;font-weight:600;color:#ecf0f6;}
            QLabel#foldSummary {color:#a9bbd1;font-size:11px;}
            QPushButton#foldButton {text-align:left;color:#dce5f1;font-size:12px;
                padding:5px 12px;border:0;background:transparent;font-weight:600;}
            QPushButton#foldButton:hover {background:#2c394c;}
            QPushButton#foldButton:checked {color:#f1ce96;}
            QPushButton#trainingAction:checked {background:#44536b;color:#ffe0a7;border-color:#596b85;}
            QComboBox, QSpinBox {padding:3px 4px;font-size:11px;min-height:15px;}
            QSpinBox {background:#1b2330;color:#e4eaf3;border:1px solid #3b485c;border-radius:6px;}
            QLineEdit#inlineField {background:#1c2532;border:1px solid #303c4b;color:#c3cfdd;
                font-size:11px;border-radius:5px;padding:4px 7px;}
            QLineEdit#inlineField:focus {border-color:#ae8c59;}
            QTableWidget#trainingRuns {background:transparent;border:none;}
            QTableWidget#trainingRuns::item {padding:0;border:none;}
        """)
        self.history.installEventFilter(self)
        self.stats.graph.setFixedHeight(72)
        self.stats.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.viewport=None

    def bind_viewport(self,viewport):
        self.viewport=viewport
        viewport.installEventFilter(self)
        self.fit()

    def fit(self):
        if not self.viewport:return
        # Open folds never shrink the graph. The outer scroll area owns all
        # overflow, even during a rapid collapse and reopen.
        available=self.viewport.height()
        compact=available<600
        layout=self.panel.layout()
        layout.setSpacing(2 if compact else 6)
        for fold in self.sections:
            fold.button.setFixedHeight(25 if compact else 32)
        for frame in self.panel.findChildren(QFrame,'trainingCard'):
            v=frame.layout()
            v.setContentsMargins(14,3 if compact else 7,14,3 if compact else 7)
        layout.invalidate()
        # The compact layout reserves room for the extra raw line, paused
        # status and controls even before an identity becomes available.
        layout.invalidate()
        fixed=layout.minimumSize().height()-self.stats.graph.minimumHeight()
        for fold in self.sections:
            fixed-=max(0,fold.minimumSizeHint().height()-fold.button.minimumHeight())
        height=max(58,min(230,available-fixed-4))
        if self.stats.graph.minimumHeight()!=height:self.stats.graph.setFixedHeight(height)

    def eventFilter(self,obj,event):
        if obj is self.viewport and event.type() in (QEvent.Type.Resize,QEvent.Type.Show):
            if self.opened and event.type()==QEvent.Type.Resize and event.oldSize().height()==event.size().height():
                return False
            self.fit()
            QTimer.singleShot(0,self,self.fit)
            QTimer.singleShot(50,self,self.fit)
        if obj is self.history and self.panel.pickup_media:
            if event.type()==QEvent.Type.Show:self.refresh_icons()
            elif event.type()==QEvent.Type.Hide:self.panel.pickup_media.observe((),owner='training-maps')
        return False

    def toggle(self,fold,opened):
        if not opened:
            if fold is self.history_fold and self.panel.journal_button.isChecked():
                self.panel.journal_button.setChecked(False)
            if fold is self.opened:self.opened=None
            return
        old=self.opened
        self.opened=fold
        if old is not None and old!=fold:old.button.setChecked(False)
        if fold is self.loot_fold:
            self.update_loot(self.panel.numeric_values())
            return
        if self.panel.journal_button.isChecked():self.panel.journal_button.setChecked(False)
        if self.history.parentWidget() is not fold.clip:
            self.history.setParent(fold.clip)
            fold.clip.layout().addWidget(self.history)
        self.history.show()
        self.map_icons()
        self.refresh_history()

    def reprice(self):
        self.loot.reprice()
        self.details.loot.reprice()
        self.icon_urls.clear()

    def update_loot(self,values):
        p=self.panel
        t=dict(mesos=values['meso_gain'] if values['meso_observed'] else None,
               meso_seconds=p.mesos.seconds,item_seconds=p.mesos.seconds,item_quantity=values['item_quantity'])
        self.loot.present(list(p.mesos.items.values()),t)
        p.pickup_details=self.loot.details

    def live(self,values):
        if values is self.last:return
        self.last=values
        p=self.panel
        if self.loot_fold.button.isChecked():self.update_loot(values)
        if not p.requested and self.idle_runs:
            runs=self.idle_runs
            self.stats.present([],summarize([r for g in runs for r in g['parts']]),[],runs,identity='recent')
        else:
            totals=dict(values['totals'],session_seconds=p.mesos.seconds,meso_basis='pickups',
                mesos=values['meso_gain'] if values['meso_observed'] else None,meso_seconds=p.mesos.seconds,
                item_seconds=p.mesos.seconds,item_quantity=values['item_quantity'])
            parts=p.timeline.live(values['run'],p.mesos)
            self.stats.present(parts,totals,list(p.mesos.items.values()),identity=p.timeline.identity)
        self.update_goal()

    def update_goal(self):
        name=self.loot.goal.text().strip()
        if name:
            count=sum(r.quantity for r in self.panel.mesos.items.values() if key(r.name)==key(name))
            summary=f'{count:,} / {self.loot.quantity.value():,}'
        else:
            summary=f'{self.panel.mesos.item_count:,} items' if self.panel.mesos.item_count else ''
        self.loot_fold.summary.setText(summary)

    def refresh_icons(self):
        media=self.panel.pickup_media
        if not media or not self.history.isVisible():return
        table=self.panel.table
        names=[url for url,indices in self.icons.items() if any(not table.isRowHidden(i) for i in indices)]
        media.observe(names,owner='training-maps')
        for url in names:
            if not media.image(url,scoped=True).isNull():self.image_ready(url)

    def build_history(self):
        p=self.panel
        layout=QVBoxLayout(self.history)
        layout.setContentsMargins(3,2,3,4)
        layout.setSpacing(6)
        p.filter=picker([])
        self.period=picker([('Today',1),('7 days',7),('30 days',30),('All time',0)])
        self.period.setCurrentIndex(3)
        self.trends=button('Trends')
        self.trends.setCheckable(True)
        self.sort=picker([('EXP / hr',EXP),('Progress / hr',PCT),('Meso / hr',MESO),('Items / hr',ITEMS)])
        self.sort.setCurrentIndex(1)
        self.sort.setFixedWidth(114)
        row(layout,(p.filter,1),(self.period,1),self.sort,self.trends)
        self.heading=text('','expIdentity')
        layout.addWidget(self.heading)
        self.overview=figures(layout,['Total EXP','EXP / hr','Meso / hr','Picked up','Levels gained','Items'],3)
        self.tip=text()
        self.chart=TrainingChart(self.tip)
        self.chart.setFixedHeight(130)
        layout.addWidget(self.chart)
        layout.addWidget(self.tip)
        p.table=QTableWidget(0,1)
        p.table.setObjectName('trainingRuns')
        p.table.setItemDelegate(RunDelegate(p.table))
        p.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        p.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        p.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        p.table.setMouseTracking(True)
        p.table.setShowGrid(False)
        p.table.horizontalHeader().hide()
        p.table.verticalHeader().hide()
        p.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        p.table.cellClicked.connect(self.open_index)
        from PySide6.QtGui import QShortcut,QImage
        self.placeholder=thumbnail(None,'',30,image=QImage())
        self.enter=QShortcut(Qt.Key.Key_Return,p.table)
        self.enter.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.enter.activated.connect(lambda:self.open_index(p.table.currentRow()))
        layout.addWidget(p.table)
        self.pages=InlineRows(p.table,layout,limit=5,height=62)
        self.pages.changed=self.page_changed
        self.empty=text()
        layout.addWidget(self.empty)
        self.map_summary=text()
        self.runs=picker([])
        self.runs.currentIndexChanged.connect(self.show_visit)
        layout.addWidget(self.map_summary)
        layout.addWidget(self.runs)
        self.details=RunDetails(p)
        layout.addWidget(self.details)
        p.journal_button=button('Drop journal')
        p.journal_button.setCheckable(True)
        p.journal_button.toggled.connect(self.toggle_journal)
        p.export_button=button('Export CSV…',p.export)
        p.export_button.setToolTip('Export all saved map segments')
        row(layout,p.journal_button,None,p.export_button)
        self.icons={}
        if p.pickup_media:p.pickup_media.ready.connect(self.image_ready)
        p.filter.currentIndexChanged.connect(self.render)
        self.period.currentIndexChanged.connect(self.render)
        self.sort.currentIndexChanged.connect(self.render)
        self.trends.toggled.connect(self.render)
        self.loot.goal.textChanged.connect(self.update_goal)
        self.loot.quantity.valueChanged.connect(self.update_goal)

    def toggle_journal(self,opened):
        p=self.panel
        if opened and not p.journal:
            from .drop_journal import DropJournal
            p.journal=DropJournal(self.history)
            self.history.layout().addWidget(p.journal)
        if opened:
            p.journal.present(p.history,p.journal_store)
            QTimer.singleShot(40,p.journal,lambda:scroll_to(p.journal))
        elif p.journal:
            p.journal.hide()
            p.journal.job.cancel()

    def page_changed(self):
        self.selected=None
        visibility(self.details,False)
        self.runs.hide()
        self.map_summary.hide()
        self.refresh_icons()

    def refresh_history(self):
        p=self.panel
        if not p.history:return
        try:self.rows=p.history.rows(include_items=False)
        except (OSError,sqlite3.Error,ValueError) as error:
            p.storage_error='Could not read session history: '+str(error)
            return
        selected=p.filter.currentData()
        characters=sorted({r['character'] for r in self.rows if r['character']})
        p.filter.blockSignals(True)
        p.filter.clear();p.filter.addItem('All characters','')
        for name in characters:p.filter.addItem(name,name)
        p.filter.setCurrentIndex(max(0,p.filter.findData(selected)))
        p.filter.blockSignals(False)
        selected_runs=sessions(self.rows)
        self.idle_runs=selected_runs[:10]
        self.history_fold.summary.setText(f'{len(selected_runs)} runs' if selected_runs else '')
        self.last=None
        p.export_button.setEnabled(bool(self.rows))
        p.comparisons=compare_maps(self.rows,p.display_mode=='raw')
        p.refresh_best()
        self.render()

    def map_icons(self):
        p=self.panel
        if self.icon_urls or not p.journal_store or not p.pickup_media:return
        try:
            with p.journal_store.connect() as db:
                for name,street,icon in db.execute(
                        "SELECT name,json_extract(body,'$.street_name'),icon FROM entities WHERE kind='maps'"):
                    self.icon_urls[name]=icon
                    if street:self.icon_urls[f'{street}: {name}']=icon
        except (sqlite3.Error,OSError):pass

    def image_ready(self,url):
        if not self.history.isVisible() or url not in self.icons:return
        icon=thumbnail(self.panel.pickup_media,url,30)
        for i in self.icons[url]:
            item=self.panel.table.item(i,0)
            if item:item.setIcon(icon)

    def open_index(self,index,column=0):
        p=self.panel
        if index<0 or index>=p.table.rowCount():return
        if index==self.selected:
            self.page_changed()
            p.table.clearSelection()
            return
        self.selected=index
        if not self.comparing:
            self.details.present(p.history_records[index])
            return
        m=self.map_rows[index]
        self.visits=[r for r in self.filtered if (r['character'],r['map_name'],r['start_level'])==
                     (m.character,m.name,m.level) and not excluded(r,self.raw)]
        metric=self.sort.currentData()
        rates=[v for r in self.visits if (v:=rate_for(r,metric)) is not None]
        summary=f'Median {fmt(median(rates),metric)}   ·   Best {fmt(max(rates),metric)}' if rates else 'No pickup rates'
        items=combined_items(p.history.item_rows([r['id'] for r in self.visits if r.get('item_quantity')]))
        if items:summary+=f'   ·   {items[0].name} ×{items[0].quantity:,}'
        self.map_summary.setText(summary)
        self.map_summary.setToolTip(summary+'\n'+'\n'.join(f'{i.name} ×{i.quantity:,}' for i in items[:10]))
        self.map_summary.show()
        self.runs.blockSignals(True)
        self.runs.clear()
        for r in self.visits:self.runs.addItem(stamp(r)+'   ·   '+clock_text(elapsed(r)))
        self.runs.blockSignals(False)
        self.runs.setVisible(len(self.visits)>1)
        self.show_visit(0)

    def show_visit(self,index):
        if index>=0:self.details.present({'parts':[self.visits[index]]})

    def render(self,*_):
        p=self.panel
        who=p.filter.currentData()
        self.filtered=rows=period_rows([r for r in self.rows if not who or r['character']==who],self.period.currentData())
        metric=self.sort.currentData()
        self.comparing=p.compare_button.isChecked()
        self.sort.model().item(3).setEnabled(not self.comparing)
        if self.comparing and metric==ITEMS:
            self.sort.setCurrentIndex(0)
            return
        self.raw=raw=metric==EXP or metric==MESO and p.display_mode=='raw'
        self.map_rows=compare_maps(rows,raw)
        if metric==MESO:
            self.map_rows.sort(key=lambda m:m.mesos_minute if m.mesos_minute is not None else -1,reverse=True)
        else:self.map_rows.sort(key=lambda m:m.exp_minute,reverse=True)
        groups=sessions(rows)
        p.history_records=[] if self.comparing else groups
        t=summarize(rows)
        heading=f"{len(groups)} {'run' if len(groups)==1 else 'runs'}   ·   {clock_text(t['session_seconds'])}"
        self.heading.setText('Median rates  ·  Same level  ·  5 min minimum' if self.comparing else heading)
        put(self.overview,[fmt(t['exp'],EXP,t['approximate_exp']),fmt(rate_for(t,EXP),EXP,t['approximate_exp']),
                           fmt(rate_for(t,MESO),MESO),fmt(t['mesos'],MESO),str(t['levels']),fmt(t['item_quantity'],ITEMS)])
        show_trends=bool(groups) and self.trends.isChecked() and not self.comparing
        if show_trends:
            points=[(i,rate_for(r,metric)) for i,r in enumerate(reversed(groups))]
            self.chart.set_series(points,rate_for(t,metric),COLORS[metric],UNITS[metric]+'/hr',
                'No measurements for this period',names=[stamp(r) for r in reversed(groups)],
                key=(metric,who,self.period.currentIndex()))
        self.chart.setVisible(show_trends)
        self.tip.setVisible(show_trends)
        self.trends.setVisible(not self.comparing)
        self.trends.setEnabled(bool(groups))
        self.sort.setVisible(self.comparing or show_trends)
        for i,(cap,fig) in enumerate(self.overview):
            cap.setVisible(not self.comparing and (i<3 or show_trends))
            fig.setVisible(not self.comparing and (i<3 or show_trends))
        self.icons={}
        p.table.setUpdatesEnabled(False)
        p.table.clearContents()
        values=self.map_rows if self.comparing else groups
        p.table.setRowCount(len(values))
        from .experience_ui import pickup_history_note
        for i,r in enumerate(values):
            if self.comparing:
                name=r.name
                subtitle=f"{r.character} · Lv. {r.level} · {r.count} {'runs' if r.count!=1 else 'run'} · {clock_text(r.seconds)}"
                exp=r.exp_minute*60
                cash=r.mesos_minute*60 if r.mesos_minute is not None else None
                tip=name+'\n'+subtitle
            else:
                name=r['map_name']
                level=f"Lv. {r['start_level']} · " if r['start_level'] else ''
                subtitle=f"{stamp(r)} · {level}{clock_text(elapsed(r))}"
                exp=rate_for(r,EXP if raw else PCT)
                cash=rate_for(r,MESO)
                tip='\n'.join(filter(None,(name,r['character'],r.get('notes'),r['reason'],pickup_history_note(r),
                                      'Map comparison · '+(excluded(r,raw) or 'Included'))))
            exp_text=fmt(exp,EXP if raw else PCT,not self.comparing and raw and r.get('approximate_exp'))
            price=fmt(cash,MESO)
            item=QTableWidgetItem(name)
            item.setToolTip(tip)
            item.setData(Qt.ItemDataRole.UserRole,(name.split(': ')[-1],subtitle,
                         exp_text+(' EXP/hr' if raw else '/hr'),price+'/hr' if cash is not None else '—'))
            url=self.icon_urls.get(name if self.comparing else r['parts'][0]['map_name'])
            if url and p.pickup_media:
                self.icons.setdefault(url,[]).append(i)
                item.setIcon(self.placeholder)
            p.table.setItem(i,0,item)
        p.table.setUpdatesEnabled(True)
        self.pages.display()
        self.empty.setText('No comparable maps for this period' if self.comparing else 'No saved runs for this period')
        self.empty.setVisible(not values)
        p.journal_button.setVisible(not self.comparing)
        p.export_button.setVisible(not self.comparing)
