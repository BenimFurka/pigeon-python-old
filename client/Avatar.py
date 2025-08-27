import json
import os
import time

import requests
from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QPixmap, QPainter, QPainterPath
from PyQt5.QtWidgets import QLabel


def get_avatar(username):
    local_avatar_path = f"data/avatars/{username}.png"
    update_interval = 60 * 10

    with open('config.json', 'r') as file:
        data = json.load(file)
    domain = data.get('domain')
    port = data.get('port')
    ssl = data.get('ssl')

    if os.path.exists(local_avatar_path):
        if time.time() - os.path.getmtime(local_avatar_path) < update_interval:
            return QPixmap(local_avatar_path)

        try:
            response = requests.get(f"http{'s' if ssl else ''}://{domain}:{port}/get_avatar/{username}", stream=True)
            if response.status_code == 200:
                with open(local_avatar_path, 'wb') as f:
                    for chunk in response.iter_content(1024):
                        f.write(chunk)
                return QPixmap(local_avatar_path)
        except requests.RequestException:
            print(f"Не удалось обновить аватар для {username}")
            return QPixmap(local_avatar_path)

    try:
        response = requests.get(f"http{'s' if ssl else ''}://{domain}:{port}/get_avatar/{username}", stream=True)
        if response.status_code == 200:
            os.makedirs(os.path.dirname(local_avatar_path), exist_ok=True)

            with open(local_avatar_path, 'wb') as f:
                for chunk in response.iter_content(1024):
                    f.write(chunk)
            return QPixmap(local_avatar_path)
    except requests.RequestException:
        print(f"Не удалось загрузить аватар для {username}")

    return QPixmap("data/avatars/default.png")


class Avatar(QLabel):
    def __init__(self, username, size=50):
        super().__init__()
        self.setFixedSize(size, size)
        self.username = username
        self.size = size
        self.load_avatar()

    def load_avatar(self):
        pixmap = get_avatar(self.username)
        rounded_pixmap = self.round_corners(pixmap, self.size, self.size)
        self.setPixmap(rounded_pixmap)

    def round_corners(self, pixmap, width, height):
        target = QPixmap(width, height)
        target.fill(Qt.transparent)

        painter = QPainter(target)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, width, height), 10, 10)

        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap.scaled(width, height, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))

        painter.end()
        return target