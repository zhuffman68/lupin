"""One bounded background refresh; all reference browsing is local SQLite."""
from concurrent.futures import CancelledError,ThreadPoolExecutor
import hashlib
import time
from PySide6.QtCore import QObject,QTimer,Qt,Signal,Slot
from .http_json import get_bytes,get_json,RequestToken,request_scope
from .reference_data import ReferenceStore,API,FILES,DAY,drop_url,validate_meta
from .reference_community import CommunityDrops
from .reference_drop_pack import PACK_FILE,PACK_URL,MAX_PACK_BYTES,decode_drop_pack
from .reference_availability import AvailabilityLoader,market_proofs,screen_proof,user_confirmed_proofs
from .reference_recipes import RecipeAvailability
from .reference_geometry import MapGeometry
from .reference_sources import ItemSources
from .background_job import LatestJob


class ReferenceService(QObject):
    updated=Signal()
    changed=Signal()
    _finished=Signal(object)

    def __init__(self,path,parent=None,*,fetch_bytes=None,fetch_json=None):
        super().__init__(parent);self.store=ReferenceStore(path)
        self.fetch_bytes=fetch_bytes or get_bytes;self.fetch_json=fetch_json or get_json
        self.extra=CommunityDrops(self.store,self,fetch_bytes=fetch_bytes,fetch_json=fetch_json)
        self.geometry=MapGeometry(self.store,self,fetch_bytes=fetch_bytes,fetch_json=fetch_json)
        self.sources=ItemSources(self.store,self.extra.item_identity,self,fetch_bytes=fetch_bytes)
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='lupin-reference')
        self.busy=False;self.closed=False;self.error='';self.drop_error='';self.availability_error='';self.token=None
        self.drop_pack_error=self.sources_error=''
        self._pack_seed_checked=False
        self._pack_attempt=None
        self.remote_pack_revision=None
        self._pack_error=''
        self.core_changed=False;self.manifest_before=None
        self.market_signature=None
        self.market_work=LatestJob('lupin-availability',self)
        self.market_work.completed.connect(self.market_finished)
        self.screen_known=set();self.screen_notification_pending=False
        proofs=user_confirmed_proofs(self.store)
        if proofs:self.store.confirm(proofs,'user-confirmed')
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.start)
        self._finished.connect(self.finish,Qt.ConnectionType.QueuedConnection)

    def check_now(self):
        self.start(check_drop_pack=True)

    def start(self,force=False,*,check_drop_pack=False):
        if self.closed or self.busy:return
        self.timer.stop();self.busy=True;self.error=self.drop_error=self.availability_error='';self.token=RequestToken()
        self.manifest_before=self.store.metadata().get('manifest')
        self.extra.enabled=True
        self.sources.enabled=True
        token=self.token
        future=self.pool.submit(self.refresh,token,force,check_drop_pack=check_drop_pack)
        future.add_done_callback(lambda result:self._finished.emit(result) if not self.closed else None)
        self.changed.emit()

    def refresh_drop_pack(self,token,force):
        if not self._pack_seed_checked or force:
            self._pack_seed_checked=True
            try:
                with PACK_FILE.open('rb') as stream:seed=decode_drop_pack(stream.read(MAX_PACK_BYTES+1))
                installed=self.store.value('drop_pack')
                if installed is None or seed.revision>=installed['revision']:
                    self.store.save_drop_pack(seed,guard=token.check)
            except (OSError,ValueError,RecursionError):
                pass

        if not force and self._pack_attempt is not None and time.monotonic()-self._pack_attempt<DAY:
            return self._pack_error
        self._pack_attempt=time.monotonic()
        try:
            raw=self.fetch_bytes(PACK_URL);token.check()
            pack=decode_drop_pack(raw)
            installed=self.store.value('drop_pack')
            self.remote_pack_revision=pack.revision
            if installed is None or pack.revision>=installed['revision']:
                self.store.save_drop_pack(pack,verified_at=time.time(),guard=token.check)
        except CancelledError:raise
        except Exception:self._pack_error='Drop pack check unavailable'
        else:self._pack_error=''
        return self._pack_error

    def refresh(self,token,force,*,check_drop_pack=False):
        errors={}
        with request_scope(token):
            try:
                meta=validate_meta(self.fetch_json(API+'meta.json'));token.check()
                previous=self.store.metadata().get('manifest')
                if previous==meta and self.store.has_payloads(meta):self.store.checked(meta,time.time())
                else:
                    payloads={}
                    for name in FILES:
                        token.check();info=meta['files'][name];raw=self.store.payload(name,info['sha256'])
                        if raw is None or hashlib.sha256(raw).hexdigest()!=info['sha256']:raw=self.fetch_bytes(API+name)
                        payloads[name]=raw
                    self.store.replace(meta,payloads,guard=token.check)
            except CancelledError:raise
            except Exception:errors['core']='Reference update unavailable'
            token.check()
            pack_error=self.refresh_drop_pack(token,force or check_drop_pack)
            if pack_error:errors['drop_pack']=pack_error
            token.check();state=self.store.metadata()
            if state.get('counts'):
                proofs=user_confirmed_proofs(self.store)
                if proofs:self.store.confirm(proofs,'user-confirmed',guard=token.check)
                try:AvailabilityLoader(self.store,self.fetch_json,self.fetch_bytes).refresh(token,force)
                except CancelledError:raise
                except Exception:errors['availability']='Release availability update unavailable'
                if not errors.get('core'):
                    try:RecipeAvailability(self.store,self.fetch_bytes).refresh(token)
                    except CancelledError:raise
                    except Exception:errors['availability']='Recipe availability update unavailable'
                try:self.sources.refresh_shops(token,force)
                except CancelledError:raise
                except Exception:errors['sources']='Shop sources update unavailable'
            if state.get('counts') and (force or not 0<=time.time()-state.get('drops_checked_at',0)<DAY):
                try:
                    rows=[]
                    for offset in range(0,10000,500):
                        token.check();doc=self.fetch_json(drop_url(offset));page=doc.get('cargoquery') if isinstance(doc,dict) else None
                        if not isinstance(page,list) or len(page)>500:raise ValueError('Drop report format changed')
                        if any(not isinstance(r,dict) or not isinstance(r.get('title'),dict) for r in page):raise ValueError('Invalid drop report')
                        rows.extend(r['title'] for r in page)
                        if len(page)<500:break
                    else:raise ValueError('Drop report limit reached')
                    if not rows and state.get('drop_count'):raise ValueError('Empty drop generation')
                    self.store.save_drops(rows,guard=token.check)
                except CancelledError:raise
                except Exception:errors['drops']='Drop reports unavailable'
        return errors

    @Slot(object)
    def finish(self,future):
        if self.closed:return
        self.busy=False
        try:
            errors=future.result();self.error=errors.get('core','');self.drop_error=errors.get('drops','');self.availability_error=errors.get('availability','')
            self.drop_pack_error=errors.get('drop_pack','')
            self.sources_error=errors.get('sources','')
        except CancelledError:return
        except Exception:self.error='Reference update unavailable'
        self.core_changed=not self.error and self.manifest_before!=self.store.metadata().get('manifest')
        if self.core_changed:self.screen_known.clear()
        self.updated.emit();self.changed.emit()
        self.timer.start((15*60 if self.error or self.drop_error or self.availability_error else DAY)*1000)

    def close(self):
        self.closed=True;self.timer.stop()
        self.market_work.close()
        self.extra.close()
        self.sources.close()
        self.geometry.close()
        if self.token:self.token.cancel()
        self.pool.shutdown(wait=False,cancel_futures=True)

    def observe_market(self,catalog,snapshot,*,notify=True):
        state=self.store.metadata() if snapshot and catalog else {}
        signature=((snapshot.meta or {}).get('checked_at'),id(catalog),state.get('manifest')) if snapshot and catalog else None
        if signature is None or signature==self.market_signature:return False
        self.market_signature=signature
        # Snapshot dictionaries are owned immutable generations. Capture their
        # references before queuing, never read a later generation in the worker.
        from types import SimpleNamespace
        generation=SimpleNamespace(meta=snapshot.meta,rows=snapshot.rows)
        def validate(token):
            proofs=market_proofs(self.store,catalog,generation);token.check()
            return bool(proofs and self.store.confirm(proofs,'market',guard=token.check,manifest=state.get('manifest')))
        self.market_work.submit(validate)
        return False

    def market_finished(self,result):
        if self.closed:return
        if result.error is not None:
            self.market_signature=None
            return
        # Availability changes must reach both tabs even when the caller was
        # already handling an earlier reference notification.
        if result.value:self.updated.emit()

    def observe_screen(self,catalog,*,game_id,visible_name,tier,surface,captured_at,game_verified,panel_verified,
                       mode='live',notify=True):
        """Called by accepted native OCR, never by manual search or chat names."""
        if self.closed:return False
        # Repeated frames do not touch SQLite or emit refresh/render signals.
        if type(game_id) is not int or not isinstance(visible_name,str) or tier is not None and not isinstance(tier,str):return False
        signature=(id(catalog),game_id,visible_name,tier)
        if signature in self.screen_known:return False
        proof=screen_proof(self.store,catalog,game_id=game_id,visible_name=visible_name,tier=tier,surface=surface,
            captured_at=captured_at,game_verified=game_verified,panel_verified=panel_verified,mode=mode)
        if not proof:return False
        changed=False
        if not self.store.available('items',game_id):changed=bool(self.store.confirm([proof],'screen',at=captured_at))
        if len(self.screen_known)>=1024:self.screen_known.clear()
        self.screen_known.add(signature)
        if changed and notify and not self.screen_notification_pending:
            self.screen_notification_pending=True;QTimer.singleShot(0,self._notify_screen)
        return changed

    def _notify_screen(self):
        self.screen_notification_pending=False
        if not self.closed:self.updated.emit()
