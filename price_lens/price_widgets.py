"""Persistent price cards: update fields in place instead of rebuilding on every quote."""
from PySide6.QtCore import QEvent,Qt,QTimer,Signal,QVariantAnimation,QEasingCurve,QSize,QRect
from PySide6.QtWidgets import QFrame,QHBoxLayout,QPushButton,QVBoxLayout,QWidget,QSizePolicy

from . import price_row as style_row
from .domain import WORLD,age_text,compare
from .motion import AnimatedTabs,RollingLabel,visibility,enabled
from .ui_components import COLORS,mesos,text_label
from .thumbnails import ItemImage
from .watchlist_ui import WatchButton
from .card_summary_motion import SummarySurface


LOOKUP_MESSAGES={'no-sales':'No observed sales','variant-mismatch':'Item variant unverified',
                 'unit-mismatch':'Price units unverified','identity-mismatch':'Market reference unverified'}


class ItemDetailTabs(AnimatedTabs):
    """Owned tab geometry: stable destination pages inside an animated card."""
    height_changed=Signal()
    slide_finished=Signal()
    def __init__(self,parent=None):
        super().__init__(parent);self.setObjectName('itemDetailTabs')
        self.animation.setDuration(220)
        self.measure=QTimer(self);self.measure.setSingleShot(True);self.measure.setInterval(0)
        self.measure.timeout.connect(self.measure_idle)
        self.currentChanged.connect(lambda *_:self.measure.start())
        self.height_animation=QVariantAnimation(self);self.height_animation.setDuration(220)
        self.height_animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.height_animation.valueChanged.connect(self.resize_height)
        self.height_animation.finished.connect(self.finish_height)
        self.resizing=False;self.target_height=None;self.visual_height=0
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)

    def addTab(self,page,title):
        index=super().addTab(page,title);self.measure.start();return index

    def removeTab(self,index):
        super().removeTab(index);self.measure.start()

    def setTabText(self,index,title):super().setTabText(index,title);self.measure.start()
    def sizeHint(self):return QSize(200,self.height())
    def minimumSizeHint(self):return QSize(0,self.height())

    def motion_rect(self):
        return QRect(0,0,self.width(),max(0,(self.target_height or self.height())-self.bar_height()))

    def place_children(self):
        bar_height=self.bar_height();width=min(self.width(),self.bar.sizeHint().width())
        self.bar.setGeometry((self.width()-width)//2,0,width,max(0,bar_height-4))
        height=max(self.visual_height,(self.target_height or self.height())-bar_height) if self.resizing else max(0,self.height()-bar_height)
        self.stack.setGeometry(0,bar_height,self.width(),height)

    def measure_idle(self):
        if self.resizing or self.sliding:
            self.refit_after_motion=True
        else:
            self.fit_page()

    def bind_viewport(self, viewport):
        self.host_viewport=viewport
        viewport.installEventFilter(self)
        self.measure.start()

    def eventFilter(self, watched, event):
        if watched is getattr(self,'host_viewport',None) and event.type()==QEvent.Type.Resize:
            if self.resizing or self.sliding:
                self.refit_after_motion=True
            else:self.measure.start()
        return super().eventFilter(watched,event)

    def page_height(self):
        page=self.currentWidget()
        if page is None:return self.height()
        content=180
        name = self.tabText(self.currentIndex())
        if name == 'History':
            content = 203
        elif name == 'Overview' and page.layout():
            layout=page.layout();width=max(140,self.width()-2)
            content=max(42,layout.totalHeightForWidth(width) if layout.hasHeightForWidth() else layout.sizeHint().height())
        if name in ('Sources','Where seen','History') and hasattr(self,'host_viewport'):
            # Derive the target from stable summary geometry. Never use the
            # animated card's current size to calculate its next frame.
            summary=self.parentWidget()
            if isinstance(summary,PriceCard):
                overhead=(summary.header_widget.height()+summary.metadata_widget.height()
                          + self.bar_height()+48)
                available=self.host_viewport.height()-overhead
                if name in ('Sources','Where seen'):
                    # Let a single list own scrolling at short window sizes.
                    # Keep room for its fixed controls and a complete entry.
                    content=max(120,min(available,640))
                elif available>=220:
                    content=min(available,380)
        return content+self.bar_height()

    def prepare_page(self,index):self.fit_page()

    def finish_slide(self):
        super().finish_slide();self.slide_finished.emit()
        self.refit_if_needed()

    def refit_if_needed(self):
        if not self.resizing and not self.sliding and getattr(self,'refit_after_motion',False):
            self.refit_after_motion=False
            self.measure.start()

    def fit_page(self):
        height=self.page_height()
        if self.resizing and height==self.target_height:return
        if self.height()==height:
            if self.resizing:self.target_height=height;self.finish_height()
            return
        current=self.height();self.height_animation.stop();self.resizing=False
        if not enabled(self) or self.target_height is None:
            self.target_height=height;self.setFixedHeight(height);self.place_children();self.height_changed.emit();return
        self.visual_height=max(self.stack.height(),height-self.bar_height())
        self.target_height=height;self.resizing=True;self.hold_layout('height');self.place_children()
        self.base=self.motion_rect();self.slide_width=self.base.width()
        for index in range(self.count()):self.widget(index).resize(self.base.size())
        self.height_animation.setStartValue(float(current));self.height_animation.setEndValue(float(height));self.height_animation.start()

    def resize_height(self,value):
        if not enabled(self):self.finish_height();return
        self.setFixedHeight(round(value));self.height_changed.emit()

    def finish_height(self):
        self.height_animation.stop()
        if self.target_height is not None and self.height()!=self.target_height:
            self.setFixedHeight(self.target_height)
            # The owner must follow the final pixel on an interrupted slide.
            if self.resizing:self.height_changed.emit()
        self.resizing=False
        self.visual_height=0;self.place_children()
        self.release_layout('height')
        self.refit_if_needed()
        self.height_changed.emit()

    def resizeEvent(self,event):
        self.place_children()
        if self.resizing and event.oldSize().width()==event.size().width():return
        super().resizeEvent(event);self.measure.start()

    def showEvent(self,event):
        super().showEvent(event)
        if self.height_animation.state()==self.height_animation.State.Paused:
            if enabled(self):self.height_animation.resume()
            else:self.finish_height()
        self.measure.start()

    def hideEvent(self,event):
        if self.height_animation.state()==self.height_animation.State.Running:self.height_animation.pause()
        super().hideEvent(event)


def display_age(quote,now,ttl):
    """Only changes that can alter visible reference text invalidate a card."""
    if quote is None:return None
    return (quote.cache_valid(now,ttl),quote.fresh(now,ttl),
            age_text(max(0,now-quote.observed_at)) if quote.observed_at is not None else '',
            age_text(max(0,now-quote.fetched_at)) if quote.source!='MesoWatch' else '')


class PriceCard(QFrame):
    activated=Signal(object,object)

    def __init__(self,watchlist=None,watch_button=None,**data):
        super().__init__()
        self.selectable=False
        self.selected_mode=bool(data.get('selected'))
        self.summary_surface=None;self.detail_tabs=None
        self.setObjectName("card")
        layout=QVBoxLayout(self)
        layout.setContentsMargins(12,10,12,10)
        layout.setSpacing(7)
        if self.selected_mode:layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.fields={}
        def field(name,parent,style="font-size: 11px; color: #98a3b1",wrap=True):
            numeric = name in ('store','market')
            widget=RollingLabel() if numeric else text_label('',style,wrap)
            widget.setStyleSheet(style)
            self.fields[name]=widget
            parent.addWidget(widget)
            return widget
        self.header_widget=QWidget();self.header_widget.setStyleSheet('background:transparent')
        header=self.header=QHBoxLayout(self.header_widget);header.setContentsMargins(0,0,0,0);header.setSpacing(8)
        self.thumbnail=ItemImage();self.thumbnail.hide();header.addWidget(self.thumbnail)
        names=QVBoxLayout();names.setContentsMargins(0,0,0,0);names.setSpacing(4)
        field("name",names,"font-size: 14px; font-weight: 650")
        field("context",names,"font-size: 10px; color: #98a3b1")
        header.addLayout(names,1)
        self.watch_button=watch_button if watch_button is not None else WatchButton(self)
        if watchlist is not None:self.watch_button.bind(watchlist)
        if self.selected_mode:
            layout.setSpacing(4)
            names.setSpacing(2)
            top=self.header=QHBoxLayout()
            top.setSpacing(3)
            top.addWidget(self.header_widget)
            top.addWidget(self.watch_button,0,Qt.AlignmentFlag.AlignTop)
            top.addStretch(1)
            layout.addLayout(top)
        else:
            header.addWidget(self.watch_button,0,Qt.AlignmentFlag.AlignVCenter)
            layout.addWidget(self.header_widget)
            layout.setContentsMargins(style_row.PADDING-1,8,style_row.PADDING-1,8)
            layout.setSpacing(3)
            names.setSpacing(1)
            title=QHBoxLayout()
            title.setSpacing(6)
            name=self.fields['name']
            name.setStyleSheet(f'font-size:{style_row.NAME_PX}px;font-weight:600;color:{style_row.NAME}')
            name.setWordWrap(False)
            name.setProperty('elideRight',True)
            name.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            names.removeWidget(name)
            title.addWidget(name,1)
            names.insertLayout(0,title)
        self.price_column=QWidget();self.price_column.setStyleSheet('background:transparent')
        values=QVBoxLayout(self.price_column);values.setContentsMargins(0,0,0,0);values.setSpacing(6)
        if self.selected_mode:
            top.addWidget(self.price_column)
            self.metadata_widget=QWidget()
            self.metadata_widget.setStyleSheet('background:transparent')
            details=QVBoxLayout(self.metadata_widget)
            details.setContentsMargins(0,0,0,0)
            details.setSpacing(2)
            layout.addWidget(self.metadata_widget)
        else:
            names.addWidget(self.price_column)
            values.setSpacing(2)
        numbers=QHBoxLayout()
        self.store=QWidget()
        self.store.setStyleSheet("background: transparent")
        store=QHBoxLayout(self.store);store.setContentsMargins(0,0,0,0)
        self.store_caption=text_label("Store price","font-size: 10px; color: #98a3b1")
        store.addWidget(self.store_caption)
        field("store",store,"font-size: 17px; font-weight: 650")
        numbers.setContentsMargins(0,0,0,0)
        values.addLayout(numbers)
        self.market_caption = text_label("Market reference", "font-size: 10px; color: #98a3b1")
        if self.selected_mode:
            market=QVBoxLayout()
            market.addWidget(self.market_caption)
            field("market",market,"font-size: 17px; font-weight: 650")
            numbers.addLayout(market)
            right=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight
            self.market_caption.setAlignment(right)
            self.fields['market'].setAlignment(right)
            market.setSpacing(1)
            numbers.setSpacing(6)
            self.store.setSizePolicy(QSizePolicy.Policy.Maximum,QSizePolicy.Policy.Fixed)
            self.fields['store'].setFixedWidth(142)
            store.setSpacing(5)
            metadata=QHBoxLayout()
            metadata.setSpacing(6)
            metadata.addWidget(self.store)
            status=field('status',metadata,'font-size:10px;color:#98a3b1',False)
            status.setAlignment(right)
            status.setProperty('elideRight',True)
            status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            metadata.setStretch(1,1)
            details.addLayout(metadata)
            sale=QHBoxLayout()
            sale.setSpacing(6)
            field('recent',sale,'font-size:10px;color:#b3c0d2',False)
            field('sales',sale,'font-size:10px;color:#a5b5ca',False)
            for name in ('recent','sales'):
                self.fields[name].setMinimumWidth(0)
                self.fields[name].setProperty('elideRight',True)
                self.fields[name].setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            self.fields['sales'].setAlignment(right)
            sale.setStretch(0,3)
            sale.setStretch(1,2)
            details.addLayout(sale)
            values=details
        else:
            market=field('market',title)
            market.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            market.setFixedHeight(23)
            self.market_caption.setParent(self)
            self.market_caption.hide()
            store.setSpacing(4)
            store.addStretch()
            numbers.addWidget(self.store)
            numbers.setSpacing(6)
            self.store_caption.setStyleSheet(f'font-size:{style_row.CAPTION_PX}px;color:{style_row.MUTED}')
            self.store_caption.setWordWrap(False)
            self.fields['store'].setStyleSheet(f'font-size:12px;color:{style_row.NAME}')
            self.fields['store'].setFixedWidth(110)
            status=field('status',numbers,'',False)
            status.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            status.setProperty('elideRight',True)
            status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
            numbers.setStretch(1,1)
            self.price_column.setMinimumHeight(16)
            field('recent',values,'font-size:10px;color:#b3c0d2')
            field('sales',values,'font-size:10px;color:#a5b5ca')
        for name in ("units","age","progress","explanation"):field(name,values,"font-size: 10px; color: #98a3b1")
        self.link=QPushButton('View price source ↗');self.link.setObjectName('quiet')
        self.link.clicked.connect(self.visit_source);values.addWidget(self.link,0,Qt.AlignmentFlag.AlignLeft)
        self.update_data(**data)

    def set_panel(self,panel):
        panel.setMinimumWidth(0);self.layout().addWidget(panel)
        if isinstance(panel,ItemDetailTabs):
            self.detail_tabs=panel
            for signal in (panel.currentChanged,panel.height_changed,panel.slide_finished):
                signal.connect(self.sync_summary_motion)
        self.sync_summary_size()

    def sync_summary_motion(self,*_):
        tabs=self.detail_tabs
        moving=bool(tabs and (tabs.sliding or tabs.resizing) and enabled(self))
        if not moving:
            if self.summary_surface:self.summary_surface.dispose();self.summary_surface=None
        elif self.summary_surface is None:
            parts=(self.header_widget,self.price_column,self.metadata_widget)
            if not self.watch_button.isHidden():parts+=(self.watch_button,)
            self.summary_surface=SummarySurface(self,parts)
        else:self.summary_surface.sync_geometry()

    def sync_summary_size(self):
        if not self.selected_mode:return
        # Reserve the longest price independently of the current quote. Keep
        # the star beside short titles and let long ones wrap in their lane.
        name=self.fields['name']
        image_width=self.thumbnail.width()+self.header_widget.layout().spacing()
        amount_width=max(144,min(158,self.width()-285))
        self.fields['market'].setFixedWidth(amount_width)
        width=max(75,self.contentsRect().width()-24-image_width-amount_width-32-3*self.header.spacing())
        preferred=max(name.fontMetrics().horizontalAdvance(name.text()),
                      self.fields['context'].fontMetrics().horizontalAdvance(self.fields['context'].text()))+3
        self.header_widget.setFixedWidth(min(preferred,width)+image_width)
        title=max(name.fontMetrics().height(),name.heightForWidth(width))
        context=self.fields['context'].fontMetrics().height()+2 if self.fields['context'].text() else 0
        self.header_widget.setFixedHeight(max(42,title+context))
        self.price_column.setFixedHeight(42)
        # With no asking price, the market verdict shares the metadata
        # line with the sale history. A listing has one extra stable line.
        offer=bool(self.content_row.get('price'))
        self.metadata_widget.setFixedHeight(16+(23 if offer else 0))

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'selected_mode'):self.sync_summary_size()
        if getattr(self,'summary_surface',None):self.summary_surface.sync_geometry()

    def hideEvent(self,event):
        if self.summary_surface:self.summary_surface.dispose();self.summary_surface=None
        super().hideEvent(event)

    def set_selectable(self,enabled):
        if self.selectable==bool(enabled):return
        self.selectable=bool(enabled)
        self.setProperty('clickableItem',self.selectable)
        self.style().unpolish(self);self.style().polish(self)
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)
        self.setToolTip('Open item details' if enabled else '')

    def mouseReleaseEvent(self,event):
        if self.selectable and event.button()==Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.activated.emit(self.content_item,self.content_row);event.accept();return
        super().mouseReleaseEvent(event)

    def put(self,name,text,style=None):
        label=self.fields[name]
        label.setText(text)
        visibility(label,bool(text) and (self.selected_mode or name not in ('recent','units','age','explanation')))
        if style and label.styleSheet()!=style:label.setStyleSheet(style)

    def visit_source(self):
        callback=self.data.get("open_source")
        quote=self.data.get("quote")
        if callback and quote:callback(quote.url)

    def update_data(self,*,item,row,quote,now,ttl,paused=False,old_capture=False,lookup_error=False,
                    lookup_state="",lookup_reason="",open_source=None,
                    hovered=False,example=False,context_name=None,selected=False,standard=None):
        self.data={"open_source":open_source,"quote":quote,"lookup_reason":lookup_reason}
        self.content_item,self.content_row=item,row
        price=row.get('price') or {}
        signature=(item,standard,row.get('name') if item is None else None,price.get('quantity'),price.get('mesos'),
                   quote,ttl,paused,old_capture,lookup_error,lookup_state,lookup_reason,row.get('_identity_reason'),
                   hovered,example,context_name,selected,row.get('_offer_context'),display_age(quote,now,ttl))
        if signature==getattr(self,'display_signature',None):return
        self.display_signature=signature
        identity=item.game_id if item else None
        changing=selected and getattr(self,'selected_identity',None)!=identity
        self.selected_identity=identity
        if changing:
            for label in self.fields.values():label.setProperty('quietUpdates',True)
        self.watch_button.set_item(item)
        price=row.get("price") or {}
        reference = item or standard
        verdict=compare(reference,price.get("quantity"),price.get("mesos"),quote if item else None,now,ttl)
        reason=lookup_reason
        if reference and quote:
            if quote.game_id!=reference.game_id or quote.world!=WORLD or quote.condition!='clean':reason='identity-mismatch'
            elif quote.per_set!=reference.per_set:reason='unit-mismatch'
        incompatible_reason=reason in ('variant-mismatch','unit-mismatch','identity-mismatch')
        compatible=bool(reference and quote and quote.game_id==reference.game_id and quote.world==WORLD
                        and quote.condition=="clean" and quote.per_set==reference.per_set and not incompatible_reason)
        has_price=bool(compatible and quote.price is not None and reason not in ('no-sales','missing'))
        fresh=bool(has_price and quote.fresh(now,ttl))
        stale=paused or old_capture
        if not reference:
            message,tone=('Item name ambiguous' if row.get('_identity_reason')=='ambiguous' or reason=='ambiguous'
                          else 'Item unidentified'),'muted'
        elif stale:message,tone=("" if paused else "Waiting for a fresh screen"),"muted"
        elif not has_price:
            message=({'refreshing':'Updating market prices…','queued':'Market refresh queued…'}.get(lookup_state) or
                     ('Market update unavailable' if lookup_error or lookup_state=='retry' else
                      LOOKUP_MESSAGES.get(reason,'No market reference')))
            tone="muted"
        elif not fresh:
            message={"refreshing":"Refreshing market reference…","queued":"Market refresh queued…",
                     "retry":"Refresh unavailable · retry later"}.get(lookup_state,
                     ("Market report age unknown · reference only" if quote.observed_at is None else "Older market reports · reference only")
                     if quote.cache_valid(now,ttl) else "Older reference · refresh needed")
            tone="muted"
        elif quote.sample_count<5 or quote.uncertain:message,tone="Few price reports · reference only","muted"
        elif row.get('_offer_context')=='last_seen' and price:message,tone='Last seen listing','muted'
        elif standard:message,tone='','muted'
        elif hovered and not price:message,tone=("" if selected else "Market reference"),"blue"
        elif verdict.delta is not None:
            direction="below" if verdict.delta<0 else "above"
            magnitude='<1' if abs(verdict.delta)<1 else f'{abs(verdict.delta):.0f}'
            message=f"{magnitude}% {direction} reference" if verdict.delta else "Near reference"
            if verdict.tone=="blue" and verdict.delta:message="Near reference · "+message
            tone=verdict.tone
        else:message,tone="Store price unclear","muted"
        self.put("name",reference.name if reference else row.get("name") or "Item name unclear")
        self.fields['name'].setProperty('currencyIcon',False)
        self.put("context","EXAMPLE PRICES" if example else (context_name or "Item description") if hovered or selected else "")
        compact_warning=bool(selected and not price and message and has_price and quote.source=='MesoWatch'
                             and (quote.sample_count or quote.observed_at is not None))
        status = message
        if not selected:
            if verdict.delta is not None and tone != 'muted' and price:
                if not verdict.delta:
                    status='At market'
                elif abs(verdict.delta)<1:
                    status='<1% below' if verdict.delta<0 else '<1% above'
                else:
                    status=f'{verdict.delta:+.0f}%'
            elif not fresh and has_price and not stale and not lookup_state:
                status = 'Older reference' if quote.observed_at else 'Sale age unknown'
            elif message.startswith('Few price reports'):
                status = 'Few sales'
            elif message == 'Store price unclear':
                status = 'Listing unclear'
            if standard:
                status='Standard variant reference'
            elif item and item.equipment and not item.cash and fresh:
                status=' · '.join(filter(None,('Clean',status)))
            self.fields['name'].setToolTip(self.fields['name'].text())
        self.put("status",'' if compact_warning else status,f"color: {COLORS[tone]}; font-size: 11px; font-weight:600")
        if selected:
            self.fields['status'].setToolTip(message)
            self.store_caption.setText('Last seen price' if row.get('_offer_context')=='last_seen' else 'Store price')
        self.store.setVisible(bool(price) if selected else not hovered)
        self.put("store",mesos(verdict.unit_price)+(" mesos" if verdict.unit_price is not None else ""))
        caption='Standard variant reference' if standard else 'Market' if selected else 'Market reference'
        if selected and item and item.per_set:
            caption='Standard · per set' if standard else 'Market · per set'
        if compact_warning:
            caption=('Previous price' if paused or old_capture else 'Older reference' if not fresh
                     else 'Few reports' if quote.sample_count<5 or quote.uncertain else 'Market reference')
            if item and item.per_set:caption+=' · per set'
        if not selected:
            historical = stale or row.get('_offer_context')=='last_seen'
            ask = 'Last seen price' if historical else 'Ask'
            self.store_caption.setText(ask + ('/set' if reference and reference.per_set else ''))
            self.store_caption.setToolTip('Last seen price' if historical else 'Store asking price')
            if standard:
                caption = 'Standard variant reference' if hovered else 'Standard variant'
            else:
                caption = 'Market/set' if item and item.per_set else 'Market'
        if item and item.equipment and not item.cash and caption=='Market':
            caption='Clean market' if selected else 'Clean'
        self.market_caption.setText(caption)
        if selected:self.market_caption.setToolTip(message if compact_warning else '')
        value=quote.price if has_price else None
        market_style='font-size:19px; font-weight:700'
        if not selected:
            width=style_row.price_width(value)
            if self.fields['market'].width()!=width:self.fields['market'].setFixedWidth(width)
            market_style=f'font-size:{style_row.price_size(value)}px;font-weight:600'
        colour=style_row.GOLD if fresh and item else style_row.MUTED
        if selected:
            colour='#e8d2ac' if fresh and not stale and item else '#98a3b1'
        self.put("market",style_row.price_text(value), f"{market_style};color:{colour}")
        self.put("units",'' if selected else (("Prices are per set" if item.per_set else "Prices are per item")+
                          (" · resale value in mesos" if item.cash else "")) if item else "")
        age=f'Price checked {age_text(max(0,now-quote.fetched_at))} ago' if compatible and quote.source!='MesoWatch' else ''
        if compatible and quote.source!='MesoWatch':
            age+=' · latest market report '+(age_text(max(0,now-quote.observed_at))+' ago' if quote.observed_at else 'unknown')
        if compatible and quote.source!='MesoWatch' and quote.published_at is not None:age+=f' · snapshot {age_text(now-quote.published_at)} old'
        self.put('age',age if not example and not selected else '')
        # Refresh progress belongs to the shared market status. Per-card progress
        # changed card height on every refresh and shifted surrounding content.
        self.put('progress','')
        explanation=({'variant-mismatch':'The market row names a different or combined item variant. Its price is withheld.',
                      'unit-mismatch':'The market price units do not match this item. Its price is withheld.',
                      'identity-mismatch':'The market reference does not identify this exact item. Its price is withheld.',
                      'no-sales':'The source lists this exact item but has no observed sales for it.'}.get(reason,
                     'The market snapshot has no verified reference for this item.') if reference and value is None else
                     'Several item IDs share this name. An exact item selection or clear item icon is needed.'
                     if not reference and (row.get('_identity_reason')=='ambiguous' or reason=='ambiguous') else
                     'Keep the full item name visible. The current text does not identify a catalog item.' if not reference else '')
        self.put('explanation',explanation)
        if selected:self.put('explanation','')
        if has_price and quote.source=='MesoWatch' and quote.observed_at is not None:
            from datetime import datetime,timezone
            stamp=datetime.fromtimestamp(quote.observed_at,timezone.utc).strftime('%b %d, %H:%M UTC')
            self.put('recent',('Last sale ' if selected else 'Most recent observed sale · ')+age_text(max(0,now-quote.observed_at))+' ago'+('' if selected else ' · '+stamp))
            self.fields['recent'].setToolTip(stamp)
        else:self.put('recent','')
        sales=''
        if has_price and quote.sample_count:
            unit='sale' if quote.sample_count==1 else 'sales'
            sales=(f'{quote.sample_count:,} {unit} · 24h' if quote.period=='24h'
                   else f'{quote.sample_count:,} recent {unit}')
        self.put('sales',sales if selected else '')
        if not self.selected_mode:
            details = ' · '.join(filter(None,(caption,message,self.fields['recent'].text(),sales,
                                               self.fields['units'].text(),self.fields['age'].text(),
                                               self.fields['explanation'].text())))
            self.fields['market'].setToolTip(details)
            self.market_caption.setToolTip(details)
            self.fields['status'].setToolTip(details)
        if self.selected_mode:
            # Keep the visible warning when a price is missing or stale.
            # The last sale details remain available on the market value.
            self.fields['market'].setToolTip(' · '.join(filter(None,(
                self.fields['recent'].text(),self.fields['sales'].text(),message))))
            align=Qt.AlignmentFlag.AlignRight if price else Qt.AlignmentFlag.AlignLeft
            self.fields['status'].setAlignment(align|Qt.AlignmentFlag.AlignVCenter)
            self.fields['store'].setStyleSheet('font-size:14px;font-weight:650;color:#e4dfd4')
        self.link.setVisible(bool(item and not selected and hovered and compatible and quote.url and open_source))
        if changing:
            for label in self.fields.values():label.setProperty('quietUpdates',False)
        self.sync_summary_size()
