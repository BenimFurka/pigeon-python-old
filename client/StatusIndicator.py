from PyQt5.QtWidgets import QLabel
from PyQt5.QtGui import QPainter, QColor, QPen
from PyQt5.QtCore import Qt, QSize

class StatusIndicator(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(QSize(10, 10))
        self._color = QColor(128, 128, 128)

        self.status = "offline"
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(self._color, 1))
        painter.setBrush(self._color)
        painter.drawEllipse(1, 1, 8, 8)

    def set_status(self, status):
        if status == "online":
            self.status = "online"
            self._color = QColor(0, 255, 0)
        elif status == "offline":
            self.status = "offline"
            self._color = QColor(128, 128, 128)
        self.update()
