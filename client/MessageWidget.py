from datetime import datetime, timezone
import time

import markdown as markdown
import requests
from PyQt5.QtCore import Qt, pyqtSignal, QMimeData, QTimer
from PyQt5.QtGui import QFontMetrics, QPainter, QPen, QColor
from PyQt5.QtWidgets import QLabel, QHBoxLayout, QVBoxLayout, QWidget, QMenu, QAction, QPushButton, QApplication
import Avatar
import re

from Cipher import Cipher


def markdown_to_html(text):
    text = re.sub(r'```(.*?)```', rf'<pre><code>{text.replace("```", "")}</code></pre>', text, flags=re.DOTALL)
    print(text)
    text = re.sub(r'`(.*?)`', rf'<code>{text.replace("`", "")}</code>', text)
    print(text)
    text = re.sub(r'\*\*(.*?)\*\*', rf'<strong>{text.replace("**", "")}</strong>', text)
    print(text)
    text = re.sub(r'\*(.*?)\*', rf'<em>{text.replace("*", "")}</em>', text)
    print(text)
    text = re.sub(r'__(.*?)__', rf'<u>{text.replace("__", "")}</u>', text)
    print(text)
    text = re.sub(r'~~(.*?)~~', rf'<s>{text.replace("~~", "")}</s>', text)
    print(text)
    text = re.sub(r'###(.*?)$', rf'<h3>{text.replace("###", "")}</h3>', text)
    text = re.sub(r'##(.*?)$', rf'<h2>{text.replace("##", "")}</h2>', text)
    text = re.sub(r'#-(.*?)$', rf'<li>{text.replace("#-", "")}</li>', text)
    text = re.sub(r'#(.*?)$', rf'<h1>{text.replace("#", "")}</h1>', text)
    return text
from PyQt5.QtGui import QClipboard

import re
class CustomContextMenu(QWidget):
    action_triggered = pyqtSignal(str)

    def __init__(self, dark_theme = False, parent=None):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)

        self.dark_theme = '#3A3B52' if dark_theme else '#E8E8E8'
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(2)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.setStyleSheet(f"""
        QWidget {{
        background-color: {self.dark_theme};
        border: 1px solid #6B70AA;
        }}
        QPushButton {{
        color: {"white" if self.dark_theme == '#3A3B52' else "black" };
        background-color: transparent;
        text-align: left;
        padding: 10px 15px;
        border: none;
        font-size: 12px;
        }}
        QPushButton:hover {{
        background-color: {self.dark_theme};
        }}
        """)
    def updat(self):
        self.dark_theme = '#3A3B52' if self.dark_theme == '#E8E8E8' else '#E8E8E8'
        self.setStyleSheet(f"""
                QWidget {{
                background-color: {self.dark_theme};
                border: 1px solid #6B70AA;
                }}
                QPushButton {{
                color: {"white" if self.dark_theme == '#3A3B52' else "black"};
                background-color: transparent;
                text-align: left;
                padding: 10px 15px;
                border: none;
                font-size: 12px;
                }}
                QPushButton:hover {{
                background-color: {self.dark_theme};
                }}
                """)
    def add_action(self, text, callback):
        button = QPushButton(text, self)
        button.clicked.connect(lambda: self.action_triggered.emit(text))
        button.clicked.connect(self.close)
        button.clicked.connect(callback)
        button.setFixedSize(150, 35)
        self.layout.addWidget(button)
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#6B70AA"), 1))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 5, 5)

import re
class MessageWidget(QWidget):
    def __init__(self, content, sender, timestamp, id: int, is_own=False, dark_theme=False, reply_to=None, parent=None, main_window=None):
        super().__init__(parent)
        self.dark_theme = dark_theme
        self.id = id
        self.content = content
        self.sender = sender
        self.timestamp = self.format_timestamp(timestamp)
        self.reply_to = reply_to
        self.is_own = is_own
        self.init_ui()
        self.main_window = main_window

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(5)

        avatar = Avatar.Avatar(self.sender, size=40)
        self.content_widget = self.create_content_widget()

        avatar_layout = QVBoxLayout()
        avatar_layout.addWidget(avatar)
        avatar_layout.addStretch()
        avatar.setStyleSheet("border: None; background-color: None")
        if self.is_own:
            main_layout.addWidget(self.content_widget)
            main_layout.addLayout(avatar_layout)
        else:
            main_layout.addLayout(avatar_layout)
            main_layout.addWidget(self.content_widget)

        main_layout.setContentsMargins(0, 0, 0, 5)

        self.context_menu = CustomContextMenu(self.dark_theme, self)
        self.setup_context_menu()

    def setup_context_menu(self):
        self.context_menu.add_action("Копировать", self.copy_message)

        self.context_menu.add_action("Ответить", self.reply_to_message)
        if self.is_own:
            #self.context_menu.add_action("Редактировать", self.edit_message)
            self.context_menu.add_action("Удалить", self.delete_message)

    def show_context_menu(self, position):
        self.context_menu.move(self.mapToGlobal(position))

        self.context_menu.show()
    def copy_message(self):
        clipboard = QApplication.clipboard()
        mime_data = QMimeData()

        mime_data.setText(str(self.content))

        clipboard.setMimeData(mime_data)

    def reply_to_message(self):
        self.main_window.response_name.setText(f"Ответ на {self.sender}")
        self.main_window.response_content.setText(f"{self.content[:50] + '...' if len(self.content) >= 50 else self.content}")
        self.main_window.to_response = {"author": self.sender, "content": self.content, "id": self.id}

        self.main_window.response_container.show()
        pass

    #def edit_message(self):

     #   pass

    def delete_message(self):
        parent_container = self.parent()
        if parent_container:
            cipher = Cipher(seed=self.main_window.username)
            password = cipher.encode(self.main_window.password)
            password = password.replace("/", "wt!wt")
            response = requests.post(f"http{'s' if self.main_window.ssl else ''}://{self.main_window.domain}:{self.main_window.port}/delete_message/{password}", json={
                "message_id": self.id,
                "sender": self.sender,
                "receiver": self.main_window.chat_name.text()
            })
            if response.status_code == 200:
                parent_container.layout().removeWidget(self)
                self.hide()
                self.deleteLater()

                print(f"Сообщение с ID {self.id} удалено")
            else:
                print("Не удалось удалить сообщение")
        else:
            print("Не удалось найти родительский контейнер")
    def create_content_widget(self):
        self.content_widget = QWidget()
        message_layout = QVBoxLayout(self.content_widget)
        message_layout.setSpacing(2)

        self.sender_label = QLabel(self.sender)
        self.sender_label.setStyleSheet("font-weight: bold; border: None;")

        message_layout.addWidget(self.sender_label)

        if self.reply_to:
            self.reply_widget = self.create_reply_widget()
            message_layout.addWidget(self.reply_widget)

        self.content_label = self.create_content_label()
        self.content_label.setStyleSheet("border: None;")
        self.time_label = QLabel(self.timestamp)
        self.time_label.setStyleSheet("color: gray; font-size: 10px; border: None;")

        self.sender_label.setStyleSheet(f"font-weight: bold; color: {'#B2B2B2' if self.dark_theme else 'black'}")
        self.content_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
        self.time_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")

        message_layout.addWidget(self.content_label)
        message_layout.addWidget(self.time_label, alignment=Qt.AlignRight)
        message_layout.setContentsMargins(10, 5, 10, 5)

        self.content_widget.setStyleSheet(
            f"background-color: {'#D7D8E0' if not self.dark_theme else '#2E2F43'}; border-radius: 10px; border: None"
        )

        self.content_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.content_widget.customContextMenuRequested.connect(self.show_context_menu)

        return self.content_widget


    def create_content_label(self):
        content_with_linebreaks = re.sub(r'\n{2,\n}', lambda m: '<br> ' * len(m.group()), self.content)

        #html_content = markdown_to_html(content_with_linebreaks)
        html_content = markdown.markdown(content_with_linebreaks, extensions=['nl2br'])

        content_label = QLabel(html_content)
        content_label.setWordWrap(True)
        content_label.setTextFormat(Qt.RichText)
        content_label.setOpenExternalLinks(True)
        content_label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextBrowserInteraction)

        max_width = 300
        content_label.setMaximumWidth(max_width)

        br_count = html_content.count('<br>')

        font_metrics = QFontMetrics(content_label.font())
        text_width = min(font_metrics.boundingRect(content_label.text()).width() + 20, max_width)
        text_height = font_metrics.boundingRect(0, 0, text_width, 1000, Qt.TextWordWrap, content_label.text()).height()

        line_height = font_metrics.lineSpacing()
        extra_height = line_height * (1 + br_count * 0.5)

        content_label.setFixedSize(int(text_width), int(text_height + extra_height))

        content_label.setContextMenuPolicy(Qt.CustomContextMenu)
        content_label.customContextMenuRequested.connect(self.show_context_menu)
        return content_label
    @staticmethod
    def format_timestamp(timestamp):

        utc_dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))

        local_dt = utc_dt.replace(tzinfo=timezone.utc).astimezone()

        return local_dt.strftime("%d.%m.%Y %H:%M")
    def toggle_theme(self):

        if self.dark_theme:
            self.dark_theme = False
            self.sender_label.setStyleSheet(f"font-weight: bold; color: {'#B2B2B2' if self.dark_theme else 'black'}")
            self.content_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
            self.time_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
        else:
            self.dark_theme = True
            self.sender_label.setStyleSheet(f"font-weight: bold; color: {'#B2B2B2' if self.dark_theme else 'black'}")
            self.content_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
            self.time_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
        self.content_widget.setStyleSheet(
            f"background-color: {'#D7D8E0' if not self.dark_theme else '#2E2F43'}; border-radius: 10px; border: None"
        )
        if self.reply_to:
            self.reply_content.setStyleSheet(f"color: {'#8E8E8E' if self.dark_theme else '#4A4A4A'}; font-style: italic;")

            self.reply_widget.setStyleSheet(
                f"background-color: {'#3A3B52' if self.dark_theme else '#E8E8E8'}; border-radius: 5px;")
        self.context_menu.updat()
    def create_reply_widget(self):
        reply_widget = QWidget()
        reply_layout = QHBoxLayout(reply_widget)
        reply_layout.setContentsMargins(5, 5, 5, 5)

        self.reply_content = QLabel(f"{self.reply_to['author']}: {self.reply_to['content'][:50]}...")
        self.reply_content.setStyleSheet(f"color: {'#8E8E8E' if self.dark_theme else '#4A4A4A'}; font-style: italic;")

        reply_layout.addWidget(self.reply_content)
        reply_widget.setStyleSheet(f"background-color: {'#3A3B52' if self.dark_theme else '#E8E8E8'}; border-radius: 5px;")
        return reply_widget