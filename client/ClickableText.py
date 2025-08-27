from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPainter, QFont
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import pyqtSignal

class ClickableText(QWidget):
    def __init__(self, text="", dark_theme=False, parent=None):
        super().__init__(parent)
        self.text = text
        self.dark_theme = dark_theme
        self.hovered = False
        self.setFont(QFont("Arial", 12))
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if self.dark_theme:
            main_color = QColor("#7B81E8")
            hover_color = QColor("#A1A6FF")
        else:
            main_color = QColor("#4B51B5")
            hover_color = QColor("#6A70E5") 

        color = hover_color if self.hovered else main_color
        painter.setPen(color)

        font = painter.font()
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignCenter, self.text)

    def enterEvent(self, event):
        self.hovered = True
        self.update()

    def leaveEvent(self, event):
        self.hovered = False
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()

    def sizeHint(self):
        fm = self.fontMetrics()
        return fm.size(Qt.TextSingleLine, self.text)

    def toggle_theme(self):
        self.dark_theme = not self.dark_theme
        self.update()


    clicked = pyqtSignal()