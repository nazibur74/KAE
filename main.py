import sys

from PySide6.QtWidgets import QApplication

from kae.ui import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("KAE")
    win = MainWindow(minimized="--minimized" in sys.argv)  # noqa: F841 (keep reference)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
