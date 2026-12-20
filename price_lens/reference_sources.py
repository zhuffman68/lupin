"""Named NPC shops and reported reward boxes, cached independently of prices."""
from concurrent.futures import CancelledError,ThreadPoolExecutor
import time
from PySide6.QtCore import QObject,Qt,Signal,Slot
from .domain import key as name_key
from .http_json import RequestToken,get_bytes,request_scope
from .reference_data import DAY

from .reference_shop_index import BASE, npc_shops, reward_boxes


class ItemSources(QObject):
    updated=Signal(object)
    _finished=Signal(object)
    def __init__(self,store,resolver,parent=None,fetch_bytes=None):
        super().__init__(parent);self.store=store;self.resolver=resolver;self.fetch_bytes=fetch_bytes or get_bytes
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='lupin-item-sources')
        self.closed=False;self.pending=None;self.current=None;self.enabled=False
        self._finished.connect(self.finish,Qt.ConnectionType.QueuedConnection)
    def refresh_shops(self,token,force=False):
        previous=self.store.value('npc_shops_checked',0)
        if not force and 0<=time.time()-previous<DAY:return
        raw=self.fetch_bytes(BASE+'npc-shops');token.check();rows=npc_shops(raw,self.store)
        self.store.save_sources('npc',rows,guard=token.check)
    def select(self,entry):
        key=entry.key if entry and entry.kind=='items' else None
        if self.current==key and (self.pending is not None or key is None):return
        if self.pending:self.pending[1].cancel()
        self.pending=None;self.current=key
        if self.closed or not self.enabled or key is None:return
        previous=self.store.source_check(entry.id)
        if previous and 0<=time.time()-previous[0]<(1800 if previous[1] else DAY):return
        token=RequestToken();self.pending=(key,token)
        future=self.pool.submit(self.load,entry,token)
        future.add_done_callback(lambda result:self._finished.emit((key,token,result)) if not self.closed else None)
    def load(self,entry,token):
        with request_scope(token):
            try:
                provider=self.resolver(entry,token)
                if provider is None:raise ValueError('Unverified source item')
                raw=self.fetch_bytes(BASE+'item-db/'+str(provider));token.check();boxes=reward_boxes(raw);rows=[]
                for pid,name in boxes:
                    matches=self.store.search('items',name,limit=100)[0]
                    matches=[e for e in matches if name_key(e.name)==name_key(name)]
                    if len(matches)!=1:continue
                    box=matches[0]
                    if self.resolver(box,token)!=pid:continue
                    rows.append(dict(kind='box',id=box.id,name=box.name,item_id=entry.id,item_name=entry.name,
                        basis='Player reported',source_url=BASE+'item-db/'+str(provider)))
                token.check();self.store.save_sources('box',rows,item_id=entry.id,guard=token.check)
            except CancelledError:raise
            except Exception:self.store.source_failed(entry.id,guard=token.check)
    @Slot(object)
    def finish(self,result):
        key,token,future=result
        if self.closed or self.pending!=(key,token):return
        self.pending=None
        try:future.result()
        except CancelledError:return
        except Exception:return
        self.updated.emit(key)
    def close(self):
        self.closed=True
        if self.pending:self.pending[1].cancel()
        self.pool.shutdown(wait=False,cancel_futures=True)
