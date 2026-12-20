import argparse
import signal
from pathlib import Path
import sys

from . import APP_NAME, LEGACY_APP_NAME, __version__


def main():
    parser = argparse.ArgumentParser(description="Tools for MapleStory Classic World")
    parser.add_argument("--version", action="version", version=APP_NAME + " " + __version__)
    control_options = parser.add_mutually_exclusive_group()
    control_options.add_argument("--quit", action="store_true", help="Close the running Lupin instance")
    control_options.add_argument("--toggle", action="store_true", help="Toggle reading/overlay in the running instance")
    control_options.add_argument("--minimize", action="store_true", help="Minimize the running panel using its tray preference")
    control_options.add_argument("--prices",action="store_true",help="Toggle price reading without pausing EXP")
    control_options.add_argument("--exp",action="store_true",help="Start, pause or resume EXP tracking")
    parser.add_argument("--self-test", action="store_true", help="Check bundled OCR and overlay IPC without screen capture")
    parser.add_argument("--snapshot", type=Path, help="Read a saved shop screenshot")
    parser.add_argument("--capture", action="store_true", help="Open OS screen-sharing picker on startup")
    parser.add_argument("--kde", action="store_true", help="Use the KDE/Spectacle screenshot fallback")
    parser.add_argument("--cache", type=Path, help="Alternate local SQLite cache")
    args = parser.parse_args()
    from .desktop_environment import restore_desktop_environment
    restore_desktop_environment()
    from .qt_runtime import configure_qt
    configure_qt()
    if args.self_test:
        from .selftest import main as self_test
        return self_test()
    from PySide6.QtCore import QCoreApplication
    from .control import AppControl, request
    command = next((name for name in ('quit','toggle','minimize','prices','exp') if getattr(args,name)), None)
    if command:
        app = QCoreApplication(sys.argv[:1])
        app.setApplicationName(LEGACY_APP_NAME)
        app.setOrganizationName("LocalTools")
        answer = request(command, timeout=30000 if args.quit else 3000)
        if answer is None:
            if command != 'quit':
                return 0
            probe = AppControl()
            if not probe.start():
                return 1
            probe.close()
            return 0
        return 0 if answer else 1
    from PySide6.QtWidgets import QApplication
    from .icons import app_icon
    from .platform_paths import cache_directory,data_directory
    app = QApplication(["classic-price-lens"])
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(LEGACY_APP_NAME)
    app.setOrganizationName("LocalTools")
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("io.github.zhuffman68.ClassicPriceLens")
    root = Path(__file__).resolve().parent.parent
    from .update_startup import StartupReceipt
    from .update_startup_ui import StartupMonitor
    startup=StartupReceipt.take_environment(root,data_directory()/'updates-v1',__version__)
    control = AppControl(app)
    if not control.start():
        if startup:
            startup.report(False,'already-running')
            return 1
        return 0 if request("activate") else 1
    app.setWindowIcon(app_icon(root))
    cache = args.cache or cache_directory() / "prices.sqlite"
    from .http_json import configure_source_pauses
    configure_source_pauses(cache_directory())
    from .kde_window_policy import ensure_kde_window_policy
    ensure_kde_window_policy(app.platformName(), cache_directory())
    try:
        from .ui import LensWindow
        window = LensWindow(root, cache, args.snapshot, args.capture, args.kde)
    except Exception:
        if startup:startup.report(False,'app-startup-failed')
        control.close()
        raise
    window.closed.connect(app.quit)
    def activate():
        if window.closing:
            return
        window.tray.restore()
    control.activate.connect(activate)
    control.quit.connect(window.quit_now)
    control.toggle.connect(window.toggle_capture)
    control.minimize.connect(window.showMinimized)
    control.prices.connect(window.toggle_prices)
    control.exp.connect(window.on_exp_hotkey)
    # window_size restores the saved display and clamps our own window there.
    window.show()
    if startup:
        window.updates.watch_result(startup.job.name)
        window.startup_monitor=StartupMonitor(startup,window)
    signal.signal(signal.SIGTERM, lambda signum, frame: window.quit_now())
    signal.signal(signal.SIGINT, lambda signum, frame: window.quit_now())
    if hasattr(signal, "SIGUSR1"):
        def handoff(signum, frame):
            window.keep_capture = True
            window.quit_now()
        signal.signal(signal.SIGUSR1, handoff)
    try:
        result = app.exec()
        from .process_lifecycle import drain_retired
        drain_retired()
        # Keep installer IPC alive until in-flight network workers have exited.
        # Normal window closure has already stopped capture/OCR/annotations.
        window.service.wait_closed()
        window.updates.pool.shutdown(wait=True,cancel_futures=True)
        window.reference.pool.shutdown(wait=True,cancel_futures=True)
        window.reference.extra.pool.shutdown(wait=True,cancel_futures=True)
        window.reference.sources.pool.shutdown(wait=True,cancel_futures=True)
        window.image_cache.pool.shutdown(wait=True,cancel_futures=True)
        window.reference.geometry.pool.shutdown(wait=True,cancel_futures=True)
        window.reference.market_work.pool.shutdown(wait=True,cancel_futures=True)
        return result
    finally:
        control.close()


if __name__ == "__main__":
    raise SystemExit(main())
