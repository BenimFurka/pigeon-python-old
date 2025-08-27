import os

from PyQt5.QtMultimedia import QSound, QMediaPlayer, QMediaContent
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QHBoxLayout, QVBoxLayout, QGraphicsDropShadowEffect, QFrame
from PyQt5.QtCore import Qt, QTimer, QUrl, QEventLoop
from PyQt5.QtGui import QFont
import sys
from Avatar import Avatar

class NotificationWidget(QWidget):
    def __init__(self, avatar_path: str, username: str, message: str, size: int):
        super().__init__()

        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(1, 1, 1, 1)

        container = QFrame(self)
        container.setStyleSheet("""
        background-color: white;
        border-radius: 10px;
        """)
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(10, 15, 10, 15)
        self.setStyleSheet("""
                QWidget {
                background-color: transparent;
                border: 1px solid black;
                border-radius: 11px;
                }
                """)

        avatar = Avatar(avatar_path, size)
        avatar.setStyleSheet("border: None")
        container_layout.addWidget(avatar)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(5)
        text_layout.setContentsMargins(5, 5, 5, 5)
        username_label = QLabel(username)
        username_label.setStyleSheet("color: black; font-weight: bold; font-size: 15px; border: None")

        text_layout.addWidget(username_label)

        message_label = QLabel(message)
        message_label.setStyleSheet("color: black; font-size: 12px; border: None")
        message_label.setWordWrap(True)
        text_layout.addWidget(message_label)

        container_layout.addLayout(text_layout)

        main_layout.addWidget(container)

        self.setMinimumWidth(300)
        self.setMinimumHeight(80)





def show_notification(avatar_path: str, username: str, message: str, size: int = 60):
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    notification = NotificationWidget(avatar_path, username, message, size)
    notification.show()

    screen = app.primaryScreen()
    screen_size = screen.size()
    notification.move(screen_size.width() - notification.width() - 20,
                      screen_size.height() - notification.height() - 50)

    sound_path = os.path.join('data', 'settings', 'notification.mp3')
    if os.path.exists(sound_path):
        player = QMediaPlayer()
        player.setMedia(QMediaContent(QUrl.fromLocalFile(sound_path)))
        player.play()

    loop = QEventLoop()
    QTimer.singleShot(5000, loop.quit)
    loop.exec_()

    notification.close()

    print("Уведомление было показано")