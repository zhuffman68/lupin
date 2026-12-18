"""Remember only the normal window size; display changes cannot strand it."""
from PySide6.QtCore import QPoint,QSize, QTimer
from PySide6.QtWidgets import QApplication

DEFAULT_SIZE = QSize(520, 1048)  # Reference size on a bare 1920 × 1080 desktop.
FRAME_RESERVE = 32
OLD_DEFAULT = (520/1920, 840/1080)


def relative_size(screen,fractions=None):
    # QScreen uses logical coordinates on both platforms: the OS applies DPI
    # once, rather than scaling the application size for a second time.
    geometry=screen.geometry()
    if fractions is None:
        return QSize(round(geometry.width()*DEFAULT_SIZE.width()/1920),
                     max(1,screen.availableGeometry().height()-FRAME_RESERVE))
    return QSize(round(geometry.width()*fractions[0]),round(geometry.height()*fractions[1]))


def valid_fractions(value):
    return (isinstance(value,(list,tuple)) and len(value)==2
            and all(type(n) in (int,float) and .05<=n<=1 for n in value))


def fills_work_area(size, screen):
    """A restored/maximized desktop size is not a useful compact-panel preference."""
    if screen is None or not size.isValid():
        return False
    available = screen.availableGeometry().size()
    return size.width() >= available.width() * .95 and size.height() >= available.height() * .90


def restore(window, settings):
    screens = QApplication.screens()
    screen = next((s for s in screens if s.name() == settings.value('window-screen', '')),
                  QApplication.primaryScreen())
    available = screen.availableGeometry().size()
    cap = QSize(max(1, available.width()-24), max(1, available.height()-32))
    window.setMinimumSize(min(460, cap.width()), min(560, cap.height()))
    saved = settings.value('window-size', None)
    fractions=settings.value('window-size-fractions',None)
    if valid_fractions(fractions):
        desired=relative_size(screen,fractions)
        old_default=all(abs(a-b)<.001 for a,b in zip(fractions,OLD_DEFAULT))
        fit=settings.value('window-fit-height',None)
        if fit in (True,'true') or (fit is None and old_default):
            desired.setHeight(cap.height())
    elif isinstance(saved,QSize) and saved.isValid() and saved not in (QSize(509,829),QSize(509,835),QSize(520,840)):
        desired=saved
    else:desired=relative_size(screen)
    size = desired.expandedTo(window.minimumSize()).boundedTo(cap)
    if fills_work_area(size, screen):
        size = relative_size(screen).expandedTo(window.minimumSize()).boundedTo(cap)
    window.resize(size)
    geometry=screen.availableGeometry()
    position=settings.value('window-position-fractions',None)
    if isinstance(position,(list,tuple)) and len(position)==2 and all(type(n) in (int,float) and 0<=n<=1 for n in position):
        offset=QPoint(round((geometry.width()-size.width())*position[0]),round(max(0,geometry.height()-size.height()-32)*position[1]))
        window.move(geometry.topLeft()+offset)
    else:window.move(geometry.right()-size.width()-23,geometry.top()+min(48,max(0,geometry.height()-size.height()-32)))
    window._normal_size = size
    window._normal_position=window.pos()
    window._size_timer = QTimer(window)
    window._size_timer.setSingleShot(True)
    window._size_timer.setInterval(400)
    window._size_timer.timeout.connect(lambda: save(window, settings))


def reset(window):
    """Restore the full usable height on the current screen, preserving the side."""
    screen = window.screen()
    area = screen.availableGeometry()
    size = relative_size(screen).expandedTo(window.minimumSize())
    size.setWidth(min(size.width(), max(1, area.width()-24)))
    x = min(max(window.x(), area.left()), area.right()+1-size.width())
    window.resize(size)
    window.move(x,area.top())
    remember(window)


def remember(window):
    if not hasattr(window, '_size_timer') or window.isMaximized() or window.isMinimized() or window.isFullScreen():
        return
    if fills_work_area(window.size(), window.screen()):
        return
    window._normal_size = window.size()
    window._normal_position=window.pos()
    window._size_timer.start()


def save(window, settings):
    size = getattr(window, '_normal_size', None)
    if size is None or fills_work_area(size, window.screen()):return
    settings.setValue('window-size', size)
    if window.screen():
        settings.setValue('window-fit-height', size.height() == relative_size(window.screen()).height())
        geometry=window.screen().availableGeometry();position=getattr(window,'_normal_position',window.pos())
        settings.setValue('window-position-fractions',[
            max(0,min(1,(position.x()-geometry.x())/max(1,geometry.width()-size.width()))),
            max(0,min(1,(position.y()-geometry.y())/max(1,geometry.height()-size.height()-32)))])
        screen=window.screen();settings.setValue('window-screen',screen.name())
        geometry=screen.geometry()
        settings.setValue('window-size-fractions',[size.width()/geometry.width(),size.height()/geometry.height()])
