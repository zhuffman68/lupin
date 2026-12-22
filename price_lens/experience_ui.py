"""EXP controls and local history; pixel capture remains in the existing reader."""
from datetime import datetime
from dataclasses import replace
import math
import sqlite3
import time

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QTableWidgetItem, QVBoxLayout, QWidget

from .experience import ExperienceTracker, SessionHistory, Run, Reading, MAX_GAP, duration_text, clock_text
from .mesos import ItemReceipt, PickupTracker
from .overlay_layout import PICKUP_KEY
from .tracking_identity import TrackingIdentity, proof_pixels
from .reader_metrics import ReaderMetrics
from .training_comparison import compare_maps, excluded


PICKUP_COVER_NOTICE_DELAY = 1.0


def pickup_history_note(row):
    """Historical logs combined interruptions and fleeting OCR mismatches."""
    if row.get('meso_basis') != 'pickups':
        return 'Based on wallet changes'
    gaps = row.get('pickup_gaps', 0)
    if row.get('pickup_gap_basis') != 'interruptions':
        return f'Legacy pickup warnings · {gaps:,}\nIncludes brief reading uncertainty.'
    unconfirmed = row.get('pickup_unconfirmed')
    if row.get('mesos') is None and row.get('item_quantity') is None and not (gaps or unconfirmed):
        return 'No pickup log reading'
    note = f'Pickup interruptions · {gaps:,}'
    if unconfirmed:
        note += f'\nUnconfirmed pickup readings · {unconfirmed:,}\nOnly confirmed pickups contribute to totals.'
    return note


class ExperiencePanel(QWidget):
    changed = Signal()
    enabled_changed = Signal(bool)
    overlay_changed = Signal(bool)
    meso_overlay_changed = Signal(bool)
    pickup_overlay_changed = Signal(bool)
    tracking_epoch_changed = Signal(int)

    def __init__(self, history_path, *, parent=None, pickup_media=None):
        super().__init__(parent)
        self.tracker = ExperienceTracker()
        self.mesos = PickupTracker()
        self.identity = TrackingIdentity()
        self.metrics = ReaderMetrics()
        self.pickup_issue = ''
        self.pickup_covered_since = None
        self.pickup_unreadable_since = None
        self.numeric_snapshot = None
        self.numeric_at = 0.0
        self.numeric_state = None
        self.rendered_numbers = None
        self.session_checkpoint = 0.0
        self.history = None
        self.history_records = []
        self.pickup_media = pickup_media
        self.pickup_details = None
        self.saved_pickup_details = None
        self.journal = self.journal_store = None
        self.storage_error = ""
        try:
            self.history = SessionHistory(history_path)
        except (OSError, sqlite3.Error) as error:
            self.storage_error = "Session storage unavailable: " + str(error)
        self.connected = False
        self.connection_issue = 'unverified'
        self.capture_frame_at = None
        self.tracking_epoch = 0
        self.tracking_floor_ms = 0
        self.recognition_held = False
        self.requested = False
        self.paused_window = None
        self.paused_meso_rate = None
        self.reacquiring = False
        self.identity_ready = True
        self.last_character = None
        self.display_mode = "percent"
        self.user_paused = False
        self.paused_context_ready = True
        self.pause_match_at = None
        self.pause_match_reading = None
        self.pause_match_key = None
        self.watch_approximate = False
        self.watch_epoch = time.time()
        self.watch_totals = {"seconds":0.0,"progress":0.0,"exp":0.0}
        from .experience_widgets import build
        build(self, QVBoxLayout(self))
        self.refresh_history()
        self.refresh()

    @property
    def enabled(self):
        return self.requested

    def set_display(self, mode):
        self.display_mode = mode if mode in ("percent","raw","both") else "percent"
        self.refresh()
        self.refresh_history()

    def totals(self):
        values = dict(self.watch_totals)
        runs = list(self.tracker.completed) + ([self.tracker.run] if self.tracker.run else [])
        for run in runs:
            if run.started >= self.watch_epoch:
                for key in values:values[key] += getattr(run,key)
        return values

    def edit_context(self, *_):
        if self.tracker.run:
            self.tracker.run.map_name = self.map_input.text().strip() or self.tracker.map_name or "Unlabelled map"
            self.tracker.run.notes = self.notes.text().strip()
        self.refresh()
        self.changed.emit()

    def set_enabled(self, enabled):
        self.start() if enabled else self.stop()

    def clock_at(self):
        now=time.monotonic()
        if self.capture_frame_at is not None:now=min(now,self.capture_frame_at)
        return max(now,self.mesos.last_tick) if self.mesos.last_tick is not None else now

    def tick_mesos(self):
        if self.requested:
            self.mesos.tick(self.clock_at(),self.connected and not self.recognition_held)

    def invalidate_tracking(self):
        self.tracking_epoch+=1
        self.tracking_floor_ms=int(time.monotonic()*1000)
        self.tracking_epoch_changed.emit(self.tracking_epoch)

    def set_connected(self, connected, *, frame_at=None, refresh=True, reason='unverified'):
        # A missing/covered frame never advances the active clock beyond the
        # last verified pixels. Direct panel users may omit a capture clock.
        if frame_at is None:self.capture_frame_at=None
        elif type(frame_at) in (int,float) and math.isfinite(frame_at) and frame_at>0:
            self.capture_frame_at=frame_at
        self.tick_mesos()
        issue='' if connected else 'reading-paused' if reason=='reading-paused' else 'unverified'
        changed=self.connected!=bool(connected) or issue!=self.connection_issue
        if self.connected and not connected:
            self.interrupt_context(lost=issue != 'reading-paused')
        self.connected = bool(connected)
        self.connection_issue=issue
        if (self.connected and self.recognition_held
                and not (self.tracker.current and self.tracker.current.character)):
            # Pickup tracking can run with an unreadable EXP bar. If no
            # character has ever been captured there is no identity to match.
            self.recognition_held=False
            self.identity_ready=True
        if refresh or changed:self.refresh()
        if changed:self.changed.emit()

    def interrupt_context(self, *, lost=True):
        if self.requested and not self.recognition_held:
            if not self.user_paused:self.hold_pace()
            self.recognition_held=True
            self.reacquiring=not self.user_paused
            self.invalidate_tracking()
            self.paused_context_ready=False
            self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None
        self.tracker.interrupt()
        self.mesos.interrupt(lost=lost and self.requested and not self.user_paused)
        self.record_pickup_issue('')
        self.identity.candidate=None
        if self.tracker.current:self.identity_ready=False
        if self.user_paused and self.tracker.current and self.tracker.current.character:
            self.paused_context_ready=False;self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None

    def observe_paused_context(self,payload,at):
        """Identify the visible character without mutating a paused session."""
        original=self.tracker.current
        reading=Reading.parse(payload,at)
        if not original or not original.character or at<=original.at:return
        key=payload.get('identityKey')
        if original.identity_key and key and key!=original.identity_key:
            self.paused_context_ready=False;self.pause_match_at=None
            self.pause_match_reading=None;self.pause_match_key=None;self.identity_ready=False
            return
        if (self.recognition_held and not self.user_paused and original.identity_key
                and key==original.identity_key and proof_pixels(payload.get('nameProof')) is not None):
            # Coverage/character recovery is independent of EXP arithmetic.
            # prepare() has verified this current name raster against the
            # captured character; two fresh matching frames can resume pickup
            # coverage even while EXP digits still need their own validation.
            if (self.pause_match_key==key and self.pause_match_at is not None
                    and 0<at-self.pause_match_at<=MAX_GAP):
                self.paused_context_ready=True;self.pause_match_at=None
            else:
                self.pause_match_at=at;self.pause_match_reading=reading;self.pause_match_key=key
            self.identity_ready=self.paused_context_ready
            return
        if reading is None:
            self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None
            return
        if not reading.same_character(original):
            self.paused_context_ready=False;self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None
        elif not self.paused_context_ready:
            prior=self.pause_match_reading
            consistent=bool(prior and prior.level==reading.level and reading.exp>=prior.exp
                            and max(prior.bounds[0],reading.bounds[0])<=min(prior.bounds[1],reading.bounds[1]))
            if self.pause_match_at is not None and 0<at-self.pause_match_at<=MAX_GAP and consistent:
                self.paused_context_ready=True;self.pause_match_at=None
            else:self.pause_match_at=at;self.pause_match_reading=reading
        self.identity_ready=self.paused_context_ready

    def feed(self, result):
        if not self.enabled or not self.connected:
            if result.get('pickupsRead'):self.metrics.record('pickup.panel_inactive')
            return
        epoch=result.get('trackingEpoch',self.tracking_epoch)
        at_ms=result.get('atMs',0)
        if (type(epoch) is not int or epoch!=self.tracking_epoch
                or type(at_ms) is not int or at_ms<self.tracking_floor_ms):
            if result.get('pickupsRead'):self.metrics.record('pickup.panel_old_session')
            return
        # A pickup-only job has independent same-frame name proof. Numerical
        # EXP confirmation must neither discard it nor mutate its arrival ledger.
        if result.get('pickupsRead') and 'experience' not in result:
            prior = self.pickup_issue, self.recognition_held
            self.feed_pickups(result)
            # Ledger admission always runs. Repeated crop deliveries do not
            # need to rebuild the shop/overlay presentation at capture rate.
            now=time.monotonic()
            if (prior!=(self.pickup_issue,self.recognition_held)
                    or now-getattr(self,'_pickup_paint_at',float('-inf'))>=.10):
                self._pickup_paint_at=now
                self.refresh()
                self.changed.emit()
            return
        raw = result.get("experience") or {}
        payload = self.identity.prepare(raw) if 'experience' in result else {}
        at = at_ms/1000
        resumed_level=None
        if self.user_paused or self.recognition_held:
            self.observe_paused_context(payload,at)
            if not self.paused_context_ready:
                self.refresh();self.changed.emit();return
            if self.recognition_held:
                # Reanchor the active clock before releasing the automatic
                # hold, excluding the time spent confirming the old identity.
                self.mesos.tick(self.clock_at(),False)
                self.recognition_held=False
                reading=Reading.parse(payload,at)
                prior=self.pause_match_reading
                if (reading and self.tracker.current and reading.level!=self.tracker.current.level
                        and prior and prior.level==reading.level and reading.exp>=prior.exp
                        and max(prior.bounds[0],reading.bounds[0])<=min(prior.bounds[1],reading.bounds[1])):
                    resumed_level=reading
            if self.user_paused:
                self.refresh();self.changed.emit();return
        previous = self.tracker.current
        if previous and payload.get('identityKey') and previous.identity_key:
            if payload['identityKey']!=previous.identity_key:self.identity_ready=False
        if resumed_level is not None:
            # Two matching identity/level/bounds observations establish a new
            # baseline after hidden level gains, without closing the old run.
            prior=self.pause_match_reading
            self.tracker.current=replace(resumed_level,at=previous.at)
            self.tracker.bounds=(max(prior.bounds[0],resumed_level.bounds[0]),
                                 min(prior.bounds[1],resumed_level.bounds[1]))
            self.tracker.baseline=None;self.tracker.candidate=None;self.tracker.clear_recovery()
        accepted = self.tracker.ingest(payload, at) if 'experience' in result else False
        if accepted:
            display_name=self.identity.accept(payload,at)
            if display_name and self.tracker.refine_character(payload.get('identityKey'),display_name):
                held_reading=self.numeric_snapshot.get('reading') if self.numeric_snapshot else None
                if held_reading and held_reading.identity_key==payload.get('identityKey'):
                    self.numeric_snapshot['reading']=replace(held_reading,character=display_name)
                if self.history:
                    try:self.history.refine_character(payload['identityKey'],display_name)
                    except (OSError,sqlite3.Error,ValueError) as error:self.storage_error='Could not update character spelling: '+str(error)
            self.identity_ready=True
            self.reacquiring=False;self.paused_window=None;self.paused_meso_rate=None
            self.tracker.observe_map(payload, at)
            current = self.tracker.current
            identity = (current.character, current.level)
            if identity != self.last_character:
                self.last_character = identity
                self.refresh_history()
        self.map_input.setPlaceholderText(self.tracker.map_name or "Use the detected map")
        switched = bool(accepted and previous and not previous.same_character(self.tracker.current))
        self.persist_completed(final=switched)
        if switched:
            self.watch_totals = {"seconds":0.0,"progress":0.0,"exp":0.0}
            self.watch_approximate = False
            self.watch_epoch = time.time()
            self.mesos.reset(time.monotonic())
            self.session_checkpoint = 0.0
        # Never accept pickups from an unconfirmed character switch.
        character = payload.get('character')
        identity=payload.get('identityKey')
        if identity and previous and previous.identity_key:
            same_character=identity==previous.identity_key or accepted
        else:same_character=not previous or not character or character==previous.character or accepted
        if result.get('pickupsRead'):
            self.feed_pickups(result,same_character=same_character)
        if accepted and self.connected and not self.tracker.run and self.tracker.current.character:
            self.begin_run()
        self.refresh()
        self.changed.emit()

    def set_pickup_issue(self, issue):
        if issue not in ('covered','late_frame','worker_timeout','worker_unavailable',
                         'invalid_output','unreadable','checking_name','checking_character',''):
            return
        if issue==self.pickup_issue:return
        if issue == 'worker_timeout' and self.requested and not self.user_paused:
            self.mesos.note_interruption()
        self.record_pickup_issue(issue)
        if self.requested:
            now = time.monotonic()
            self.refresh_notice(self.numeric_values(now), now)
            self.changed.emit()

    def record_pickup_issue(self, issue):
        if issue != 'unreadable':
            self.pickup_unreadable_since = None
        if issue != self.pickup_issue:
            self.pickup_issue = issue
            self.pickup_covered_since = time.monotonic() if issue == 'covered' else None

    def feed_pickups(self, result, *, same_character=True):
        """Admit a pickup job without depending on EXP numerical candidates.

        A missing name proof delays this job, while a positively different name
        holds the session. Only EXP/context observations can confirm a switch or
        release that hold. Neither condition learns identity from pickup text.
        """
        if self.user_paused:
            self.metrics.record('pickup.panel_paused');return
        if self.recognition_held:
            self.metrics.record('pickup.panel_held');return
        reference=self.identity.reference
        matched=False
        if reference and 'pickupNameProof' in result:
            proof=result['pickupNameProof'];pixels=proof_pixels(proof)
            if pixels is None:
                self.metrics.record('pickup.name_missing')
                self.record_pickup_issue('checking_name');return
            matched=self.identity.visual_match(reference,pixels,proof,reference.name)[0]
            if not matched:
                self.metrics.record('pickup.name_changed')
                self.tick_mesos();self.interrupt_context()
                self.record_pickup_issue('checking_character');return
        if not same_character or self.tracker.current and not self.identity_ready and not matched:
            self.metrics.record('pickup.character_unconfirmed')
            self.record_pickup_issue('checking_character');return
        payload=result.get('pickups')
        self.tick_mesos()
        before=self.mesos.gain
        self.mesos.metrics=self.metrics
        self.mesos.ingest(payload,result['atMs']/1000)
        self.metrics.record('pickup.accepted')
        if self.mesos.gain>before:self.metrics.record('pickup.credited')
        if isinstance(payload,dict) and payload.get('covered'):
            self.record_pickup_issue('covered')
        elif self.mesos.parse(payload) is None:
            self.record_pickup_issue('invalid_output')
        elif payload.get('state') == 'unreadable':
            # A short run of unresolved ink is ordinary while text fades.
            # Do not flash a notice for each failed frame.
            at = result['atMs']/1000
            if self.pickup_unreadable_since is None:
                self.record_pickup_issue('')
                self.pickup_unreadable_since = at
            elif at - self.pickup_unreadable_since >= self.mesos.MAX_GAP:
                self.record_pickup_issue('unreadable')
        else:self.record_pickup_issue('')

    def start(self):
        if not self.connected:return
        if not self.requested:
            self.invalidate_tracking()
            # Start after Stop begins a new watch, with no authority from the
            # previous character. Keep any completed runs awaiting persistence.
            self.tracker.current=None;self.tracker.bounds=None;self.tracker.paused=False
            self.tracker.map_name='';self.tracker.map_candidate=None
            self.tracker.map_count=0;self.tracker.last_map_at=None;self.tracker.read_issue=''
            self.identity=TrackingIdentity();self.identity_ready=True;self.last_character=None
            self.record_pickup_issue('')
            self.requested=True;self.user_paused=False;self.paused_window=None
            self.paused_meso_rate=None;self.reacquiring=True
            self.recognition_held=False
            self.paused_context_ready=True;self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None
            self.watch_totals={"seconds":0.0,"progress":0.0,"exp":0.0}
            self.watch_epoch=time.time();self.watch_approximate=False
            self.mesos.reset(time.monotonic())
            self.session_checkpoint = 0.0
            self.tracker.reset_pace();self.tracker.interrupt();self.enabled_changed.emit(True)
        self.refresh();self.changed.emit()

    def begin_run(self):
        if self.requested and self.connected and self.tracker.fresh(time.monotonic()):
            self.tracker.start(self.map_input.text().strip(),self.notes.text().strip())
            if self.user_paused:self.tracker.pause(True)

    def stop(self):
        self.tick_mesos()
        self.invalidate_tracking()
        self.finish_watch('Stopped')
        self.requested=False;self.user_paused=False;self.paused_window=None
        self.paused_meso_rate=None;self.reacquiring=False
        self.recognition_held=False
        self.paused_context_ready=True;self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None
        self.enabled_changed.emit(False);self.refresh();self.changed.emit()

    def hold_pace(self):
        values=self.numeric_snapshot
        self.paused_window=(values.get('window') if values else self.tracker.window(300)).copy()
        self.paused_meso_rate=values.get('meso_rate') if values else self.mesos.rate(time.monotonic())

    def toggle_pause(self):
        if not self.requested:return
        if self.user_paused and not self.paused_context_ready:return
        self.tick_mesos()
        self.invalidate_tracking()
        if not self.user_paused:self.hold_pace()
        self.user_paused = not self.user_paused
        self.paused_context_ready=not self.recognition_held
        self.pause_match_at=None;self.pause_match_reading=None;self.pause_match_key=None
        self.reacquiring=not self.user_paused
        self.tracker.pause(self.user_paused)
        self.mesos.pause(self.user_paused)
        self.record_pickup_issue('')
        self.refresh()
        self.changed.emit()

    def save(self):
        self.finish_watch('Session reset')
        self.watch_totals = {"seconds":0.0,"progress":0.0,"exp":0.0}
        self.watch_epoch = time.time()
        self.watch_approximate = False
        self.user_paused = False
        self.mesos.reset(time.monotonic())
        self.session_checkpoint = 0.0
        self.start()
        self.refresh()
        self.changed.emit()

    def persist_completed(self, *, final=False):
        if not self.history:
            return
        saved = False
        while self.tracker.completed:
            try:
                run = self.tracker.completed[0]
                if not getattr(run, '_meso_saved', False):
                    last = final and len(self.tracker.completed) == 1
                    for key,value in self.mesos.checkpoint(final=last).items():setattr(run,key,value)
                    run.session_seconds = max(0,self.mesos.seconds-self.session_checkpoint)
                    self.session_checkpoint = self.mesos.seconds
                    run._meso_saved = True
                self.history.save(self.tracker.completed[0])
            except (OSError, sqlite3.Error) as error:
                self.storage_error = "Could not save session: " + str(error)
                break
            finished = self.tracker.completed.pop(0)
            if finished.started >= self.watch_epoch:
                self.watch_approximate |= finished.approximate_exp
                for key in self.watch_totals:self.watch_totals[key] += getattr(finished,key)
            saved = True
        if saved:
            self.storage_error = ""
            self.refresh_history()

    def numeric_values(self,now=None):
        """One two-second numeric snapshot shared by the panel and overlays."""
        now=time.monotonic() if now is None else now
        run=self.tracker.run;reading=self.tracker.current
        state=(self.requested,self.user_paused,self.recognition_held,self.reacquiring,self.identity_ready,self.paused_context_ready,self.connected,self.display_mode,
               run.id if run else None,(reading.identity_key or reading.character) if reading else '',reading.level if reading else None,self.mesos.observed)
        if self.numeric_snapshot is not None and state==self.numeric_state and now-self.numeric_at<2:return self.numeric_snapshot
        held=(self.user_paused or self.reacquiring) and self.paused_window is not None
        meso_held=(self.user_paused or self.recognition_held or not self.connected or self.reacquiring and not self.identity_ready) and self.paused_window is not None
        window=self.paused_window if held else self.tracker.window(300)
        self.numeric_state=state;self.numeric_at=now
        self.numeric_snapshot=dict(run=run,reading=reading,window=window.copy(),totals=self.totals(),
            meso_gain=self.mesos.gain,meso_observed=self.mesos.observed,last_pickup=self.mesos.last_pickup,
            item_quantity=self.mesos.item_count if self.mesos.observed else None,
            item_revision=self.mesos.item_revision,last_item=self.mesos.last_item,
            meso_rate=(self.paused_meso_rate if meso_held else self.mesos.rate(now)) if self.mesos.observed else None)
        return self.numeric_snapshot

    def set_presentation_active(self,active):
        self.presentation_active=bool(active)
        if active:self.refresh()

    def exp_waiting(self):
        if self.reacquiring:
            return 'Reading EXP bar · confirmed values are held.', 'Reacquiring' if self.tracker.current else 'Reading EXP'
        issue = self.tracker.read_issue
        if issue == 'inconsistent':
            return 'Checking EXP values · estimates held.', 'Checking EXP'
        if issue == 'identity':
            return 'Character name unreadable · EXP estimates held.', 'Checking name'
        if issue == 'confirming':
            return 'Confirming level or EXP change · estimates held.', 'Confirming EXP'
        return 'Reading held · waiting for a clear EXP bar.', 'Reading held'

    def refresh(self, *_):
        tracker = self.tracker
        reading, run = tracker.current, tracker.run
        now = time.monotonic()
        self.tick_mesos()
        display=getattr(self,'presentation_active',True) and not self.window().isMinimized()
        if display:self.elapsed.setText(clock_text(self.mesos.seconds))
        controls=(reading.character if reading else None,reading.level if reading else None,
                  self.enabled,self.user_paused,self.paused_context_ready,self.requested,self.connected,
                  run.map_name if run else '',self.map_input.text(),tracker.map_name)
        if controls!=getattr(self,'_controls_key',None):
            self._controls_key=controls
            self.refresh_best()
            if reading:
                name = reading.character or 'Character'
                self.character.setText(name)
                self.character.setToolTip(name)
                self.level_label.setText(f'Level {reading.level}')
            self.character.setVisible(reading is not None)
            self.level_label.setVisible(reading is not None)
            self.pause_button.setEnabled(self.enabled and (not self.user_paused or self.paused_context_ready))
            self.pause_button.setText('Resume tracking' if self.user_paused else 'Pause tracking')
            self.start_button.setVisible(not self.requested)
            self.start_button.setEnabled(self.connected)
            self.start_button.setToolTip('' if self.connected else 'Start reading and keep the Classic World status bar visible.')
            self.pause_button.setVisible(self.requested)
            self.stop_button.setVisible(self.requested)
            self.stop_button.setEnabled(self.requested)
            map_name = (run.map_name if run and run.map_name != 'Unlabelled map' else self.map_input.text().strip() or tracker.map_name)
            display_map=map_name
            if not self.map_input.text().strip() and map_name==tracker.map_name and ': ' in map_name:
                display_map=map_name.split(': ',1)[1]
            self.map_label.setText(display_map)
            self.map_label.setToolTip(map_name)
        values = self.numeric_values(now)
        update = display and values is not self.rendered_numbers
        if update:
            self.rendered_numbers = values
            self.refresh_numbers(values)
            self.refresh_mesos(values)
            self.refresh_pickup_card(values)
        self.refresh_notice(values, now)
        self.items_button.setEnabled(self.requested or self.mesos.item_count > 0)
        if (update and self.pickup_details is not None and self.pickup_details.isVisible()
                and (values['item_revision'], values['meso_observed']) != self._pickup_details_revision):
            self.refresh_live_pickups()

    def refresh_notice(self, values, now):
        notices = self.tracking_notices(values, now)
        if notices and self.state.isHidden():
            self.state.show()
        self.state.setText(notices[0] if notices else '')
        details = '\n'.join(notices)
        if details != self.state.toolTip():
            self.state.setToolTip(details)
        if not notices and not self.state.isHidden():
            self.state.hide()

    def tracking_notices(self, values, now):
        if self.storage_error:
            return (self.storage_error,)
        if not self.requested:
            return ()
        if not self.connected:
            if self.connection_issue == 'reading-paused':
                return ('Screen reading paused · session held.',)
            return ('Waiting for Classic World · session held.',)
        reading = self.tracker.current
        if self.recognition_held and reading:
            return (f'Confirming {reading.character} · session held.',)
        if self.user_paused:
            if not self.paused_context_ready and reading:
                return (f'Paused · waiting for {reading.character}.',)
            return ('Paused · elapsed time and gains are held.',)

        notices = []
        if self.pickup_issue:
            notices.append(self.pickup_waiting())
        if reading and not self.tracker.fresh(now):
            notices.append(self.exp_waiting()[0])
        if not values['run']:
            notices.append('Waiting for a readable EXP bar…')
        elif values['window']['rate'] is None:
            remaining = max(1, 30 - int(values['window']['seconds']))
            notices.append(f'Measuring pace · {remaining}s of clear EXP readings remaining')
        if not self.pickup_issue and self.mesos.last_seen is not None and not self.mesos.fresh(now):
            notices.append('Waiting for a fresh pickup reading…')
        return tuple(notice for notice in notices if notice)

    def refresh_numbers(self,values):
        run=values['run'];reading=values['reading'];window=values['window'];totals=values['totals']
        target=reading.level+1 if reading and reading.level<200 else '—'
        self.eta_caption.setText(f'Level {target} · ETA')
        raw_values = ('—', '—', '—')
        if run:
            rate,hour=window['rate'],window['exp_hour'];prefix='≈' if run.approximate_exp else ''
            approximate=self.watch_approximate or run.approximate_exp or any(r.approximate_exp for r in self.tracker.completed if r.started>=self.watch_epoch)
            total_prefix='≈' if approximate else ''
            raw_values = (f"{total_prefix}{totals['exp']:+,.0f} EXP",
                          f'{prefix}{hour/60:,.0f} EXP' if hour is not None else '—',
                          f'{prefix}{hour:,.0f} EXP' if hour is not None else '—')
            values_for_display = raw_values if self.display_mode == 'raw' else (
                f"{totals['progress']:+.2f}%",
                f'{rate*60:+.2f}%' if rate is not None else '—',
                f'{rate*3600:+.1f}%' if rate is not None else '—',
            )
            self.eta.setText(duration_text(window['eta']) if rate is not None and rate>0 else '—')
        else:
            values_for_display = raw_values
            self.eta.setText('—')
        for figure, text in zip((self.gain, self.rate, self.hour_rate), values_for_display):
            figure.setText(text)
        show_both = self.display_mode == 'both'
        for figure, text in zip(self.raw_figures, raw_values):
            figure.setVisible(show_both)
            if show_both:
                figure.setText(text)

    def refresh_mesos(self, values):
        self.meso_gain.setText(f"{values['meso_gain']:+,} mesos" if values['meso_observed'] else '—')
        rate = values['meso_rate']
        self.meso_rate.setText(f'{rate:+,.0f} mesos' if rate is not None else '—')
        self.meso_hour.setText(f'{rate*60:+,.0f} mesos' if rate is not None else '—')

    def pickup_waiting(self):
        return {
            'covered':'Pickup log covered · waiting for a clear view.',
            'late_frame':'Pickup reading delayed · waiting for a fresh frame.',
            'worker_timeout':'Pickup reader delayed · retrying.',
            'worker_unavailable':'Pickup reader restarting…',
            'invalid_output':'Pickup reader retrying…',
            'unreadable':'Reading pickup messages…',
            'checking_name':'Character name unreadable · pickups are held.',
            'checking_character':'Confirming the captured character · pickups are held.',
        }.get(self.pickup_issue,'Waiting for a fresh pickup reading…')

    def overlay_rows(self, now=None, *, include_pickups=False):
        now=time.monotonic() if now is None else now
        if not self.requested or self.recognition_held or self.user_paused and not self.paused_context_ready:
            return []
        tracker=self.tracker;values=self.numeric_values(now);run=values['run'];reading=values['reading'];window=values['window']
        rate,hour=window['rate'],window['exp_hour'];totals=values['totals']
        held=self.user_paused or not self.connected
        raw=self.display_mode=='raw'
        prefix='≈' if self.watch_approximate or run and run.approximate_exp else ''
        gain=f"{prefix}{totals['exp']:+,.0f} EXP" if raw else f"{totals['progress']:+.2f}%"
        if not run and not totals['seconds']:gain='—'
        if raw:
            minute=f'{prefix}{hour/60:,.0f} EXP' if hour is not None else '—'
            hourly=f'{prefix}{hour:,.0f} EXP' if hour is not None else '—'
        else:
            minute=f'{rate*60:+.2f}%' if rate is not None else '—'
            hourly=f'{rate*3600:+.1f}%' if rate is not None else '—'
        pace_seconds=int(window['seconds'])
        status='Paused' if held else f'Measuring pace · {max(1,30-pace_seconds)}s' if rate is None else ''
        if not held and not tracker.fresh(now):status=self.exp_waiting()[0]
        note='Paused' if held else self.exp_waiting()[1] if not tracker.fresh(now) else f'Reading pace · {min(29,pace_seconds)}/30s' if rate is None else ''
        eta=duration_text(window['eta']) if window['eta'] is not None else '—'
        progress=f'{reading.percent/100:.2f}%' if reading else '—'
        clock=clock_text(self.mesos.seconds)
        exp=dict(key='experience',kind='tracking',name='EXP'+(f' · {reading.character} · Lv. {reading.level}' if reading else ''),
            text=gain,color='#e4bd7b',metrics=[('Gained',gain),('Per minute',minute),('Per hour',hourly)],
            footer=f'ETA {eta}',status=status,compact_note=note,
            basis='',clock=clock,progress=progress)
        if not raw:
            exp['raw_hour']=f'{prefix}{hour:+,.0f} EXP/hr' if hour is not None else '— EXP/hr'
        if self.display_mode=='both' and hour is not None:
            exp['raw_gain']=f"{prefix}{totals['exp']:+,.0f} EXP"
        pickups=self.mesos;meso_rate=values['meso_rate']
        meso_status=('Paused' if held else self.pickup_waiting() if self.pickup_issue or not pickups.fresh(now) else 'Watching pickup messages')
        covered=self.pickup_covered_since is not None and now-self.pickup_covered_since>=PICKUP_COVER_NOTICE_DELAY
        total=f"{values['meso_gain']:+,}" if values['meso_observed'] else '—'
        last=values['last_pickup'];last_text=f'Last pickup: +{last:,}' if last is not None else 'Last pickup: —'
        meso=dict(key='meso-gain',kind='tracking',name='Meso gained',text=total,color='#b7d4a9',
            metrics=[('Picked up',total),('Per minute',f'{meso_rate:+,.0f}' if meso_rate is not None else '—'),
                     ('Per hour',f'{meso_rate*60:+,.0f}' if meso_rate is not None else '—')],footer=last_text,
            status=meso_status,compact_note='Paused' if held else 'Log covered' if covered else '',
            basis='',clock=clock,progress='')
        if not include_pickups:
            return [exp, meso]
        receipt = pickups.last_item
        item = pickups.catalog_item(receipt) if receipt else None
        pickup = dict(key=PICKUP_KEY, kind='pickup',
                      text=f'{pickups.item_count:,}' if pickups.observed else '—',
                      name=item.name if item else receipt.name if receipt else '',
                      receipt_id=receipt.identity if receipt else None,
                      quantity=f'×{receipt.quantity:,}' if receipt else '',
                      item_id=item.game_id if item else None)
        return [pickup, exp, meso]

    def set_pickup_catalog(self, catalog):
        if self.mesos.catalog is catalog:
            return
        self.mesos.set_catalog(catalog)
        if self.rendered_numbers is not None:
            self.refresh_pickup_card(self.rendered_numbers)
        for details in (self.pickup_details, self.saved_pickup_details):
            if details is not None:
                details.catalog_changed()

    def refresh_pickup_card(self, values):
        quantity = values['item_quantity']
        self.items_count.setText('—' if quantity is None else f'{quantity:,}')
        receipt = values['last_item']
        self.latest_pickup.present(receipt, self.mesos.catalog_item(receipt) if receipt is not None else None)

    def open_item_pickups(self):
        if self.pickup_details is None:
            from .experience_widgets import PickupDetails
            self.pickup_details = PickupDetails(self, self.pickup_media, self.mesos.catalog_item,
                                                image_scope='training-live-pickups')
        self.refresh_live_pickups()
        self.pickup_details.open()

    def refresh_live_pickups(self):
        self._pickup_details_revision = self.mesos.item_revision, self.mesos.observed
        quantity = self.mesos.item_count if self.mesos.observed else None
        self.pickup_details.present(self.mesos.items.values(), quantity)

    def selected_history_run(self):
        row = self.table.currentRow()
        return self.history_records[row] if 0 <= row < len(self.history_records) else None

    def update_history_item_button(self):
        run = self.selected_history_run()
        self.history_items_button.setEnabled(bool(run and run.get('item_quantity') is not None))

    def open_journal(self):
        if not self.history:return
        if self.journal is None:
            from .drop_journal import DropJournal
            self.journal=DropJournal(self.history_dialog)
        self.journal.present(self.history,self.journal_store)

    def open_saved_pickups(self):
        run = self.selected_history_run()
        if not run or not self.history or run.get('item_quantity') is None:
            return
        try:
            pickups = self.history.pickups(run['id'])
        except (OSError, sqlite3.Error, ValueError) as error:
            self.storage_error = 'Could not read saved item pickups: ' + str(error)
            self.refresh()
            return
        if not isinstance(pickups, list):
            return
        if self.saved_pickup_details is None:
            from .experience_widgets import PickupDetails
            self.saved_pickup_details = PickupDetails(self.history_dialog, self.pickup_media, self.mesos.catalog_item,
                                                      image_scope='training-saved-pickups')
        items = (ItemReceipt.parse(item) for item in pickups[:PickupTracker.MAX_ITEM_TYPES])
        self.saved_pickup_details.present((item for item in items if item), run.get('item_quantity'))
        self.saved_pickup_details.open()

    def refresh_history(self, *_):
        if not self.history:
            return
        try:
            rows = self.history.rows(include_items=False)
        except (OSError, sqlite3.Error, ValueError) as error:
            self.storage_error = "Could not read session history: " + str(error)
            return
        selected = self.filter.currentData()
        characters = sorted({row["character"] for row in rows if row["character"]})
        self.filter.blockSignals(True)
        self.filter.clear()
        self.filter.addItem("All characters", "")
        for name in characters:
            self.filter.addItem(name, name)
        self.filter.setCurrentIndex(max(0, self.filter.findData(selected)))
        self.filter.blockSignals(False)
        selected=self.filter.currentData()
        rows = [row for row in rows if not selected or row["character"] == selected]
        raw = self.display_mode == "raw"
        maps = compare_maps(rows, raw)
        self.comparisons = maps
        self.refresh_best()
        self.history_button.setText(f"History · {len(rows)}" if rows else "History")
        self.export_button.setEnabled(bool(rows))
        self.export_button.setToolTip("Export all saved sessions")
        comparing = self.compare_button.isChecked()
        self.history_items_button.setVisible(not comparing)
        self.compare_button.setText("Sessions" if comparing else "Compare maps")
        self.history_records = [] if comparing else rows
        self.table.clearContents()
        if comparing:
            self.show_comparisons(maps,raw)
            return
        self.history_hint.setText("Hover a session for notes and map comparison eligibility.")
        self.table.setRowCount(len(rows))
        from .experience_widgets import history_headers
        history_headers(self)

        for index, row in enumerate(rows):
            rate = row["progress"]/row["seconds"]*60 if row["seconds"] else 0
            raw_seconds = row.get('raw_exp_seconds')
            if raw_seconds is None:
                raw_seconds = row['seconds']
            raw_rate = row['exp'] / raw_seconds * 60 if raw_seconds else 0
            raw_prefix = "≈" if row["approximate_exp"] else ""
            date = datetime.fromtimestamp(row["started"]).strftime("%b %d %H:%M")
            values = [f"{row['map_name']}\n{date}", str(row["start_level"]) + (f"→{row['end_level']}" if row["end_level"] != row["start_level"] else ""),
                      duration_text(row.get('session_seconds') if row.get('session_seconds') is not None else row['seconds']),(f"{raw_prefix}{row['exp']:+,.0f}" if self.display_mode=="raw" else f"{row['progress']:+.2f}%"),
                      (f"{raw_prefix}{raw_rate:,.0f}" if self.display_mode=="raw" else f"{rate:+.2f}%"),
                      f"{row['mesos']:+,}" if row.get('mesos') is not None else '—']
            tip = (f"{row['character']} · {row['job']}\n{row['notes']}\n{row['reason']} · {row['gaps']} EXP gap(s)\n"
                   + pickup_history_note(row))
            tip += '\nMap comparison · ' + (excluded(row, raw) or 'Included')
            if row.get('raw_exp_gaps'):
                tip += f"\n{row['raw_exp_gaps']} EXP interval(s) measured in percentage only"
            if row.get('item_quantity') is not None:
                tip += f"\n{row['item_quantity']:,} items picked up"
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(tip)
                self.table.setItem(index, column, item)
            self.table.setRowHeight(index, 44)
        self.update_history_item_button()

    def refresh_best(self):
        current = self.tracker.current
        matches = [m for m in getattr(self,'comparisons',()) if current
                   and (m.character,m.level)==(current.character,current.level)]
        self.best.setVisible(bool(matches))
        if not matches:
            self.best.clear()
            self.best.setToolTip('')
            return
        def summary(m):
            value = f'{m.exp_minute:,.0f} EXP' if self.display_mode=='raw' else f'{m.exp_minute:+.2f}%'
            return f'{m.name} · {value}/min · {m.count} ' + ('runs' if m.count!=1 else 'run')
        self.best.setText('Best median · ' + summary(matches[0]))
        self.best.setToolTip('History → Compare maps\n' + '\n'.join(summary(m) for m in matches[:10]))

    def show_comparisons(self, maps, raw):
        self.history_hint.setText(('Median rates per minute. ' if maps else 'No comparable sessions yet. ')
            + 'Includes named maps with 2+ measured minutes at one level and uninterrupted EXP readings. '
            + 'Pickup rates exclude wallet history.')
        self.table.setRowCount(len(maps))
        self.table.setHorizontalHeaderLabels(['Map / character','Level','Runs','Time',
                                             'EXP/min' if raw else '%/min','Per min'])
        self.table.horizontalHeaderItem(5).setToolTip('Median meso pickups per minute')
        for index, entry in enumerate(maps):
            rate=f'{entry.exp_minute:,.0f}' if raw else f'{entry.exp_minute:+.2f}%'
            pickup=f'{entry.mesos_minute:,.0f}' if entry.mesos_minute is not None else '—'
            values=(entry.name+'\n'+entry.character,str(entry.level),str(entry.count),
                    duration_text(entry.seconds),rate,pickup)
            for column, value in enumerate(values):
                item=QTableWidgetItem(value)
                item.setToolTip(f'{entry.name} · {entry.character} · Lv. {entry.level}\n'
                                f'Runs with measured pickups · {entry.pickup_count} of {entry.count}')
                self.table.setItem(index,column,item)
            self.table.setRowHeight(index,44)
        self.update_history_item_button()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export training sessions", "lupin-sessions.csv", "CSV files (*.csv)")
        if path and self.history:
            try:
                self.history.export(path)
            except (OSError, sqlite3.Error) as error:
                self.storage_error = "Export failed: " + str(error)
                self.refresh()

    def close_session(self):
        if self.journal is not None:
            self.journal.job.close()
            self.journal.close()
        for details in (self.pickup_details, self.saved_pickup_details):
            if details is not None:
                details.close()
        self.finish_watch('App closed')

    def finish_watch(self, reason):
        has_pickups = bool(self.mesos.segment_gain or self.mesos.segment_item_count)
        run = self.tracker.finish(reason, has_pickups=has_pickups)
        if run is None and self.requested and self.mesos.segment_observed:
            import uuid
            reading=self.tracker.current
            self.tracker.completed.append(Run(uuid.uuid4().hex,self.watch_epoch,
                reading.character if reading else '', reading.job if reading else '',
                self.map_input.text().strip() or self.tracker.map_name or 'Unlabelled map',self.notes.text().strip(),
                reading.level if reading else 0,reading.level if reading else 0,
                seconds=self.mesos.seconds,reason=reason,identity_key=reading.identity_key if reading else ''))
        self.persist_completed(final=True)
