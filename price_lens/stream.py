"""One reusable OS sharing session, with bounded local-only frame delivery."""
import json
import os
from pathlib import Path
import struct
import sys
import time
from math import isfinite

from PySide6.QtCore import QObject, QLockFile, QProcess, QRect, QStandardPaths, QTimer, Signal, Slot
from shiboken6 import isValid
from PySide6.QtGui import QImage
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from .pickup_transport import PickupRegions, packed_tiles
from .pickup_cadence import PickupCadence, QUIET, RATES, extra_due
from .platform_paths import cache_directory, capture_socket_name, capture_lock_path
from .capture_platform import uses_system_picker, screen_for_rectangle

NORMAL_INTERVAL = .15
TRACKING_INTERVAL = .10

MAX_FRAME_PIXELS = 16_777_216
MAX_FRAME_BUFFER = MAX_FRAME_PIXELS * 4 + 4096


def socket_name():
    return capture_socket_name()


def screen_region(image, screen, desktop):
    """A workspace is cropped to the selected monitor; a shared monitor passes through."""
    if image.isNull():
        return QRect()
    workspace_ratio = desktop.width() / desktop.height()
    if abs(image.width() / image.height() - workspace_ratio) < 0.01:
        region = screen.translated(-desktop.x(), -desktop.y())
        sx, sy = image.width() / desktop.width(), image.height() / desktop.height()
        return QRect(round(region.x()*sx),round(region.y()*sy),round(region.width()*sx),round(region.height()*sy))
    return image.rect()


def screen_pixels(image, screen, desktop):
    region=screen_region(image,screen,desktop)
    return image if region==image.rect() else image.copy(region)


class StreamClient(QObject):
    frame = Signal(QImage, float)
    pickup = Signal(object, object, float)
    status = Signal(str)

    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root = Path(root)
        self.socket = QLocalSocket(self)
        self.socket.connected.connect(self.connected)
        self.socket.readyRead.connect(self.receive)
        self.socket.errorOccurred.connect(self.connection_error)
        # Set the bound once: changing a named-pipe read limit while a large
        # frame is in flight can suspend Qt's Windows pipe reader. Qt allocates
        # this buffer as bytes arrive, rather than reserving the whole limit.
        self.socket.setReadBufferSize(MAX_FRAME_BUFFER)
        self.pickup_request = None
        self.pickup_context = None
        self.pickup_revision = 0
        self.pending_pickup = None
        self.cadence = PickupCadence()
        self.delivery_interval = NORMAL_INTERVAL
        self.next_delivery = 0.0
        self.delivery_timer = QTimer(self)
        self.delivery_timer.setSingleShot(True)
        self.delivery_timer.timeout.connect(self.deliver_pending)
        self.pending_frame = None
        # Only a helper that actually cropped a workspace can vouch for
        # the output position. Older helpers have no crop metadata.
        self.workspace_cropped = None
        self.header_size = None
        self.metadata = None
        self.next_delivery = 0.0
        self.subscription = None
        self.active = False
        self.paused = False
        self.launched = False
        self.retry_timer = QTimer(self)
        self.retry_timer.setInterval(100)
        self.retry_timer.timeout.connect(self.connect)
        self.connect_timer = QTimer(self)
        self.connect_timer.setSingleShot(True)
        self.connect_timer.setInterval(10000)
        self.connect_timer.timeout.connect(self.connection_timed_out)
        self.launcher = QProcess(self)

    def start(self, screen, desktop):
        self.configure_pickups()
        self.pending_frame = self.pending_pickup = None
        self.workspace_cropped = None
        self.paused = False
        self.subscription = {"screen": list(screen.getRect()), "desktop": list(desktop.getRect()), "paused": False,
                             "maximum_fps":max(1,min(10,1/max(.1,self.delivery_interval)))}
        self.active = True
        if self.socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            self.send_subscription()
            return
        self.launched = False
        self.retry_timer.start()
        self.connect_timer.start()
        self.connect()

    def connect(self):
        if not self.active:
            return
        state = self.socket.state()
        if state == QLocalSocket.LocalSocketState.ConnectedState:
            self.retry_timer.stop()
            return
        if state == QLocalSocket.LocalSocketState.ConnectingState:
            return
        self.socket.abort()
        self.socket.connectToServer(socket_name())

    def connection_error(self, error):
        if self.active and not self.launched:
            self.launched = True
            # A lock in the server prevents simultaneous launchers creating extra
            # sharing sessions. A running server is reused across a UI restart.
            self.launcher.setProgram(sys.executable)
            self.launcher.setArguments(["-B", "-m", "price_lens.stream"])
            self.launcher.setWorkingDirectory(str(self.root))
            log_dir = cache_directory()
            log_path = log_dir / "stream.log"
            # Bound persistent diagnostics; ordinary capture produces little output.
            if log_path.exists() and log_path.stat().st_size > 1024 * 1024:
                log_path.replace(log_dir / "stream.previous.log")
            self.launcher.setStandardOutputFile(str(log_path))
            self.launcher.setStandardErrorFile(str(log_path))
            result = self.launcher.startDetached()
            started = result[0] if isinstance(result, tuple) else result
            if not started:
                self.stop()
                self.status.emit("OS capture: The screen-sharing helper could not start. Open Connection details for diagnostics.")

    def connection_timed_out(self):
        if self.active and self.socket.state() != QLocalSocket.LocalSocketState.ConnectedState:
            self.stop()
            self.status.emit("OS capture: The screen-sharing helper did not connect. Open Connection details for diagnostics.")

    def connected(self):
        self.retry_timer.stop()
        self.connect_timer.stop()
        self.header_size = None
        self.metadata = None
        self.next_delivery = 0.0
        self.pending_frame = self.pending_pickup = None
        self.workspace_cropped = None
        self.send_subscription()

    def send_subscription(self):
        self.socket.write((json.dumps(self.subscription) + "\n").encode())
        self.status.emit("OS sharing session connected • full workspace is supported"
                         if uses_system_picker() else "Display capture connected")

    def receive(self):
        while True:
            if self.header_size is None:
                if self.socket.bytesAvailable() < 4:
                    break
                self.header_size = struct.unpack("!I", bytes(self.socket.read(4)))[0]
                if self.header_size > 4096:
                    self.status.emit("Invalid local capture header")
                    self.stop()
                    return
            if self.metadata is None:
                if self.socket.bytesAvailable() < self.header_size:
                    break
                self.metadata = json.loads(bytes(self.socket.read(self.header_size)))
                if self.metadata.get("error"):
                    self.status.emit(self.metadata["error"])
                    self.header_size = self.metadata = None
                    continue
                if 'pickup' in self.metadata:
                    size=self.metadata.get('bytes')
                    if type(size) is not int or not 0<size<=1_200_000:
                        self.stop()
                        return
                width, height = self.metadata.get("width",0), self.metadata.get("height",0)
                if 'pickup' not in self.metadata and not (0 < width <= 16384 and 0 < height <= 16384 and width * height <= MAX_FRAME_PIXELS):
                    self.status.emit("Capture dimensions exceed limit")
                    self.stop()
                    return
            if 'pickup' in self.metadata:
                size=self.metadata['bytes']
                if self.socket.bytesAvailable()<size:
                    break
                packet=self.metadata
                self.header_size=self.metadata=None
                pixels=self.socket.read(size)
                if self.pending_frame is None:
                    self.deliver_pickup(packet,pixels)
                else:
                    # A throttled full frame must establish its guards first.
                    # Keep just its following sample until that frame is sent.
                    self.pending_pickup=packet,pixels
                continue
            size = self.metadata["width"] * self.metadata["height"] * 4
            if self.socket.bytesAvailable() < size:
                break
            pixels = self.socket.read(size)
            captured_at = self.metadata["captured_at"]
            wrong_monitor = self.metadata.get("screen") is not None and self.metadata["screen"] != self.subscription["screen"]
            dimensions=(self.metadata['width'],self.metadata['height'])
            cropped = self.metadata.get("workspace_cropped") if sys.platform == "linux" else None
            self.header_size = self.metadata = None
            if self.active and not self.paused and not wrong_monitor:
                # Display and shop work always use the newest full frame. A
                # brief receipt can disappear between two GUI deliveries.
                crop_flag = cropped if type(cropped) is bool else None
                if self.pending_frame and self.pickup_request:
                    self.offer_displaced_pickup(dimensions, captured_at, crop_flag)
                self.pending_pickup=None
                self.pending_frame = pixels, dimensions, captured_at, crop_flag, self.pickup_request
        self.deliver_pending()

    def offer_displaced_pickup(self, dimensions, newer_at, crop_flag):
        """Salvage only same-plan pickup tiles when a newer display frame overtakes one."""
        pixels, size, at, cropped, plan = self.pending_frame
        if (plan is not self.pickup_request or size != dimensions or size != plan.dimensions
                or cropped != self.workspace_cropped or cropped != crop_flag
                or not 0 < newer_at - at < .15 or not 0 <= time.monotonic() - at < .15):
            return
        # The borrowed image never leaves this call. Copy the verified
        # regions only, retaining their own HUD and identity pixels. These
        # go through PixelReader's regular intermediate admission checks.
        image = QImage(memoryview(pixels), *size, QImage.Format.Format_RGBA8888)
        if image.isNull():
            return
        self.pickup.emit(self.pickup_context, [image.copy(box) for box in plan.boxes], at)
        if self.pending_pickup and self.pickup_request is plan:
            packet, data = self.pending_pickup
            stamp = packet.get('captured_at')
            if type(stamp) in (int, float) and at < stamp < newer_at:
                self.deliver_pickup(packet, data)

    def deliver_pickup(self,packet,pixels):
        plan=self.pickup_request
        if (self.active and not self.paused and plan and packet['pickup']==plan.revision
                and type(packet.get('captured_at')) in (int,float)):
            tiles=plan.unpack(pixels)
            if tiles:
                self.pickup.emit(self.pickup_context,tiles,packet['captured_at'])

    def deliver_pending(self):
        # Drain incoming packets immediately and keep one newest frame. Applying
        # the display interval to socket reads queues old images on Windows.
        if self.pending_frame is None:return
        delay = self.next_delivery - time.monotonic()
        if delay > 0:
            if not self.delivery_timer.isActive():
                self.delivery_timer.start(max(1, round(delay * 1000)))
            return
        packet = self.pending_frame
        sample = self.pending_pickup
        self.pending_frame = self.pending_pickup = None
        self.delivery_timer.stop()
        self.next_delivery = time.monotonic() + self.delivery_interval
        if self.active and not self.paused:
            pixels, dimensions, captured_at, cropped, _plan = packet
            image=QImage(memoryview(pixels),*dimensions,QImage.Format.Format_RGBA8888).copy()
            self.workspace_cropped = cropped
            self.frame.emit(image,captured_at)
            if sample:self.deliver_pickup(*sample)

    def configure_pickups(self, context=None, dimensions=None, boxes=None):
        if context==self.pickup_context:
            return
        self.pending_pickup=None
        self.cadence=PickupCadence()
        self.pickup_revision+=1
        request = None
        if context is not None and self.active and not self.paused and self.delivery_interval==TRACKING_INTERVAL:
            request=dict(revision=self.pickup_revision,dimensions=list(dimensions),
                         boxes=[list(box.getRect()) for box in boxes])
        self.pickup_request=PickupRegions.parse(request)
        self.pickup_context=context if self.pickup_request else None
        if self.subscription is not None:
            update={'pickup_regions':request if self.pickup_request else None}
            self.subscription.update(update)
            if self.active and self.socket.state()==QLocalSocket.LocalSocketState.ConnectedState:
                self.socket.write((json.dumps(update)+'\n').encode())

    def pickup_activity(self, payload, at_ms, backlog, age_ms):
        if not self.pickup_request or not self.active or self.paused:
            return
        before = self.cadence.rate
        rate = self.cadence.observe(payload,at_ms / 1000,backlog=backlog,age_ms=age_ms)
        if before != rate and self.socket.state()==QLocalSocket.LocalSocketState.ConnectedState:
            update=dict(pickup_fps=rate,pickup_revision=self.pickup_request.revision)
            self.socket.write((json.dumps(update)+'\n').encode())

    def set_pickup_sampling(self, enabled):
        """Request more distinct frames only during a running Training session."""
        if not enabled:self.configure_pickups()
        interval = TRACKING_INTERVAL if enabled else NORMAL_INTERVAL
        if interval == self.delivery_interval:
            return
        self.delivery_interval = interval
        if self.subscription is None:
            return
        rate = 1 / interval
        self.subscription["maximum_fps"] = rate
        if self.active and self.socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            # Existing helpers apply a rate update with a pause-state command.
            # Never send a display selection or restart the sharing session.
            update = {"maximum_fps": rate, "paused": self.paused}
            self.socket.write((json.dumps(update) + "\n").encode())

    def set_paused(self, paused):
        self.paused = paused
        if paused:
            self.pending_frame = None
            self.configure_pickups()
        if self.subscription is not None:
            self.subscription["paused"] = paused
        if self.socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            self.socket.write((json.dumps({"paused": paused}) + "\n").encode())

    def stop(self, keep_session=False):
        self.active = False
        self.pending_frame = self.pending_pickup = None
        self.workspace_cropped = None
        self.retry_timer.stop()
        self.connect_timer.stop()
        self.delivery_timer.stop()
        self.launched = False
        if self.socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            if not keep_session:
                self.socket.write(b'{"stop":true}\n')
                self.socket.flush()
                self.socket.waitForBytesWritten(100)
            self.socket.disconnectFromServer()


class CaptureServer(QObject):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self.accept)
        self.clients = {}
        self.client_rates={}
        self.pickup_regions={}
        self.full_at={}
        self.last_extra={}
        self.pickup_rates={}
        self.paused_clients = set()
        self.closing = False
        self.last_frame = 0.0
        self.session = None
        self.sink = None
        if sys.platform == "win32":
            from .windows_capture import WindowsDesktopCapture
            self.capture = WindowsDesktopCapture(app, self.has_frame_demand, self)
            self.capture.image_ready.connect(self.on_image)
            self.capture.extra_grab=self.windows_pickup
        else:
            from PySide6.QtMultimedia import QMediaCaptureSession, QScreenCapture, QVideoSink
            self.session = QMediaCaptureSession(self)
            self.capture = QScreenCapture(self)
            self.sink = QVideoSink(self)
            self.session.setScreenCapture(self.capture)
            self.session.setVideoSink(self.sink)
            self.sink.videoFrameChanged.connect(self.on_frame)
        if hasattr(self.capture, "setMaximumFrameRate"):
            self.capture.setMaximumFrameRate(10.0)
        self.capture.errorOccurred.connect(self.error)
        self.idle = QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.setInterval(60000)
        self.idle.timeout.connect(app.quit)
        QLocalServer.removeServer(socket_name())
        if not self.server.listen(socket_name()):
            raise RuntimeError(self.server.errorString())
        self.idle.start()

    def accept(self):
        socket = self.server.nextPendingConnection()
        self.clients[socket] = None
        self.client_rates[socket]=10.0
        self.idle.stop()
        socket.readyRead.connect(self.client_ready)
        socket.disconnected.connect(self.client_disconnected)

    @Slot()
    def client_ready(self):
        socket = self.sender()
        if not self.closing and socket in self.clients and isValid(socket):
            self.command(socket)

    @Slot()
    def client_disconnected(self):
        socket = self.sender()
        if not self.closing and socket in self.clients:
            self.disconnect(socket)

    def command(self, socket):
        while socket.canReadLine():
            data = json.loads(bytes(socket.readLine()))
            if 'screen' in data or data.get('paused') or 'pickup_regions' in data:
                self.pickup_regions.pop(socket,None)
                self.pickup_rates.pop(socket,None)
                self.last_extra.pop(socket,None)
                regions=PickupRegions.parse(data.get('pickup_regions'))
                if regions and not data.get('paused'):
                    self.pickup_regions[socket]=regions
                if 'screen' in data:
                    self.full_at.pop(socket,None)
                self.update_frame_rate()
            requested=data.get('pickup_fps')
            if (type(requested) is int and requested in RATES and self.fast_client(socket)
                    and data.get('pickup_revision')==self.pickup_regions[socket].revision):
                self.pickup_rates[socket]=requested
                if sys.platform!='win32':
                    self.update_frame_rate()
            rate=data.get('maximum_fps')
            if type(rate) in (int,float) and isfinite(rate) and 1<=rate<=10:self.client_rates[socket]=float(rate)
            if data.get("stop"):
                self.capture.stop()
                self.app.quit()
                return
            if "paused" in data:
                if data["paused"]:
                    self.paused_clients.add(socket)
                else:
                    self.paused_clients.discard(socket)
                self.update_frame_rate()
            if "screen" in data and "desktop" in data:
                target = QRect(*data["screen"])
                screen = screen_for_rectangle(self.app.screens(), target)
                if screen is None:
                    self.clients[socket] = None
                    self.send(socket, {"error": "OS capture: The selected display is no longer available. Choose a connected display and start reading again."})
                    return
                self.clients[socket] = (target, QRect(*data["desktop"]))
                self.update_frame_rate()
                if not self.capture.isActive():
                    # Constructor errors happen before errorOccurred is wired.
                    error = self.capture.error()
                    if getattr(error, "value", error):
                        self.send(socket, {"error": "OS capture: " + self.capture.errorString()})
                        return
                    # Set a valid OS screen before starting. The sharing portal
                    # still chooses the actual source and can return a workspace.
                    self.capture.setScreen(screen)
                    self.capture.start()
                elif sys.platform != "linux":
                    self.capture.setScreen(screen)

    def disconnect(self, socket):
        self.clients.pop(socket, None)
        self.client_rates.pop(socket,None)
        self.pickup_regions.pop(socket,None)
        self.full_at.pop(socket,None)
        self.pickup_rates.pop(socket,None)
        self.last_extra.pop(socket,None)
        self.paused_clients.discard(socket)
        self.update_frame_rate()
        if isValid(socket):
            socket.deleteLater()
        if not self.clients:
            # An intentional UI handoff can reconnect without another OS picker.
            self.idle.start()

    def update_frame_rate(self):
        if self.closing:
            return
        if hasattr(self.capture, "setMaximumFrameRate"):
            paused = bool(self.clients) and all(socket in self.paused_clients for socket in self.clients)
            rates=[self.client_rates.get(socket,10.0) for socket,target in self.clients.items() if target and socket not in self.paused_clients]
            high=max((self.pickup_rates.get(s,QUIET) for s in self.pickup_regions if self.fast_client(s)),default=0)
            rate=max(20,high) if high and sys.platform!='win32' else max(rates,default=10.0)
            self.capture.setMaximumFrameRate(1.0 if paused else rate)
        if hasattr(self.capture, "setPaused"):
            self.capture.setPaused(not self.clients or all(socket in self.paused_clients for socket in self.clients))

    def has_frame_demand(self):
        return not self.closing and any(target and not socket.bytesToWrite() and socket not in self.paused_clients
                                        for socket, target in self.clients.items())

    @staticmethod
    def send(socket, metadata, pixels=None):
        # PySide advertises a memoryview overload, but Qt 6.11 rejects QImage's
        # constBits view. Materialize bytes before writing any part of the packet.
        payload = bytes(pixels) if pixels is not None else None
        encoded = json.dumps(metadata, separators=(",", ":")).encode()
        socket.write(struct.pack("!I", len(encoded)))
        socket.write(encoded)
        if payload is not None:
            socket.write(payload)

    def error(self, error, description):
        for socket in self.clients:
            self.send(socket, {"error": "OS capture: " + description})

    def fast_client(self, socket):
        return (self.clients.get(socket) and socket not in self.paused_clients
                and self.client_rates.get(socket)==10 and socket in self.pickup_regions)

    def send_tiles(self,socket,image,origin,at):
        regions=self.pickup_regions[socket]
        self.send_tile_bytes(socket,regions,regions.pack(image,origin),at)

    def send_tile_bytes(self,socket,regions,payload,at):
        if payload:
            self.send(socket,dict(pickup=regions.revision,captured_at=at,bytes=len(payload)),payload)
            self.last_extra[socket]=at

    def pickup_due(self,socket,now):
        return (self.fast_client(socket) and not socket.bytesToWrite()
                and extra_due(self.pickup_rates.get(socket,QUIET),
                              now-self.full_at.get(socket,0),now-self.last_extra.get(socket,0)))

    def windows_pickup(self, screen):
        # A single desktop grab keeps all evidence on the same OS frame.
        now=time.monotonic()
        for socket,plan in list(self.pickup_regions.items()):
            if not self.pickup_due(socket,now):
                continue
            target=self.clients[socket][0]
            if (screen.geometry()!=target or screen.devicePixelRatio()!=1
                    or plan.dimensions!=(target.width(),target.height())):
                continue
            rect=QRect()
            for box in plan.boxes:rect=rect.united(box)
            if rect.height()>512 or rect.width()>4096:continue
            image=screen.grabWindow(0,*rect.getRect()).toImage()
            if not image.isNull() and image.size()==rect.size():
                self.send_tiles(socket,image,rect.topLeft(),now)

    def on_frame(self, frame):
        if self.accept_frame():
            self.deliver_image(frame.toImage(),self.last_frame)
            return
        if self.closing or not self.pickup_regions:return
        now=time.monotonic()
        for socket,plan in list(self.pickup_regions.items()):
            if not self.pickup_due(socket,now):continue
            if self.full_at.get(socket)!=self.last_frame:continue
            if sys.platform=='linux':
                payload=packed_tiles(frame,plan,lambda image:screen_region(image,*self.clients[socket]))
                if payload is not None:
                    self.send_tile_bytes(socket,plan,payload,now)
                    continue
            image=frame.toImage()
            if image.isNull():continue
            region=screen_region(image,*self.clients[socket]) if sys.platform=='linux' else image.rect()
            if plan.dimensions!=(region.width(),region.height()):continue
            self.send_tiles(socket,image,-region.topLeft(),now)

    def on_image(self, image):
        if not image.isNull() and self.accept_frame():self.deliver_image(image, self.last_frame)

    def accept_frame(self):
        if self.closing:
            return False
        captured_at = time.monotonic()
        interval=.09 if self.pickup_regions and sys.platform!='win32' else .075
        if captured_at - self.last_frame < interval or not self.has_frame_demand():return False
        self.last_frame = captured_at
        return True

    def deliver_image(self, image, captured_at):
        if image.isNull():return
        for socket, target in list(self.clients.items()):
            if not target or socket.bytesToWrite() or socket in self.paused_clients:
                continue
            # The Linux portal can return a whole workspace. Windows/macOS
            # native QScreenCapture already returns the selected monitor.
            selected = screen_pixels(image, *target) if sys.platform == "linux" else image
            image_region = selected.convertToFormat(QImage.Format.Format_RGBA8888)
            if image_region.isNull():
                continue
            metadata = {"width": image_region.width(), "height": image_region.height(), "captured_at": captured_at,
                        "screen": list(target[0].getRect())}
            if sys.platform == "linux":
                # "screen" echoes the requested target for subscription
                # filtering. The portal may share a different single output
                # of exactly that size, which bypasses workspace cropping.
                metadata["workspace_cropped"] = selected.size() != image.size()
            self.full_at[socket]=captured_at
            self.send(socket, metadata, image_region.constBits())
            if sys.platform=='win32' and self.fast_client(socket):
                self.capture.plan_pickups(self.pickup_rates.get(socket,QUIET))

    def close(self):
        if self.closing:
            return
        self.closing = True
        self.idle.stop()
        self.server.close()
        for socket in list(self.clients):
            if isValid(socket):
                socket.readyRead.disconnect(self.client_ready)
                socket.disconnected.disconnect(self.client_disconnected)
                socket.abort()
                socket.deleteLater()
        self.clients.clear()
        self.paused_clients.clear()
        self.capture.stop()
        if self.session is not None:
            capture = self.session.screenCapture()
            if capture is not None:capture.stop()
            self.session.setScreenCapture(None)
            self.session.setVideoSink(None)


def main():
    from . import APP_NAME, LEGACY_APP_NAME
    from .qt_runtime import configure_qt
    configure_qt()
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName(LEGACY_APP_NAME)
    app.setOrganizationName("LocalTools")
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName("io.github.zhuffman68.ClassicPriceLens")
    lock = QLockFile(capture_lock_path())
    if not lock.tryLock(0):
        return 0
    server = CaptureServer(app)
    result = app.exec()
    server.close()
    lock.unlock()
    return result


if __name__ == "__main__":
    raise SystemExit(main())
