from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt5.QtGui import QFont, QColor, QPainter
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from Avatar import Avatar
from StatusIndicator import StatusIndicator


#●
class ChatItem(QWidget):
    def __init__(self, username, last_message, display_name=None, dark_theme=False, online: str = "offline"):
        super().__init__()

        layout = QVBoxLayout()
        self.dark_theme = dark_theme
        self._username = username
        self.display_name = username if display_name is None else display_name
        self.avatar = Avatar(username)

        top_row = QHBoxLayout()

        self.name = QLabel(display_name)
        self.name.setFont(QFont('Arial', 10, QFont.Bold))
        self.name.setStyleSheet(f"color: {'#B2B2B2' if dark_theme else 'black'}")
        self.setCursor(Qt.PointingHandCursor)

        self.status = StatusIndicator(self)
        self.status.setFixedWidth(10)  #
        if online == "online":
            self.status.set_status("online")
        top_row.addWidget(self.name)
        top_row.addStretch()
        top_row.addWidget(self.status)

        self.last_message = QLabel(last_message)
        self.last_message.setStyleSheet(f"color: {'#B2B2B2' if dark_theme else 'black'}")

        content_layout = QVBoxLayout()
        content_layout.addLayout(top_row)
        content_layout.addWidget(self.last_message)

        main_layout = QHBoxLayout()
        main_layout.addWidget(self.avatar)
        main_layout.addLayout(content_layout)

        layout.addLayout(main_layout)
        self.setLayout(layout)

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("background-color: transparent;")
        self._color = QColor(0, 0, 0, 0) if dark_theme else QColor(255, 255, 255, 0)
        self._animation = QPropertyAnimation(self, b"color")
        self._animation.setEasingCurve(QEasingCurve.InOutQuad)
        self._animation.setDuration(300)
        self._pressed = False

#    def mousePressEvent(self, event):
#        self._pressed = True
#
#        self.update()

    def enterEvent(self, event):
        current_color = self.palette().color(self.backgroundRole())
        if current_color.alpha() == 0:
            current_color = QColor(0, 0, 0, 0) if self.dark_theme else QColor(255, 255, 255, 0)

        target_color = QColor("#2E2F43" if self.dark_theme else "#D7D8E0")
        target_color.setAlpha(90)

        self._animation.setStartValue(current_color)
        self._animation.setEndValue(target_color)
        self._animation.start()

    def leaveEvent(self, event):
        current_color = self._color
        end_color = QColor(0, 0, 0, 0)

        self._animation.setStartValue(current_color)
        self._animation.setEndValue(end_color)
        self._animation.start()

    @pyqtProperty(QColor)
    def color(self):
        return self._color

    @color.setter
    def color(self, color):
        self._color = color

        self.update()

    def paintEvent(self, event):

        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(self._color)
        painter.setPen(Qt.NoPen)
        painter.drawRect(self.rect())

    def set_status(self, status):
        self.status.set_status(status)

    def username(self):
        return self._username
    def toggle_theme(self):
        if self.dark_theme:
            self.dark_theme = False
            self.name.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
            self.last_message.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
        else:
            self.dark_theme = True
            self.name.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
            self.last_message.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
