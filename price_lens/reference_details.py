"""Owned, compact entry views. Background reports update only their own rows."""
from datetime import datetime, timezone
import json
import re
import time
from PySide6.QtCore import Qt,Signal,QTimer,QSignalBlocker
from shiboken6 import isValid
from PySide6.QtWidgets import QAbstractButton,QFrame,QGridLayout,QHBoxLayout,QPushButton,QSlider,QVBoxLayout,QWidget,QComboBox
from .motion import MotionLabel,RollingLabel,AnimatedTabs
from .reference_data import image_url,wiki_url
from .reference_drop_pack import NOTICE_METHODS
from .drop_evidence import describe, reports, COLORS
from .reference_media import ReferenceSprite
from .reference_skills import skill_ranks
from .reference_widgets import ReferenceList
from .reference_relations import quest_rewards,quest_start_items,item_quest_sources,item_crafting_sources,relationship
from .reference_maps import MapPreview
from .watchlist_ui import WatchButton
from .domain import Item,item_name_matches
from .price_widgets import ItemDetailTabs,PriceCard
from .market_lookup import market_lookup
from .listing_widgets import ITEM_TAB_STYLE,add_market_panels,sync_market_panels
from .smooth_scroll import SmoothScrollArea
from .widget_lifetime import retire_widget
from .item_overview import formatted,item_overview,ItemOverview

MONSTER_STATS={'PADamage':'Weapon attack','MADamage':'Magic attack','PDDamage':'Weapon defense','MDDamage':'Magic defense',
    'acc':'Accuracy','eva':'Avoidability','speed':'Speed','pushed':'Knockback damage'}
SKILL_STATS={'mpCon':('MP cost',''),'hpCon':('HP cost',''),'damage':('Damage','%'),'mad':('Magic attack',''),
    'mobCount':('Targets',''),'attackCount':('Hits per target',''),'time':('Duration',' s'),'cooltime':('Cooldown',' s'),
    'prop':('Chance','%'),'fixdamage':('Fixed damage','')}


def text(value='',size=12,color='#dce1e8',bold=False):
    label=MotionLabel(value);label.setWordWrap(True)
    label.setStyleSheet(f'font-size:{size}px;color:{color};font-weight:{600 if bold else 400};background:transparent')
    return label


def heading(layout,title):
    row=QHBoxLayout();row.setSpacing(9);caption=text(title,11,'#e2c69b',True);row.addWidget(caption)
    line=QFrame();line.setFixedHeight(1);line.setStyleSheet('background:#334154;border:0');row.addWidget(line,1);layout.addLayout(row)
    return caption


def stats(layout,values,*,columns=2,compact=False):
    if not values:return {}
    frame=QFrame();frame.setStyleSheet('background:transparent;border:0;' if compact else 'background:#222d3d;border:0;border-radius:8px;')
    grid=QGridLayout(frame);grid.setContentsMargins(*(0,3,0,3) if compact else (12,11,12,11));grid.setHorizontalSpacing(16);grid.setVerticalSpacing(10)
    fields={}
    for index,(key,caption,value) in enumerate(values):
        cell=QWidget();cell.setStyleSheet('background:transparent');column=(QHBoxLayout if compact else QVBoxLayout)(cell);column.setContentsMargins(0,0,0,0);column.setSpacing(5 if compact else 2)
        column.addWidget(text(caption,10,'#b3c2d5'));label=RollingLabel(formatted(value))
        label.setStyleSheet(f'font-size:{12 if compact else 18}px;font-weight:600;color:#e5eaf2;background:transparent')
        if compact:column.addStretch();label.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        column.addWidget(label);grid.addWidget(cell,index//columns,index%columns);fields[key]=label
    for index in range(columns):grid.setColumnStretch(index,1)
    layout.addWidget(frame);return fields


def page(*,scrolling=True):
    widget=QWidget();layout=QVBoxLayout(widget);layout.setContentsMargins(1,9,5,0);layout.setSpacing(10)
    if not scrolling:return widget,widget,layout
    scroll=SmoothScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);scroll.setWidget(widget)
    return scroll,widget,layout


def facts(layout,values):
    grid=QGridLayout();grid.setContentsMargins(2,0,2,0);grid.setHorizontalSpacing(10);grid.setVerticalSpacing(6)
    for index,(caption,value) in enumerate(values):
        grid.addWidget(text(caption,11,'#b1bfd1'),index,0)
        label=text(formatted(value),12,'#e6eaf1',True);label.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(label,index,1)
    grid.setColumnStretch(0,1);layout.addLayout(grid)



def shop_price_label(row):
    if row.get('price') is None:
        return 'Reported shop · price unknown'
    basis = 'Launch price' if 'launch' in (row.get('basis') or '').lower() else 'Saved price'
    return f"{basis} · {row['price']:,} mesos"


class EntryDetails(QFrame):
    media_changed=Signal()

    def __init__(self,panel,entry,row,*,summary=None):
        super().__init__();self.panel=panel;self.store=panel.store;self.media=panel.media;self.entry=entry;self.row=row
        self.lists=[];self.rank_slider=None;self.animation_url='';self.market_label=None;self.drop_list=None;self.source_list=None;self.drop_key=None
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(7)
        self.summary_card=None;self.sprite=None;self.map_preview=None;self.sources_activated=True
        if entry.kind=='items':
            initial=dict(item=self.item_identity(),row={'name':entry.name},quote=None,now=time.time(),ttl=panel.ttl,hovered=True)
            if summary is not None:initial.update(summary)
            initial.update(selected=True,context_name=row.get('sub_category') or ('Cash item' if row.get('cash') else entry.category))
            self.summary_card=PriceCard(watchlist=getattr(panel,'watchlist',None),**initial)
            layout.addWidget(self.summary_card)
            self.item_name=self.summary_card.fields['name'];self.watch_button=self.summary_card.watch_button
            self.market_label=self.summary_card.fields['market'];self.thumbnail=self.summary_card.thumbnail;self.header=self.summary_card.header;self.fields=self.summary_card.fields
            self.thumbnail.show();self.thumbnail.set_image(self.media.image(entry.icon))
        else:
            header=QFrame();header.setObjectName('referenceHeader');header.setStyleSheet('QFrame#referenceHeader{background:#202a38;border:0;border-radius:9px;}')
            head=QHBoxLayout(header);head.setContentsMargins(9,9,10,9);head.setSpacing(11)
            self.sprite=ReferenceSprite(self.media,header);head.addWidget(self.sprite,0,Qt.AlignmentFlag.AlignTop)
            names=QVBoxLayout();names.setContentsMargins(0,1,0,0);names.setSpacing(4)
            self.item_name=text(entry.name,16,'#edcf9f',True);self.item_name.setProperty('currencyIcon',False);names.addWidget(self.item_name)
            sub=row.get('sub_category') or entry.category
            names.addWidget(text(entry.job+' · '+entry.category if entry.kind=='skills' else row.get('region') or sub,11,'#b0bfd2'))
            self.animations=QComboBox();self.animations.setMaximumWidth(96);self.animations.setStyleSheet('font-size:10px;padding:3px 7px');self.animations.setAccessibleName('Monster animation')
            animations=row.get('animation_urls') or {};labels={'move':'Move','stand':'Idle','attack1':'Attack','hit1':'Hit','die1':'Defeated','jump':'Jump'}
            if entry.kind=='monsters':
                for action in ('move','stand',*[k for k in animations if k not in ('move','stand')]):
                    url=image_url(animations.get(action))
                    if url:self.animations.addItem(labels.get(action,action.replace('1','').capitalize()),url)
            self.animations.setVisible(self.animations.count()>1)
            if self.animations.count()>1:names.addWidget(self.animations,0,Qt.AlignmentFlag.AlignLeft)
            names.addStretch();head.addLayout(names,1)
            self.watch_button=WatchButton(header)
            if hasattr(panel,'watchlist'):self.watch_button.bind(panel.watchlist)
            self.watch_button.set_item(panel.catalog_item(entry) if entry.kind=='items' else None);head.addWidget(self.watch_button,0,Qt.AlignmentFlag.AlignTop)
            layout.addWidget(header);self.animation_url=self.animations.currentData() or '';self.sprite.set_source(entry.icon,self.animation_url)
            self.animations.currentIndexChanged.connect(self.change_animation)
        if entry.kind=='maps':
            self.map_preview=MapPreview(self.media,row);self.map_preview.chosen.connect(lambda mid:self.panel.open(('monsters',mid)))
            self.map_preview.spawns_button.setChecked(False)
            self.map_preview.map_chosen.connect(lambda mid:self.panel.open(('maps',mid)))
            self.map_destinations={}
            for point in row.get('portals',[]):
                identity=point.get('dest_map_id')
                if type(identity) is not int or identity in self.map_destinations:continue
                record=relationship(self.store,'maps',identity)
                if record and record['target']:self.map_destinations[identity]=record
            layout.addWidget(self.map_preview)
        self.tabs=ItemDetailTabs() if entry.kind=='items' else AnimatedTabs()
        self.tabs.animation.setDuration(220)
        if self.summary_card:self.summary_card.set_panel(self.tabs);layout.addStretch()
        else:layout.addWidget(self.tabs,1)
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.setStyleSheet('QTabWidget::pane{border:0;background:transparent;} QTabWidget::tab-bar{alignment:center;} QTabBar::tab{padding:6px 9px;margin:0 3px 2px 0;} QScrollArea,QScrollArea>QWidget>QWidget{background:transparent;}')
        if self.summary_card:
            self.tabs.setStyleSheet(ITEM_TAB_STYLE)
        overview,self.overview,body=page(scrolling=entry.kind!='items');self.tabs.addTab(overview,'Overview')
        if entry.kind=='items':body.setContentsMargins(5,7,5,0);body.setSpacing(9)
        if entry.kind=='items':self.item(body)
        elif entry.kind=='monsters':self.monster(body)
        elif entry.kind=='skills':self.skill(body)
        elif entry.kind=='quests':self.quest(body)
        elif entry.kind=='maps':self.map(body)
        elif entry.kind=='npcs':self.npc(body)
        self.market_panels=()
        if entry.kind=='items':
            self.add_market_pages()
            self.tabs.currentChanged.connect(lambda *_:sync_market_panels(self))
        body.addStretch()
        self.tabs.tabBar().setVisible(self.tabs.count()>1)
        self.tabs.currentChanged.connect(self.tab_changed)
        if entry.kind=='items':self.tabs.tabBarClicked.connect(self.tab_changed)
        self.refresh_drops()
        if summary is None:self.update_market()
        self.refresh_followups()
        if isinstance(self.tabs,ItemDetailTabs):self.tabs.fit_page()

    def add_market_pages(self):
        panel = self.panel
        add_market_panels(self, self.item_identity(), getattr(panel,'market',None), panel.source_requested.emit,
                          lambda:getattr(panel,'listing_active',getattr(panel,'active',True)))

    def rebind_item(self,entry,entry_row,*,automatic=False,**data):
        """Reuse the summary shell, replacing all item-specific page ownership."""
        if self.entry.kind!='items' or entry.kind!='items' or self.summary_card is None:return False
        identity=data.get('item')
        if not isinstance(identity,Item) or identity.game_id!=entry.id or not item_name_matches(identity,entry.name):return False
        previous=self.state() if self.entry.id==entry.id else None
        same_pages=bool(self.row.get('cash'))==bool(entry_row.get('cash'))
        if previous is None:
            for button in self.findChildren(QAbstractButton):button.setDown(False)
        quiet=self.property('suppressMotion');self.setProperty('suppressMotion',True);self.rebinding=True
        try:
            for market_page in self.market_panels:market_page.set_active(False)
            self.tabs.finish_slide();self.tabs.finish_height();self.tabs.measure.stop()
            self.entry=entry;self.row=entry_row;self.drop_key=None;self.sources_activated=False
            if same_pages:
                self.overview_content.set_model(item_overview(entry.name,entry_row))
                self.update_source_evidence();self.source_list.populate([])
                item = self.item_identity()
                for market_page in self.market_panels:market_page.set_item(item)
                self.tabs.setCurrentIndex(0)
            else:
                pages=[self.tabs.widget(index) for index in range(self.tabs.count())]
                self.lists=[];self.source_list=self.drop_list=None;self.market_panels=()
                with QSignalBlocker(self.tabs),QSignalBlocker(self.tabs.tabBar()):
                    while self.tabs.count():self.tabs.removeTab(0)
                    for widget in pages:retire_widget(self,widget)
                    overview,self.overview,body=page(scrolling=False)
                    body.setContentsMargins(5,7,5,0);body.setSpacing(9)
                    self.tabs.addTab(overview,'Overview');self.item(body);body.addStretch()
                    self.add_market_pages()
                    self.tabs.tabBar().setVisible(self.tabs.count()>1)
                    self.tabs.setCurrentIndex(0);self.tabs.stack.setCurrentIndex(0)
                self.tabs.previous_page=self.tabs.currentWidget();self.tabs.previous_index=0;self.tabs.scroll=0.
            self.tabs.target_height=None
            self.update_data(**data);self.thumbnail.set_image(self.media.image(entry.icon))
            self.refresh_drops();self.sources_activated=not automatic
            self.tabs.fit_page()
            if previous:self.restore(previous)
            for market_page in self.market_panels:market_page.set_active(True)
        finally:self.rebinding=False;self.setProperty('suppressMotion',quiet)
        self.media_changed.emit()
        return True

    def add_list(self,layout,*,drop_tiles=False):
        listing=ReferenceList(self.media,drop_tiles=drop_tiles);listing.chosen.connect(self.navigate);listing.viewport_changed.connect(self.media_changed.emit)
        layout.addWidget(listing,1);self.lists.append(listing);return listing

    def navigate(self,key):
        if not isinstance(key,(tuple,list)) or len(key)!=2:return
        if key[0]=='source-url':self.panel.source_requested.emit(key[1])
        else:self.panel.open(tuple(key))

    def source_selected(self):
        return self.entry.kind!='items' or self.tabs.currentWidget() is self.sources

    def source_entry(self):
        if getattr(self,'rebinding',False):return None
        if self.entry.kind!='items':return self.entry
        if self.row.get('cash'):return None
        return self.entry if self.source_selected() and self.sources_activated else None

    def tab_changed(self,*_):
        if self.source_selected():
            self.sources_activated=True;self.refresh_drops()
        self.media_changed.emit()

    def item(self,layout):
        row=self.row;cash=bool(row.get('cash'))
        self.overview_content=ItemOverview(item_overview(self.entry.name,row),layout.parentWidget());layout.addWidget(self.overview_content)
        if cash:
            self.sources=self.overview;source_body=layout;self.tabs.setTabText(0,'Sources');heading(source_body,'Sources')
        else:
            source_scroll,self.sources,source_body=page(scrolling=False);self.tabs.addTab(source_scroll,'Sources')
        self.source_evidence=text('',10,'#aab8ca');source_body.addWidget(self.source_evidence);self.update_source_evidence()
        self.source_list=self.add_list(source_body)
        if not cash:self.drop_list=self.source_list
        self.drop_note=text('',11,'#a1afc2');source_body.addWidget(self.drop_note)
        self.report_button=self.report_link(source_body)

    def update_source_evidence(self,crafting=False):
        repeated={'Quest','Monster drop'}
        if crafting:repeated.update(('Crafting','Scroll crafting with catalyst'))
        labels=[]
        for record in self.store.evidence('items',self.entry.id)[:3]:
            if record.get('source')=='market':continue
            labels.extend(part.strip() for part in record.get('label','').split('/') if part.strip() not in repeated)
        value=' · '.join(dict.fromkeys(labels));self.source_evidence.setText(value);self.source_evidence.setVisible(bool(value))

    def npc(self,layout):
        rows=self.store.shop_inventory(self.entry.id);locations=[];items=[]
        for row in rows:
            location=relationship(self.store,'maps',row.get('map_id'),'Shop location')
            if location and location not in locations:locations.append(location)
            item=relationship(self.store,'items',row['item_id'],shop_price_label(row))
            if item:items.append(item)
        if locations:heading(layout,'Location');self.add_list(layout).populate(locations)
        heading(layout,'Shop inventory');self.add_list(layout).populate(items)

    def monster(self,layout):
        row=self.row
        stats(layout,[(key,caption,row[key]) for key,caption in (('level','Level'),('hp','HP'),('exp','EXP')) if key in row],columns=3)
        traits=[]
        if row.get('is_boss'):traits.append('Boss')
        if row.get('undead'):traits.append('Undead')
        traits.extend(f'{element}: {status.lower()}' for element,status in (row.get('elements') or {}).items())
        if traits:layout.addWidget(text(' · '.join(traits),11,'#b5c4d5'))
        values=[(key,caption,row['stats'][key]) for key,caption in MONSTER_STATS.items() if key in (row.get('stats') or {})]
        if 'mp' in row:values.insert(0,('mp','MP',row['mp']))
        if values:heading(layout,'Combat');stats(layout,values,compact=True)
        locations_scroll,self.locations,places=page();self.tabs.addTab(locations_scroll,'Locations')
        listing=self.add_list(places);rows=[]
        for place in self.store.locations(self.entry.id):
            detail=place.get('street_name') or place.get('region','')
            if place.get('count') is not None:detail+=f" · {place['count']} spawn points"
            rows.append(dict(key=('map',place['id']),target=('maps',place['id']) if self.store.available('maps',place['id']) else None,
                name=place['name'],subtitle=detail,icon=image_url(place.get('map_mark_url'))))
        listing.populate(rows)
        if not rows:places.addWidget(text('No verified location recorded.',11,'#a1afc2'))
        drop_scroll,self.drops,drops=page();self.tabs.addTab(drop_scroll,'Drops')
        self.drop_list=self.add_list(drops,drop_tiles=True);self.drop_note=text('',11,'#a1afc2');drops.addWidget(self.drop_note);self.report_button=self.report_link(drops)

    def quest(self,layout):
        row=self.row;npc=self.store.entry('npcs',row.get('npc_id'))
        values=[('Level',f"{row.get('level_min',0)}+")]
        if npc:values.append(('Quest giver',npc[0].name))
        if row.get('repeat'):values.append(('Repeat',row['repeat'].capitalize()))
        facts(layout,values)
        description=(row.get('description') or '').replace('\\n','\n').split('\n')[0]
        if description:layout.addWidget(text(description,12,'#bac5d5'))
        maps=[]
        if npc:
            for identity in npc[1].get('maps',[]):
                record=relationship(self.store,'maps',identity,'Quest giver location')
                if record and record['target']:maps.append(record)
        self.followup_section=QWidget();following_layout=QVBoxLayout(self.followup_section);following_layout.setContentsMargins(0,0,0,0);following_layout.setSpacing(7)
        self.previous_heading=text('Previous quest',11,'#e2c69b',True)
        following_layout.addWidget(self.previous_heading)
        self.previous_list=self.add_list(following_layout)
        self.chain_current=text('●  '+self.entry.name,12,'#edcf9f',True)
        following_layout.addWidget(self.chain_current)
        self.followup_heading=text('Next quest',11,'#e2c69b',True)
        following_layout.addWidget(self.followup_heading)
        self.followup_list=self.add_list(following_layout)
        layout.addWidget(self.followup_section)
        self.followup_section.hide()
        if maps:
            heading(layout,'Location')
            locations=self.add_list(layout)
            locations.populate(maps)
            locations.setFixedHeight(min(len(maps),3)*60)
        requirements,_,body=page();self.tabs.addTab(requirements,'Requirements');records=[];other=[]
        for index,requirement in enumerate(row.get('requirements',[])):
            kind={'mob':'monsters','item':'items','quest':'quests','skill':'skills'}.get(requirement.get('type'))
            if kind:
                quantity=requirement.get('count');caption=f"×{quantity:,}" if type(quantity) is int else 'Completed' if kind=='quests' else 'Rank '+str(requirement.get('level','—'))
                record=relationship(self.store,kind,requirement.get('id'),caption,key=('requirement',index))
                if record:
                    if type(quantity) is int:
                        record['trailing']=f'×{quantity:,}';record['subtitle']='Defeat' if kind=='monsters' else 'Collect' if kind=='items' else 'Completed' if kind=='quests' else 'Required'
                    records.append(record)
            elif requirement.get('type')=='citizenship':other.append((requirement.get('town','Citizenship'),'Grade '+str(requirement.get('grade','—'))))
        if records:self.add_list(body).populate(records)
        if other:facts(body,other)
        if not records and not other:body.addWidget(text('No additional requirements.',11,'#a6b4c7'))
        rewards,_,body=page();self.tabs.addTab(rewards,'Rewards');records=[];numbers=[]
        for reward in (*quest_start_items(row), *quest_rewards(row)):
            kind=reward.get('type')
            if kind in ('money','exp'):
                value=reward.get('value')
                if type(value) in (int,float):numbers.append(('EXP' if kind=='exp' else 'mesos',f'{value:,.0f}'))
            elif kind=='item':
                quantity=reward.get('count',1);caption=f"×{quantity:,} · "+reward['caption'] if type(quantity) is int else reward['caption']
                record=relationship(self.store,'items',reward.get('id'),caption,key=reward['key'])
                if record:
                    if type(quantity) is int:record['trailing']=f'×{quantity:,}';record['subtitle']=reward['caption']
                    records.append(record)
        if numbers:
            totals=QHBoxLayout();totals.setContentsMargins(1,3,1,6);totals.setSpacing(18)
            for caption,value in numbers:totals.addWidget(text(value+' '+caption,16,'#ead1a8',True))
            totals.addStretch();body.addLayout(totals)
        if records:self.add_list(body).populate(records)
        evidence=self.store.evidence('quests',self.entry.id)
        url=next((proof['url'] for proof in evidence if proof.get('url','').startswith('https://')),
                 'https://osmsdataexplorer.com/data/api/v1/quests.json')
        source=QPushButton('Quest source ↗');source.setObjectName('quiet');source.clicked.connect(lambda:self.panel.source_requested.emit(url))
        layout.addWidget(source,0,Qt.AlignmentFlag.AlignLeft)

    def map(self,layout):
        self.tabs.setTabText(0,'Monsters');records=[]
        for entry,count in self.store.map_monsters(self.entry.id):
            records.append(dict(key=entry.key,target=entry.key,name=entry.name,subtitle=f'Lv. {entry.level} · {count} spawn '+('point' if count==1 else 'points'),icon=entry.icon))
        if records:self.add_list(layout).populate(records)
        else:layout.addWidget(text('No released monster spawns recorded.',11,'#a6b4c7'))
        links,_,body=page();self.tabs.addTab(links,'Connections');records=[]
        for identity in dict.fromkeys(self.row.get('exits',[])):
            if identity==self.entry.id:continue
            record=relationship(self.store,'maps',identity,'Connected map')
            if record and record['target']:records.append(record)
        if records:self.add_list(body).populate(records)
        else:body.addWidget(text('No verified connections recorded.',11,'#a6b4c7'))

    def refresh_followups(self):
        if self.entry.kind!='quests':return
        followups=[]
        for entry,following in self.store.quest_followups(self.entry.id):
            caption='Next in chain' if self.row.get('chain') and self.row.get('chain')==following.get('chain') else 'Follow-up quest'
            if entry.level is not None:caption+=f' · Lv. {entry.level}+'
            followups.append(dict(key=entry.key,target=entry.key,name=entry.name,subtitle=caption,icon=entry.icon))
        previous=[dict(key=e.key,target=e.key,name=e.name,icon=e.icon,subtitle='Previous step')
                  for e in self.store.quest_predecessors(self.entry.id)]
        if self.followup_list.records==followups and self.previous_list.records==previous:return
        self.previous_heading.setText('↑  Previous quest' if len(previous)==1 else '↑  Previous quests')
        self.followup_heading.setText('↓  Next quest' if len(followups)==1 else '↓  Follow-up quests')
        for records,listing,title in ((previous,self.previous_list,self.previous_heading),
                                     (followups,self.followup_list,self.followup_heading)):
            listing.populate(records)
            listing.setFixedHeight(min(len(records),3)*60)
            listing.setVisible(bool(records))
            title.setVisible(bool(records))
        self.followup_section.setVisible(bool(previous or followups))
        self.media_changed.emit()

    def skill(self,layout):
        row=self.row;description=re.sub(r'^\[Master Level:\s*\d+\]\s*','',row.get('description') or '')
        levels,descriptions,notes=skill_ranks(row)
        if levels:
            ranks={level['level']:level for level in levels};maximum=max(ranks)
            controls=QWidget();controls.setStyleSheet('background:#222d3d;border-radius:8px');bar=QHBoxLayout(controls);bar.setContentsMargins(10,9,10,9)
            rank=text(f'Rank {maximum} / {maximum}',12,'#edc68a',True);rank.setMinimumWidth(94)
            self.rank_slider=QSlider(Qt.Orientation.Horizontal);self.rank_slider.setRange(min(ranks),maximum);self.rank_slider.setValue(maximum)
            self.rank_slider.setAccessibleName('Skill rank');self.rank_slider.setObjectName('referenceRank')
            self.rank_slider.setStyleSheet('QSlider::groove:horizontal{height:5px;background:#354257;border-radius:2px;} QSlider::sub-page:horizontal{background:#c9ab78;border-radius:2px;} QSlider::handle:horizontal{width:13px;height:13px;margin:-5px 0;background:#edc68a;border:1px solid #b79761;border-radius:6px;}')
            bar.addWidget(rank);bar.addWidget(self.rank_slider,1);layout.addWidget(controls)
            initial=ranks[maximum];per_level=text(descriptions[maximum-1] if len(descriptions)>=maximum else '',12,'#c8d3e2');layout.addWidget(per_level)
            fields=stats(layout,[(key,caption,formatted(initial[key])+unit if key in initial else '—') for key,(caption,unit) in SKILL_STATS.items() if any(key in level for level in levels)])
            def update(value):
                level=ranks.get(value,{})
                rank.setText(f'Rank {value} / {maximum}');per_level.setText(descriptions[value-1] if len(descriptions)>=value else '')
                per_level.setToolTip(notes.get(value,''))
                for key,label in fields.items():
                    label.setText(formatted(level[key])+SKILL_STATS[key][1] if key in level else '—');label.setToolTip(notes.get(value,''))
            self.rank_slider.valueChanged.connect(update)
            per_level.setToolTip(notes.get(maximum,''))
            for label in fields.values():label.setToolTip(notes.get(maximum,''))
        if description:layout.addWidget(text(description,12,'#b9c7da'))
        if row.get('passive'):layout.addWidget(text('Passive skill',11,'#b3c2d5'))
        required=[]
        for item in row.get('required_skills') or []:
            target=self.store.entry('skills',item.get('skill_id'))
            if target:required.append(dict(key=target[0].key,target=target[0].key,name=target[0].name,subtitle=f"Rank {item.get('level','—')}",icon=target[0].icon))
        if required:
            heading(layout,'Prerequisites');listing=self.add_list(layout);listing.setMaximumHeight(min(170,len(required)*62));listing.populate(required)

    def report_link(self,layout):
        button=QPushButton('Source reports ↗');button.setObjectName('quiet');button.hide()
        layout.addWidget(button,0,Qt.AlignmentFlag.AlignLeft);button.clicked.connect(self.open_reports);return button

    def open_reports(self):
        rows=self.store.drops_for(self.entry.kind,self.entry.id)
        if not rows and self.entry.kind=='items':
            rows=[row for row in self.store.sources_for(self.entry.id) if row.get('source')=='drop-pack']
        if not rows:return
        row=next((r for group in rows for r in reports(group) if r.get('source') in ('drop-pack','local-note')),rows[0])
        url=row.get('source_url')
        if row.get('source')=='wiki':
            url=wiki_url(row.get('page') if self.entry.kind=='monsters' else row.get('item_page') or self.entry.name)
        if url:self.panel.source_requested.emit(url)

    def notice_source(self,row,today):
        linked=row.get('target')
        target=None
        if linked:
            record=self.store.entry(linked['kind'],linked['id'])
            if record and record[0].name==linked['name'] and self.store.available(*record[0].key):target=record[0]
        end=row.get('event_ends_on')
        caption=NOTICE_METHODS[row['method']]
        if end and end<today:caption='Past '+caption.lower()
        return dict(key=('source','notice',row['id']),target=target.key if target else ('source-url',row['source_url']),
            name=row['name'],subtitle=caption,detail=row.get('context',''),icon=target.icon if target else '',
            tip='\n'.join(filter(None,(row['source_name'],row.get('context'),row['source_url']))))

    def refresh_drops(self):
        if self.entry.kind=='items' and not self.source_selected():return
        listing=self.source_list if self.entry.kind=='items' else self.drop_list
        if listing is None:return
        rows=[] if self.row.get('cash') else self.store.drops_for(self.entry.kind,self.entry.id)
        quests=item_quest_sources(self.store,self.entry.id) if self.entry.kind=='items' else []
        sources=self.store.sources_for(self.entry.id) if self.entry.kind=='items' else []
        crafts=item_crafting_sources(self.store,self.entry,self.row) if self.entry.kind=='items' else []
        kind,field=('monsters','monster_id') if self.entry.kind=='items' else ('items','item_id')
        targets=self.store.entries(kind,(row[field] for row in rows if row[field] is not None),released=True)
        places={}
        if kind=='monsters':
            maps=self.store.entries('maps',(spawn['map_id'] for _,body in targets.values() for spawn in body.get('spawns',[])),released=True)
            for identity,(_,body) in targets.items():
                spawns=[(spawn.get('count',0),maps[spawn['map_id']][0].name) for spawn in body.get('spawns',[]) if spawn['map_id'] in maps]
                if spawns:places[identity]=min(spawns,key=lambda place:(-place[0],place[1]))
        today=datetime.now(timezone.utc).date().isoformat()
        fingerprint=json.dumps([rows,quests,sources,crafts,places,
            today if any(r.get('event_ends_on') for r in (*rows,*sources)) else None],sort_keys=True)
        if fingerprint==self.drop_key:return
        self.drop_key=fingerprint;records=[]
        if self.entry.kind=='items':self.update_source_evidence(crafting=bool(crafts))
        for row in sources:
            if row['kind']=='notice':
                records.append(self.notice_source(row,today));continue
            kind='npcs' if row['kind']=='npc' else 'items';source=self.store.entry(kind,row['id'])
            if source is None:continue
            if row['kind']=='npc':detail=shop_price_label(row)
            elif row.get('evidence')=='official':detail='Reward box · official notice'
            else:detail='Reward box · player reported'
            records.append(dict(key=('source',row['kind'],row['id']),target=source[0].key if self.store.available(*source[0].key) else None,
                name=source[0].name,subtitle=detail,icon=source[0].icon,
                tip='\n'.join(filter(None,(row.get('map_name'),row.get('source_name'),row.get('basis'),row.get('source_url'))))))
        records+=crafts
        for row in rows:
            identity=row[field];target=targets.get(identity)
            if identity is not None and target is None:continue
            name=target[0].name if target else 'Currency' if row['category']=='meso' else 'No item or currency'
            details=[]
            if row.get('minimum') is not None:
                low,high=row['minimum'],row.get('maximum');details.append(str(low) if high in (None,low) else f'{low}–{high}')
            grade,rate,provenance=describe(row,today)
            details.append(rate)
            if row.get('observed') is not None and row.get('kills'):
                details.append(f"{row['observed']:,} / {row['kills']:,} kills")
            if row.get('quest'):details.append('Quest drop')
            tip=[provenance]
            mapping=''
            if identity in places:
                count,location=places[identity]
                level=target[0].level
                mapping=(f'Lv. {level} · ' if level is not None else '')+location
                tip.append(mapping+(f' · {count:,} spawn points' if count else ''))
            records.append(dict(key=(row['monster_id'],row['item_id'],row['category']),target=target[0].key if target else None,
                name=name,subtitle=' · '.join(details),detail=mapping,rate=rate,grade=grade,grade_color=COLORS[grade],
                icon=target[0].icon if target else ':meso' if row['category']=='meso' else '',tip='\n'.join(tip)))
        records+=quests
        listing.populate(records)
        self.report_button.setVisible(not self.row.get('cash') and
            (bool(rows) or any(row.get('source')=='drop-pack' for row in sources)))
        if self.entry.kind=='items':note='No acquisition sources saved for this item.'
        elif self.row.get('invincible') is True:note='Invulnerable monster.'
        else:note='No drop reports saved for this monster.'
        self.drop_note.setText(note)
        self.drop_note.setVisible(not records and not self.row.get('cash'));self.media_changed.emit()

    def item_identity(self):
        item=self.panel.catalog_item(self.entry)
        return item or Item(self.entry.id,self.entry.name,self.row.get('category')=='Equipment' or 1000000<=self.entry.id<2000000,
            self.entry.id//10000 in (207,233),cash=bool(self.row.get('cash')),gender=self.row.get('gender'),sub_category=self.row.get('sub_category'))

    def update_data(self,**data):
        # PriceSearch owns selection changes; quote updates reuse this summary.
        if self.summary_card:
            data['selected']=True;data['context_name']=self.row.get('sub_category') or ('Cash item' if self.row.get('cash') else self.entry.category)
            self.summary_card.update_data(**data)

    @property
    def data(self):return self.summary_card.data if self.summary_card else {}

    def update_market(self):
        if self.summary_card is None:return
        item=self.item_identity();market=self.panel.market
        result=market_lookup(market,item)
        state=market.state_for() if market and hasattr(market,'state_for') else ''
        self.update_data(item=item,row={'name':item.name},quote=result.quote,now=time.time(),ttl=self.panel.ttl,hovered=True,
                         lookup_state=state,lookup_reason=result.reason,open_source=self.panel.source_requested.emit)

    def change_animation(self):
        self.animation_url=self.animations.currentData() or '';self.sprite.set_source(self.entry.icon,self.animation_url);self.media_changed.emit()

    def visible_urls(self):
        urls=[self.entry.icon,self.animation_url]
        if self.map_preview:urls.append(self.row.get('minimap_url',''))
        for listing in self.lists:
            if self.entry.kind=='items' and not self.source_selected():continue
            if listing.isVisible():urls+=listing.nearby_urls()
        return urls

    def image_ready(self,url):
        if self.summary_card and url==self.entry.icon:
            image=self.media.image(url)
            if not image.isNull():self.thumbnail.set_image(image,animate=True)
        if self.map_preview:self.map_preview.clamp_pan();self.map_preview.redraw()
        for listing in self.lists:listing.image_ready(url)

    def set_active(self,active):
        if self.sprite:self.sprite.active=active;self.sprite.sync()
        for market_page in self.market_panels:market_page.set_active(active)

    def sync_motion(self):
        if self.sprite:self.sprite.sync()

    def pause(self):self.set_active(False)

    def state(self):
        return {'tab':self.tabs.currentIndex(),'scrolls':[self.tabs.widget(i).verticalScrollBar().value() if hasattr(self.tabs.widget(i),'verticalScrollBar') else 0 for i in range(self.tabs.count())],
                'lists':[listing.verticalScrollBar().value() for listing in self.lists], 'rank':self.rank_slider.value() if self.rank_slider else None,
                'map_view':self.map_preview.view_state() if self.map_preview else None}

    def restore(self,state):
        self.tabs.setCurrentIndex(min(state.get('tab',0),self.tabs.count()-1))
        if self.map_preview:self.map_preview.restore_view(state.get('map_view'))
        if self.rank_slider and state.get('rank'):self.rank_slider.setValue(state['rank'])
        for index,value in enumerate(state.get('scrolls',[])[:self.tabs.count()]):
            page=self.tabs.widget(index)
            if hasattr(page,'verticalScrollBar'):page.verticalScrollBar().setValue(value)
        def restore_lists():
            for listing,value in zip(self.lists,state.get('lists',[])):
                if isValid(listing):listing.verticalScrollBar().setValue(value)
        QTimer.singleShot(0,restore_lists)
