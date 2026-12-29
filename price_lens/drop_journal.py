"""Local, derived pickup history. A map observation never creates a drop report."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
import json

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QSortFilterProxyModel
from PySide6.QtWidgets import (QWidget, QHeaderView, QLabel, QLineEdit, QTableView,
                               QVBoxLayout, QAbstractItemView)

from .background_job import LatestJob
from .mesos import ITEM_CATEGORIES, ItemReceipt, PickupTracker


@dataclass(frozen=True)
class JournalRow:
    name: str
    map_name: str
    quantity: int
    runs: int
    last: float
    candidate: str


def reference_index(store):
    # Preserve ambiguity even when only one of several spawns is released.
    maps=defaultdict(list)
    names=defaultdict(list)
    monsters={}
    if store is None:
        return maps,names,monsters
    with store.connect() as db:
        db.execute('BEGIN')
        for kind,identity,name,body in db.execute("""
            SELECT kind,id,name,body FROM entities e WHERE kind IN ('items','monsters','maps')
            AND EXISTS(SELECT 1 FROM release_evidence r WHERE r.kind=e.kind AND r.id=e.id AND r.name=e.name)
        """):
            if kind=='items':
                group=identity//1_000_000
                if 1<=group<=4 and not json.loads(body).get('cash'):
                    names[ITEM_CATEGORIES[group-1],name].append(identity)
            elif kind=='monsters':
                if not json.loads(body).get('invincible'):
                    monsters[identity]=name
            else:
                data=json.loads(body)
                if data.get('region')=='Dev':continue
                mobs={r.get('mob_id') for r in data.get('mobs',[])}
                for label in {name, f"{data.get('street_name')}: {name}" if data.get('street_name') else name}:
                    maps[label].append(mobs)
    return maps,names,monsters


def journal_rows(history, store, guard=lambda:None):
    maps,names,monsters=reference_index(store)
    totals={}
    for run in history.rows():
        guard()
        if run.get('meso_basis')!='pickups' or not isinstance(run.get('items_picked_up'),list):continue
        location=run.get('map_name') or 'Unlabelled map'
        seen=set()
        for raw in run['items_picked_up'][:PickupTracker.MAX_ITEM_TYPES]:
            receipt=ItemReceipt.parse(raw)
            if not receipt:continue
            key=receipt.name,receipt.category,location
            value=totals.setdefault(key,[0,0,run['started']])
            value[0]+=receipt.quantity
            if key not in seen:
                value[1]+=1
                seen.add(key)
    rows=[]
    reported={}
    for (name,category,location),(quantity,runs,last) in totals.items():
        matches=maps.get(location,())
        if len(names.get((category,name),()))!=1:
            candidate='Item unverified'
        elif len(matches)!=1 or not matches[0]:
            candidate='Map unverified'
        elif len(matches[0])>1:
            # Cross-reference recorded items only against existing evidence.
            # A listed source doesn't identify who dropped this particular item.
            item_id=names[category,name][0]
            if item_id not in reported:
                guard()
                reported[item_id]={r['monster_id'] for r in store.drops_for('items',item_id)
                                   if not r.get('disputed') and not r.get('event_ends_on')}
            listed=sorted({monsters[m] for m in matches[0] & reported[item_id] if m in monsters})
            candidate='Mixed spawns' if not listed else 'Listed · '+', '.join(listed)
        else:
            mob=monsters.get(next(iter(matches[0])))
            candidate='Possible · '+mob if mob else 'Spawn unverified'
        rows.append(JournalRow(name,location,quantity,runs,last,candidate))
    return rows


class JournalModel(QAbstractTableModel):
    headers=('Pickup','Map','Units','Runs','Last seen','Possible source')
    def __init__(self,parent):
        super().__init__(parent)
        self.rows=[]

    def replace(self,rows):
        self.beginResetModel()
        self.rows=rows
        self.endResetModel()

    def rowCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self,parent=QModelIndex()):
        return len(self.headers)

    def headerData(self,section,orientation,role=Qt.ItemDataRole.DisplayRole):
        if orientation==Qt.Orientation.Horizontal and role==Qt.ItemDataRole.DisplayRole:
            return self.headers[section]

    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role not in (Qt.ItemDataRole.DisplayRole,Qt.ItemDataRole.ToolTipRole,
                                               Qt.ItemDataRole.UserRole):return None
        row=self.rows[index.row()]
        value=(row.name,row.map_name,row.quantity,row.runs,row.last,row.candidate)[index.column()]
        if role==Qt.ItemDataRole.ToolTipRole:
            when=datetime.fromtimestamp(row.last).strftime('%b %d, %Y')
            return f'{row.name} · {row.map_name}\n{row.runs} runs · {when}\n{row.candidate}'
        if role==Qt.ItemDataRole.UserRole:return value
        if index.column()==4:return datetime.fromtimestamp(value).strftime('%b %d, %Y')
        return f'{value:,}' if type(value) is int else value


class DropJournal(QWidget):
    def __init__(self,parent):
        super().__init__(parent)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        help_text=QLabel('Hover a pickup for dates, run counts and possible sources.')
        help_text.setToolTip('Possible means a single spawn. Listed means a known source on a mixed map. '
                             'Neither confirms which monster dropped the item.')
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        self.query=QLineEdit()
        self.query.setPlaceholderText('Filter by pickup, map or monster')
        self.query.setClearButtonEnabled(True)
        layout.addWidget(self.query)
        self.model=JournalModel(self)
        self.proxy=QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model)
        self.proxy.setFilterKeyColumn(-1)
        self.proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy.setSortRole(Qt.ItemDataRole.UserRole)
        self.query.textChanged.connect(self.proxy.setFilterFixedString)
        self.table=QTableView()
        self.table.setModel(self.proxy)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet('QTableView{background:#1c2532;alternate-background-color:#202b3a;'
                                 'color:#dce4ef;border:1px solid #354255;border-radius:7px;'
                                 'selection-background-color:#39475c;}')
        self.table.verticalHeader().hide()
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(4,Qt.SortOrder.DescendingOrder)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for i,width in enumerate((155,180,58,56,108,163)):self.table.setColumnWidth(i,width)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table,1)
        self.note=QLabel()
        layout.addWidget(self.note)
        self.job=LatestJob('lupin-drop-journal',self)
        self.job.completed.connect(self.show_rows)
        from .training_inline import InlineRows
        for col in (3,4,5):self.table.hideColumn(col)
        self.table.horizontalHeader().setStretchLastSection(False)
        for col in (0,1):self.table.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeMode.Stretch)
        self.pages=InlineRows(self.table,layout)
        self.query.textChanged.connect(lambda *_:self.pages.display())

    def present(self,history,store):
        self.note.setText('Reading saved pickups…')
        self.model.replace([])
        self.query.clear()
        self.job.submit(lambda token:journal_rows(history,store,token.check))
        self.show()

    def show_rows(self,result):
        rows=result.value or []
        self.model.replace(rows)
        self.pages.display()
        from .training_inline import scroll_to
        from PySide6.QtCore import QTimer
        if self.isVisible():QTimer.singleShot(25,self,lambda:scroll_to(self))
        self.note.setText('Could not read saved pickups.' if result.error else
                          f'{sum(r.quantity for r in rows):,} items picked up · {len(rows):,} item and map pairs'
                          if rows else 'Save a training run with item pickups to see them here.')
