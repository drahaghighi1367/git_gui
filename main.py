# E:/git_gui/main.py
import sys
from PySide6.QtWidgets import QApplication
from src.main_window import MainWindow
from src.styles import MODERN_DARK_THEME

def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(MODERN_DARK_THEME)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()