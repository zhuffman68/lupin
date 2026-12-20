"""One bounded background refresh; all reference browsing is local SQLite."""
from concurrent.futures import CancelledError,ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import time
from PySide6.QtCore import QObject,QTimer,Qt,Signal,Slot
from .http_json import get_bytes,get_json,RequestToken,request_scope
from .reference_data import ReferenceStore,API,FILES,DAY,validate_meta
from .reference_community import CommunityDrops
from .reference_drop_pack import PACK_FILE,PACK_URL,MAX_PACK_BYTES,decode_drop_pack
from .reference_availability import market_proofs,screen_proof,user_confirmed_proofs
from .reference_recipes import RecipeAvailability
from .reference_geometry import MapGeometry
from .reference_sources import ItemSources
from .background_job import LatestJob
from . import database_feed


class ReferenceService(QObject):
    updated=Signal()
    changed=Signal()
    _finished=Signal(object)

    def __init__(self,path,parent=None,*,fetch_bytes=None,fetch_json=None,shared_feed=True):
        super().__init__(parent);self.store=ReferenceStore(path)
        self.fetch_bytes=fetch_bytes or get_bytes;self.fetch_json=fetch_json or get_json
        # Existing reports are readable offline. These compatibility readers
        # stay disabled; no tab selection may start a third-party crawl.
        self.extra=CommunityDrops(self.store,self,fetch_bytes=fetch_bytes,fetch_json=fetch_json)
        self.geometry=MapGeometry(self.store,self,fetch_bytes=fetch_bytes,fetch_json=fetch_json)
        self.sources=ItemSources(self.store,self.extra.item_identity,self,fetch_bytes=fetch_bytes)
        self.shared_feed=shared_feed
        self.feed_error=''
        self.feed_failures=0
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
        self.quest_timer = QTimer(self)
        self.quest_timer.setSingleShot(True)
        self.quest_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.quest_timer.timeout.connect(self._quest_release)
        self._schedule_quests()

    def _schedule_quests(self):
        self.quest_timer.stop()
        day = self.store.next_quest_release()
        self.quest_deadline = None
        if day:
            self.quest_deadline = datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()
            self._arm_quest_timer()

    def _arm_quest_timer(self):
        # Bound the interval for remote dates and recheck the wall clock.
        remaining = self.quest_deadline - time.time()
        self.quest_timer.start(max(1, int(min(DAY,remaining)*1000)+1))

    def _quest_release(self):
        if self.closed or self.quest_deadline is None:
            return
        if time.time() < self.quest_deadline:
            self._arm_quest_timer()
            return
        self._schedule_quests()
        self.updated.emit()


    def check_now(self):
        self.start(check_drop_pack=True)

    def start(self,force=False,*,check_drop_pack=False):
        if self.closed or self.busy:return
        self.timer.stop();self.busy=True;self.error=self.drop_error=self.availability_error='';self.token=RequestToken()
        self.manifest_before=self.store.metadata().get('manifest')
        token=self.token
        future=self.pool.submit(self.refresh,token,force,check_drop_pack=check_drop_pack)
        future.add_done_callback(lambda result:self._finished.emit(result) if not self.closed else None)
        self.changed.emit()

    def _seed_pack(self,token,force=False):
        if not self._pack_seed_checked or force:
            self._pack_seed_checked=True
            try:
                with PACK_FILE.open('rb') as stream:seed=decode_drop_pack(stream.read(MAX_PACK_BYTES+1))
                installed=self.store.value('drop_pack')
                if installed is None or seed.revision>=installed['revision']:
                    self.store.save_drop_pack(seed,guard=token.check)
            except (OSError,ValueError,RecursionError):
                pass

    def refresh_drop_pack(self,token,force):
        self._seed_pack(token,force)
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

    def _shared(self,token):
        errors={}
        with request_scope(token):
            try:
                database_feed.refresh(self.store, self.fetch_bytes, token.check)
            except CancelledError:
                raise
            except Exception:
                # Never let an invalid publication partially replace a database.
                # First installs can bootstrap directly if the distribution is down.
                if not self.store.value('counts'):
                    errors=self.refresh_direct(token,False)
                elif not self.store.value('database_feed'):
                    self._seed_pack(token)
                errors['feed']='Shared database unavailable'
                return errors
            try:
                from .reference_release import apply_november_release
                apply_november_release(self.store,self.store.metadata(),token)
                proofs=user_confirmed_proofs(self.store)
                if proofs:self.store.confirm(proofs,'user-confirmed',guard=token.check)
                RecipeAvailability(self.store,self.fetch_bytes).refresh(token)
            except CancelledError:
                raise
            except Exception:
                errors['availability']='Some local relationships could not be refreshed'
        return errors

    def refresh(self,token,force,*,check_drop_pack=False):
        if getattr(self,'shared_feed',False):
            return self._shared(token)
        return ReferenceService.refresh_direct(self,token,force,check_drop_pack=check_drop_pack)

    def refresh_direct(self,token,force,*,check_drop_pack=False):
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
                from .reference_release import apply_november_release
                apply_november_release(self.store,state,token)
                if not errors.get('core'):
                    try:RecipeAvailability(self.store,self.fetch_bytes).refresh(token)
                    except CancelledError:raise
                    except Exception:errors['availability']='Recipe availability update unavailable'
        return errors

    @Slot(object)
    def finish(self,future):
        if self.closed:return
        self.busy=False
        try:
            errors=future.result();self.error=errors.get('core','');self.drop_error=errors.get('drops','');self.availability_error=errors.get('availability','')
            self.drop_pack_error=errors.get('drop_pack','')
            self.sources_error=errors.get('sources','')
            self.feed_error=errors.get('feed','')
        except CancelledError:return
        except Exception:self.error='Reference update unavailable'
        self.core_changed=not self.error and self.manifest_before!=self.store.metadata().get('manifest')
        if self.core_changed:self.screen_known.clear()
        self._schedule_quests()
        self.updated.emit();self.changed.emit()
        self.feed_failures=min(6,self.feed_failures+1) if self.feed_error or self.error else 0
        interval=database_feed.INTERVAL
        if self.feed_failures:
            interval=min(interval,900 * 2**(self.feed_failures-1))
        self.timer.start(interval*1000)

    def close(self):
        self.closed=True;self.timer.stop();self.quest_timer.stop()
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
