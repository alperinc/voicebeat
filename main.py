import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

from ui.icons import load_fonts
from ui.main_window import MainWindow

INSTANCE_KEY = "VoiceBeat-single-instance"


def _already_running() -> bool:
    """If Voice Beat is already open, ask it to come to the front and report True.

    Two copies would both grab the mic and both register the same global shortcuts
    (one key press would then play sounds from both soundboards)."""
    import time
    if "--restart" in sys.argv:          # theme/language restart: wait for the old window to close
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            probe = QLocalSocket(); probe.connectToServer(INSTANCE_KEY)
            if not probe.waitForConnected(150):
                return False
            probe.abort(); time.sleep(0.2)
    sock = QLocalSocket()
    sock.connectToServer(INSTANCE_KEY)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.waitForBytesWritten(300)
        sock.disconnectFromServer()
        return True
    return False


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Voice Beat")
    if _already_running():
        return 0
    family = load_fonts()
    app.setFont(QFont(family, 9))
    window = MainWindow(family)

    QLocalServer.removeServer(INSTANCE_KEY)   # clear a stale name left by a crash
    server = QLocalServer(app)
    server.listen(INSTANCE_KEY)
    server.newConnection.connect(lambda: (server.nextPendingConnection(), window._bring_to_front()))

    if window._settings.start_minimized:
        window.showMinimized()
    else:
        window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
