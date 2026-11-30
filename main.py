import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from ui.icons import load_fonts
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Voice Beat")
    family = load_fonts()
    app.setFont(QFont(family, 9))
    window = MainWindow(family)
    if window._settings.start_minimized:
        window.showMinimized()
    else:
        window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
