from PyQt5.QtWidgets import QLabel, QFileDialog
from PyQt5.QtGui import QPixmap, QPainter, QPainterPath, QCursor, QColor
from PyQt5.QtCore import Qt, QRectF
import requests

from Avatar import Avatar

from PyQt5.QtWidgets import QLabel
from PyQt5.QtGui import QPixmap, QPainter, QPainterPath, QCursor, QColor
from PyQt5.QtCore import Qt, QRectF

from PyQt5.QtWidgets import QLabel, QGraphicsOpacityEffect
from PyQt5.QtGui import QCursor
from PyQt5.QtCore import Qt, QPropertyAnimation

from Cipher import Cipher


class InteractionAvatar(Avatar):
    def __init__(self, username, size=50, main_window=None):
        super().__init__(username, size)

        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.main_window = main_window

        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)

        self.animation = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.animation.setDuration(400)
        self.animation.setEndValue(1.0)
        self.animation.start()

    def enterEvent(self, event):
        self.animation.setStartValue(1.0)
        self.animation.setEndValue(0.7)
        self.animation.start()

    def leaveEvent(self, event):
        self.animation.setStartValue(0.7)
        self.animation.setEndValue(1.0)
        self.animation.start()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.change_avatar()

    def change_avatar(self):
        fname, _ = QFileDialog.getOpenFileName(self, 'Выберите изображение', '',
                                               'Image files (*.jpg *.jpeg *.png *.bmp *.tiff)')
        if fname:
            cipher = Cipher(seed=self.main_window.username)
            password = cipher.encode(self.main_window.password)
            password = password.replace("/", "wt!wt")
            url = f"http{'s' if self.main_window.ssl else ''}://{self.main_window.domain}:{self.main_window.port}/upload/"
            files = {'file': open(fname, 'rb')}
            data = {'username': self.main_window.username, 'password': password}
            response = requests.post(url, files=files, data=data)
            print(response.json())
            pixmap = QPixmap(fname)
            rounded_pixmap = self.round_corners(pixmap, self.size, self.size)
            self.setPixmap(rounded_pixmap)
            #self.avatar.setPixmap(pixmap)