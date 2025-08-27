from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPainter, QFont
from PyQt5.QtWidgets import QPushButton


class Button(QPushButton):
    def __init__(self, text="", left_border=True, right_border=True, dark_theme=False, parent=None):
        super().__init__(text, parent)

        self.left_border = left_border
        self.dark_theme = dark_theme

        self.right_border = right_border
        self.hovered = False
        self.setFont(QFont("Arial", 12))

        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(QPainter.Antialiasing)

        if self.dark_theme:
            border_color = QColor("#6B70AA")
            main_color = QColor("#595FA9")
        else:
            border_color = QColor("#9398D2")
            main_color = QColor("#8187D1")
        if self.hovered:
            main_color = main_color.darker(110)
            border_color = border_color.darker(110)
        painter.setBrush(main_color)
        painter.setPen(Qt.NoPen)
        painter.drawRect(self.rect())

        painter.setBrush(border_color)
        painter.drawRect(0, 0, self.width(), 10)

        if self.left_border:
            painter.drawRect(0, 0, 10, self.height())

        if self.right_border:
            painter.drawRect(self.width() - 10, 0, 10, self.height())

        painter.setPen(QColor("#FFFFFF"))
        painter.drawText(self.rect(), Qt.AlignCenter, self.text())

    def enterEvent(self, event):
        self.hovered = True

        self.update()

    def leaveEvent(self, event):
        self.hovered = False

        self.update()
    def toggle_theme(self):
        self.dark_theme = not self.dark_theme

        self.update()