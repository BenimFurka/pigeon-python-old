import asyncio
import json
from datetime import datetime

from Cipher import Cipher

from datetime import timezone
import requests
from PyQt5.QtWidgets import QMainWindow, QLineEdit, QListWidget, QTextEdit, QScrollArea, QFrame, \
    QListWidgetItem, \
    QSizePolicy, QStyleFactory
from PyQt5.QtGui import QFont, QIcon, QColor, QPalette, QTextOption
from PyQt5.QtCore import QTimer, QObject, QThread, QSize

from ClickableText import ClickableText
from ThemeAvatar import ThemeAvatar
from notification import show_notification
from websocket import WebSocketClient
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt

from Avatar import Avatar
from ChatHandler import ChatHandler
from MessageWidget import MessageWidget
from Button import Button
from MessageInput import MessageInput
from ChatItem import ChatItem
from InteractionAvatar import InteractionAvatar
from PyQt5.QtCore import QRunnable, QThreadPool, pyqtSlot

class AsyncWorker(QRunnable):
    def __init__(self, loop_index, coro_func, *args, **kwargs):
        super().__init__()
        self.loop_index = loop_index
        self.coro_func = coro_func
        self.args = args
        self.kwargs = kwargs

    @pyqtSlot()
    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self.coro_func(*self.args, **self.kwargs))
        finally:
            loop.close()

class AsyncManager(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.threadpool = QThreadPool.globalInstance()
        self.threadpool.setMaxThreadCount(3)

    def run_async(self, loop_index, coro_func, *args, **kwargs):
        worker = AsyncWorker(loop_index, coro_func, *args, **kwargs)
        self.threadpool.start(worker)

class MainWindow(QMainWindow):
    def __init__(self, username, password):
        super().__init__()

        with open('config.json', 'r') as file:
            data = json.load(file)

        self.domain = data.get('domain')
        self.port = data.get('port')
        self.ssl = data.get('ssl')

        self.username = username
        self.password = password
        self.background_color = "#E3E4ED"
        self.main_color = "#8187D1"
        self.input_color = "#E3E4ED"
        self.background_second_color = "#D7D8E0"
        self.dark_theme = False
        self.initUI()

        if self.get_theme():
            self.toggle_theme()
        self.online_list = {}
        self.to_response = None

        self.load_active_chats()
        self.start_websocket_client()
        self.chat_handler = ChatHandler(self)

        self.chat_messages.verticalScrollBar().valueChanged.connect(self.chat_handler.check_scroll_position)

        self.chat_messages.verticalScrollBar().setValue(self.chat_messages.verticalScrollBar().maximum())

    def initUI(self):
        self.setWindowTitle("Pigeon")
        self.setGeometry(100, 100, 800, 600)
        self.setWindowIcon(QIcon("logo.ico"))
        self.setStyleSheet(f"background-color: {self.background_color}")
        self.setContentsMargins(0, 0, 0, 0)
        #self.setWindowFlags(Qt.FramelessWindowHint)
        self.central_widget = QWidget()
        self.central_widget.setContentsMargins(0, 0, 0, 0)
        #self.layot.setSpacing(0)
        self.setCentralWidget(self.central_widget)
        self.layout = QHBoxLayout(self.central_widget)
        self.layout.setSpacing(0)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.left_panel = QWidget()
        self.left_panel.setStyleSheet(f"background-color: {self.main_color};")
        self.left_panel.setContentsMargins(0, 0, 0, 0)
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setSpacing(0)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Поиск...")
        self.search_bar.setStyleSheet(f"""
                    QLineEdit {{
                        background-color: {self.input_color};
                        border: 1px solid #B0B0B0;
                        border-radius: 8px;
                        padding: 0 10px;
                    }}
                """)
        self.search_bar.setFixedHeight(50)
        self.search_bar.setContentsMargins(10, 10, 10, 10)

        self.search_bar.setFont(QFont("Arial", 12))
        self.chat_list = QListWidget()
        custom_style = QStyleFactory.create("Fusion")
        self.chat_list.verticalScrollBar().setStyle(custom_style)
        self.chat_list.setStyleSheet(f"""
                QListWidget {{
                border: none;
                background-color: {self.background_color};
                outline: none; 
                }}
                QListWidget::item {{
                border: none;
                background-color: transparent;
                }}
                QListWidget::item:selected {{
                background-color: {self.background_second_color};
                outline: none; 
                }}
                QScrollArea {{
                border: none;
                background-color: {self.background_color};
                }}
                QScrollBar:vertical {{
                border: none;
                background-color: {self.background_color};
                width: 10px;
                margin: 0px;
                }}
                QScrollBar::handle:vertical {{
                background: {self.background_second_color};
                min-height: 20px;
                border-radius: 5px;
                }}
                QScrollBar::add-line:vertical,
                QScrollBar::sub-line:vertical {{
                border: none;
                background: none;
                height: 0px;
                }}
                QScrollBar::add-page:vertical,
                QScrollBar::sub-page:vertical {{
                background: none;
                }}
                """)
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(0)
        self.logout_button = Button(text="Выход", dark_theme=False, right_border=False)
        self.settings_button = Button(text="Настройки", dark_theme=False, left_border=False)

        self.logout_button.setFixedHeight(60)
        self.settings_button.setFixedHeight(60)
        buttons_layout.addWidget(self.logout_button)
        buttons_layout.addWidget(self.settings_button)

        left_layout.addWidget(self.search_bar)
        left_layout.addWidget(self.chat_list)
        left_layout.addLayout(buttons_layout)

        self.right_panel = QWidget()
        self.right_panel.setStyleSheet(f"border-left: 1px solid #828790; background-color: {self.background_color}")
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setSpacing(0)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.chat_name_container = QWidget()
        self.chat_name_container.setStyleSheet(f"background-color: {self.main_color};")
        chat_name_layout = QHBoxLayout(self.chat_name_container)
        chat_name_layout.setContentsMargins(0, 0, 0, 0)

        self.chat_name = QLabel("Выберите чат")
        self.chat_name.setAlignment(Qt.AlignLeft)
        self.chat_name.setStyleSheet("font-size: 16px; padding: 10px; color: #F0F0F0")
        chat_name_layout.addWidget(self.chat_name)
        self.chat_name_container.setStyleSheet("""
            background-color: #8187D1;
            border-bottom: 1px solid #828790;
        """)
        self.chat_name_container.setFixedHeight(50)

        self.messages_container = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setSpacing(10)
        self.messages_layout.setAlignment(Qt.AlignBottom)
        self.messages_layout.setContentsMargins(0, 0, 0, 0)

        self.messages_layout.addStretch(1)

        self.chat_messages = QScrollArea()
        self.chat_messages.setWidgetResizable(True)
        self.chat_messages.setFrameShape(QFrame.NoFrame)
        self.chat_messages.setWidget(self.messages_container)
        self.chat_messages.verticalScrollBar().setStyle(custom_style)
        self.chat_messages.setStyleSheet(F"""
        
        QScrollArea {{
        border: none;
        background-color: {self.background_color};
        }}
        QScrollBar:vertical {{
        border: none;
        background-color: {self.background_color};
        width: 10px;
        margin: 0px 0px 0px 0px;
        }}
        QScrollBar::handle:vertical {{
        background: {self.background_second_color};
        min-height: 20px;
        border-radius: 5px;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        border: none;
        background: none;
        }}
        """)
        messages_content = QWidget()
        messages_content.setStyleSheet("background-color: transparent;")
        self.messages_layout = QVBoxLayout(messages_content)
        self.messages_layout.setContentsMargins(10, 10, 10, 10)
        self.messages_layout.setSpacing(10)
        self.chat_messages.setWidget(messages_content)

        input_layout = QHBoxLayout()
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(0)
        self.response_container = QWidget()
        self.response_container.setStyleSheet(f"background-color: {self.main_color};")
        response_layout = QVBoxLayout(self.response_container)
        response_layout.setContentsMargins(10, 10, 10, 10)

        self.response_name = QLabel("Ответ на Имя")
        self.response_name.setAlignment(Qt.AlignLeft)
        self.response_name.setStyleSheet("font-size: 16px; color: #F0F0F0")
        self.response_name.setFixedHeight(30)
        self.response_content = QLabel("Текст")
        self.response_content.setAlignment(Qt.AlignLeft)
        self.response_content.setStyleSheet("font-size: 12px; color: #F0F0F0")
        self.response_name.setFixedHeight(30)
        response_layout.addWidget(self.response_name)
        response_layout.addWidget(self.response_content)
        self.response_container.setStyleSheet("""
            background-color: #8187D1;
        """)
        self.response_container.setFixedHeight(50)

        self.message_input = MessageInput()
        self.message_input.setMinimumHeight(40)
        self.message_input.setMaximumHeight(100)
        self.message_input.setFont(QFont("Arial", 12))
        self.message_input.setPlaceholderText("Написать сообщение...")
        self.message_input.setStyleSheet(f"""
        QTextEdit {{
        background-color: {self.input_color};
        border: 1px solid #B0B0B0;
        border-radius: 12px;
        padding: 8px 15px;
        }}
        """)

        self.message_input.setContentsMargins(10, 10, 10, 10)

        self.message_input.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.message_input.text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.message_input.text_edit.setLineWrapMode(QTextEdit.WidgetWidth)
        self.message_input.text_edit.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)

        self.message_input.setMinimumHeight(40)
        self.message_input.setMaximumHeight(120)
        self.send_button = Button(text="Отправить", dark_theme=False, right_border=False)
        self.send_button.setFixedSize(150, 60)
        self.send_button.setStyleSheet("""
        QPushButton {
        margin: 0;
        padding: 0;
        }
        """)

        input_layout.addWidget(self.message_input, 1)
        input_layout.addWidget(self.send_button, 0, Qt.AlignBottom)

        self.input_container = QWidget()
        self.input_container.setStyleSheet(f"""
        QWidget {{
        background-color: {self.main_color};
        border-bottom: 1px solid #828790;
        }}
        """)
        self.input_container.setLayout(input_layout)
        self.input_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.input_container.setFixedHeight(70)


        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.timeout.connect(self.update_input_container_height)


        self.message_input.text_edit.textChanged.connect(self.start_update_timer)

        right_layout.addWidget(self.chat_name_container)
        right_layout.addWidget(self.chat_messages)

        right_layout.addWidget(self.response_container)
        self.response_container.hide()
        right_layout.addWidget(self.input_container)
        self.layout.addWidget(self.left_panel, 1)
        self.layout.addWidget(self.right_panel, 2)
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.perform_search)
        self.search_bar.textChanged.connect(self.start_search_timer)

        self.chat_list.itemClicked.connect(self.select_chat)
        self.send_button.clicked.connect(self.send_message)

        self.settings_button.clicked.connect(self.show_settings)
        self.logout_button.clicked.connect(self.exit)
        self.original_chats = []

        self.settings_label_container = QWidget()
        self.settings_label_container.setStyleSheet(f"background-color: {self.main_color};")
        settings_label_layout = QHBoxLayout(self.settings_label_container)
        settings_label_layout.setContentsMargins(0, 0, 0, 0)
        self.settings_label = QLabel("Настройки")
        self.settings_label.setAlignment(Qt.AlignLeft)
        self.settings_label.setStyleSheet("font-size: 16px; padding: 10px; color: #F0F0F0")
        settings_label_layout.addWidget(self.settings_label)
        self.settings_label_container.setStyleSheet("""
                background-color: #8187D1;
                border-bottom: 1px solid #828790;
                """)
        self.settings_label_container.setFixedHeight(50)

        self.settings_widget = QWidget()

        settings_layout = QVBoxLayout(self.settings_widget)

        settings_layout.setContentsMargins(0, 0, 0, 0)
        settings_layout.setSpacing(0)
        top_layout = QHBoxLayout()
        avatar = InteractionAvatar(f"{self.username}", size=70, main_window=self)
        #avatar.mousePressEvent = self.change_avatar
        top_layout.addWidget(avatar)
        self.username_label = QLabel(self.username)
        font = QFont()
        font.setPointSize(16)
        self.username_label.setFont(font)
        top_layout.addWidget(self.username_label)
        top_layout.addStretch(1)
        settings_layout.addWidget(self.settings_label_container)
        settings_layout.addLayout(top_layout)

        top_layout.setContentsMargins(10, 10, 10, 10)
        top_layout.setSpacing(10)

        theme_layout = QHBoxLayout()
        self.theme_image = ThemeAvatar(40, self.dark_theme)
        theme_layout.addWidget(self.theme_image)
        self.theme_button = ClickableText("Сменить тему")
        self.theme_button.setFixedHeight(50)
        self.theme_button.setFixedWidth(190)
        self.theme_button.clicked.connect(self.toggle_theme)
        theme_layout.addWidget(self.theme_button)

        #self.new_display_layout = QVBoxLayout()
        #self.new_display_layout.addStretch(1)
        #self.new_display_layout.setContentsMargins(10, 10, 10, 10)
        #self.new_display_button = Button("Сменить отображаемое \nимя", right_border=False)
        #self.new_display_button.setFixedHeight(50)
        #self.new_display_button.setFixedWidth(190)
        self.new_display_layout_w = QVBoxLayout()

        #self.new_display_layout.addStretch(1)
        #self.new_display_button.clicked.connect(self.update_nd_layout)#, "wtf")
        #self.new_display_layout.addWidget(self.new_display_button, alignment=Qt.AlignRight)
        self.nd_layout = False

        self.nd_layout_username =  QLineEdit()
        self.nd_layout_username.setPlaceholderText("Уникальный ID")
        self.nd_layout_username.setStyleSheet(f"""
                    QLineEdit {{
                        background-color: {self.input_color};
                        border: 1px solid #B0B0B0;
                        border-radius: 8px;
                        padding: 0 10px;
                    }}
                """)
        self.nd_layout_username.setFixedWidth(190)
        self.nd_layout_username.setContentsMargins(10, 10, 10, 10)

        self.nd_layout_username.setFont(QFont("Arial", 12))

        self.nd_layout_password = QLineEdit()
        self.nd_layout_password.setPlaceholderText("Пароль")
        self.nd_layout_password.setStyleSheet(f"""
                            QLineEdit {{
                                background-color: {self.input_color};
                                border: 1px solid #B0B0B0;
                                border-radius: 8px;
                                padding: 0 10px;
                            }}
                        """)
        self.nd_layout_password.setFixedWidth(190)
        self.nd_layout_password.setContentsMargins(10, 10, 10, 10)

        self.nd_layout_password.setFont(QFont("Arial", 12))

        self.nd_layout_nd = QLineEdit()
        self.nd_layout_nd.setPlaceholderText("Новое имя")
        self.nd_layout_nd.setStyleSheet(f"""
                            QLineEdit {{
                                background-color: {self.input_color};
                                border: 1px solid #B0B0B0;
                                border-radius: 8px;
                                padding: 0 10px;
                            }}
                        """)
        self.nd_layout_nd.setFixedWidth(190)
        self.nd_layout_nd.setContentsMargins(10, 10, 10, 10)
        self.nd_layout_nd.setFont(QFont("Arial", 12))
        self.new_display_layout_w.addStretch(1)
        self.new_display_layout_w.addWidget(self.nd_layout_username, alignment=Qt.AlignRight)

        self.new_display_layout_w.addStretch(1)
        self.new_display_layout_w.addWidget(self.nd_layout_password, alignment=Qt.AlignRight)

        self.new_display_layout_w.addStretch(1)
        self.new_display_layout_w.addWidget(self.nd_layout_nd, alignment=Qt.AlignRight)







        theme_layout.addStretch(1)

        theme_layout.setContentsMargins(10, 10, 10, 10)
        theme_layout.setSpacing(10)

        settings_layout.addLayout(theme_layout)
#        settings_layout.addLayout(self.new_display_layout)
        settings_layout.addStretch(1)
        self.back_button = Button("Назад")
        self.back_button.clicked.connect(self.hide_settings)
        self.back_button.setFixedHeight(60)
        self.back_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        settings_layout.addWidget(self.back_button)

    def start_update_timer(self):
        self.update_timer.start(100)

    def update_input_container_height(self):
        content_height = self.message_input.text_edit.document().size().height()

        new_height = min(max(content_height + 30, 60), 120)
        self.message_input.setFixedHeight(new_height + 10)
        self.input_container.setFixedHeight(new_height + 20)
    def load_active_chats(self):
        self.chat_list.clear()

        cipher = Cipher(seed=self.username)
        password = cipher.encode(self.password)
        password = password.replace("/", "wt!wt")
        response = requests.get(f"http{'s' if self.ssl else ''}://{self.domain}:{self.port}/chats/{self.username}/{password}")

        if response.status_code == 200:
            chats = response.json()
            for chat in chats:
                last_message = f"Вы: {chat['last_message']['content']}" if chat['last_message'][
                                                                               'sender'] == self.username else f"{chat['display_name']}: {chat['last_message']['content']}"


                if chat['username'] in self.online_list:
                    status = self.online_list[chat['username']]
                else:
                    status = "offline"

                self.add_chat(chat['username'], last_message, chat['display_name'], status)
        else:
            print("Ошибка при загрузке чатов")
            print(f"{int(response.status_code)}")
    def toggle_theme(self):
        self.theme_image.toggle_theme()
        self.logout_button.toggle_theme()
        self.settings_button.toggle_theme()
        self.send_button.toggle_theme()
        self.back_button.toggle_theme()
        self.theme_button.toggle_theme()
#        self.new_display_button.toggle_theme()
        self.dark_theme = not self.dark_theme
        if self.main_color == "#8187D1":
            self.main_color = "#595FA9"
        else:
            self.main_color = "#8187D1"
        if self.background_color == "#E3E4ED":
            self.background_color = "#1E202F"
        else:
            self.background_color = "#E3E4ED"
        if self.background_second_color == "#D7D8E0":
            self.background_second_color = "#2E2F43"
        else:
            self.background_second_color = "#D7D8E0"
        for i in range(self.chat_list.count()):
            item = self.chat_list.item(i)
            widget = self.chat_list.itemWidget(item)
            if widget and hasattr(widget, 'toggle_theme'):
                widget.toggle_theme()
        content_widget = self.chat_messages.widget()
        if content_widget:
            layout = content_widget.layout()
            if layout:
                for i in range(layout.count()):
                    item = layout.itemAt(i)
                    if item:
                        widget = item.widget()
                        if widget and hasattr(widget, 'toggle_theme'):
                            widget.toggle_theme()
        self.update_styles()
        self.setStyleSheet(f"background-color: {self.background_color}")
        self.save_theme_settings()
        self.update()
    def update_styles(self):
        self.username_label.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
        self.left_panel.setStyleSheet(
            f"background-color: {self.main_color};")
        self.right_panel.setStyleSheet(f"border-left: 1px solid #828790; background-color: {self.background_color}")
        self.settings_label_container.setStyleSheet(f"""
                        background-color: {self.main_color};
                        border-bottom: 1px solid #828790;
                        """)
        self.input_container.setStyleSheet(f"""
            QWidget {{
            background-color: {self.main_color};
            border-bottom: 1px solid #828790;
            }}
            """)
        self.message_input.setStyleSheet(f"""
        QTextEdit {{
        background-color: {self.input_color};
        border: 1px solid #B0B0B0;
        border-radius: 12px;
        padding: 12px 15px;
        }}
        """)
        custom_style = QStyleFactory.create("Fusion")
        self.chat_list.setStyle(custom_style)

        # Применяем стили
        self.chat_list.setStyleSheet(f"""
        QListWidget {{
        border: none;
        background-color: {self.background_color};
        outline: none; 
        }}
        QListWidget::item {{
        border: none;
        background-color: transparent;
        }}
        QListWidget::item:selected {{
        background-color: {self.background_second_color};
        outline: none; 
        }}
        QScrollArea {{
        border: none;
        background-color: {self.background_color};
        }}
        QScrollBar:vertical {{
        border: none;
        background-color: {self.background_color};
        width: 10px;
        margin: 0px;
        }}
        QScrollBar::handle:vertical {{
        background: {self.background_second_color};
        min-height: 20px;
        border-radius: 5px;
        }}
        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
        border: none;
        background: none;
        height: 0px;
        }}
        QScrollBar::add-page:vertical,
        QScrollBar::sub-page:vertical {{
        background: none;
        }}
        """)
        self.chat_messages.setStyleSheet(f"""
        QListWidget {{
            border: none;
            background-color: {self.background_color};
        }}
        QListWidget::item {{
            border: none;
            background-color: transparent;
        }}
        QScrollArea {{
            border: none;
            background-color: {self.background_color};
        }}
        QScrollBar:vertical {{
            border: none;
            background-color: {self.background_color};
            width: 10px;
            margin: 0px;
        }}
        QScrollBar::handle:vertical {{
            background: {self.background_second_color};
            min-height: 20px;
            border-radius: 5px;
        }}
        QScrollBar::add-line:vertical, 
        QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
            height: 0px;
        }}
        QScrollBar::add-page:vertical, 
        QScrollBar::sub-page:vertical {{
            background: none;
        }}
        """)

        self.response_container.setStyleSheet(f"background-color: {self.main_color};")
        palette = self.message_input.palette()
        palette.setColor(QPalette.Base, QColor("FFFFFF"))
        self.message_input.setPalette(palette)

        self.chat_name_container.setStyleSheet(f"background-color: {self.main_color};")
        for widget in self.findChildren(QWidget):
            widget.style().unpolish(widget)
            widget.style().polish(widget)
            widget.update()

    def start_websocket_client(self):
        self.ws_client = WebSocketClient(self.username, self.password, f"ws{'s' if self.ssl else ''}://{self.domain}:{self.port}")
        self.ws_client.new_message.connect(self.handle_new_message)
        self.ws_client.status_update.connect(self.handle_status_update)
        self.ws_client.online_users_update.connect(self.handle_online_users_update)
        self.ws_client.connection_status.connect(self.handle_connection_status)
        #self.ws_client.message_deleted.connect(self.handle_delete_message)
        self.ws_client.start()

    def handle_status_update(self, username, status):
        for i in range(self.chat_list.count()):
            item = self.chat_list.item(i)

            widget = self.chat_list.itemWidget(item)
            if widget and hasattr(widget, 'username') and widget.username() == username:
                widget.set_status(status)
                self.online_list[username] = status
                break
    def handle_online_users_update(self, list):
        for i in range(self.chat_list.count()):
            item = self.chat_list.item(i)

            widget = self.chat_list.itemWidget(item)
            if widget and hasattr(widget, 'username'):
                if widget.username() in list:
                    self.online_list[widget.username()] = "online"
                    widget.set_status("online")
                else:
                    self.online_list[widget.username()] = "offline"
                    widget.set_status("offline")
    def handle_connection_status(self, is_connected):
        if is_connected:
            print("Подключено к WebSocket серверу")
        else:
            print("Соединение с WebSocket сервером потеряно. Попытка переподключения...")
    #def handle_new_message(self, sender, content, timestamp):
    #    print("чтоо")
    #    self.async_manager.run_async(1, self._a_handle_new_message, sender, content, timestamp)
    def handle_new_message(self, sender, content, timestamp, sender_username, message_id, reply_info=None):
        is_own = sender == self.username

        last_message = f"Вы: {content}" if is_own else f"{sender}: {content}"
        target_username = self.chat_name.text() if is_own else sender

        if sender_username:
            self.online_list[sender_username] = "online"

        if self.chat_name.text() == target_username or is_own:
            self.add_message_to_chat(content, sender, timestamp, message_id, is_own=is_own, reply_info=reply_info)
        else:
            show_notification(sender, sender, content)
        self.move_chat_to_top(sender, self.chat_name.text())

        self.scroll_to_bottom()
        for i in range(self.chat_list.count()):
            item = self.chat_list.item(i)

            widget = self.chat_list.itemWidget(item)
            if (hasattr(widget, 'username') and widget.username == sender) or (
                    hasattr(widget, 'display_name') and widget.display_name == self.chat_name.text()):
                widget.last_message.setText(last_message)
                break

    def move_chat_to_top(self, user: str, user2: str):
        for i in range(self.chat_list.count()):
            item = self.chat_list.item(i)

            widget = self.chat_list.itemWidget(item)
            if (hasattr(widget, 'username') and widget.username == user) or (
                    hasattr(widget, 'display_name') and widget.display_name == user2):

                if i == 0:
                    return

                old_size = item.sizeHint()
                new_item = QListWidgetItem()
                new_widget = ChatItem(widget.username(),
                                      widget.last_message.text(),
                                      display_name=widget.display_name,
                                      dark_theme=widget.dark_theme,
                                      online=widget.status.status)

                new_item.setSizeHint(old_size)


                self.chat_list.insertItem(0, new_item)
                self.chat_list.setItemWidget(new_item, new_widget)

                self.chat_list.takeItem(i+1)

                new_widget.update()
                new_widget.updateGeometry()

                self.chat_list.update()

                self.chat_list.setCurrentItem(new_item)
    def handle_delete_message(self, message_id):
        layout = self.chat_messages.widget().layout()

        for i in range(layout.count()):
            widget = layout.itemAt(i).widget()
            if isinstance(widget, MessageWidget) and widget.id == message_id:
                layout.removeWidget(widget)
                widget.deleteLater()
                break

    def exit(self):
        exit()
    def scroll_to_bottom(self):
        QTimer.singleShot(300, lambda: self.chat_messages.verticalScrollBar().setValue(
            self.chat_messages.verticalScrollBar().maximum()
        ))

    def send_message(self):
        self.thread = QThread()
        self.thread.run = self._a_send_message
        self.thread.finished.connect(self.on_message_sent)
        self.thread.start()

    def _a_send_message(self):
        message = self.message_input.text_edit.toPlainText()

        if message and self.chat_name.text() != "Выберите чат":
            timestamp = datetime.now(timezone.utc).isoformat()

            cipher = Cipher(seed=self.username)
            password = cipher.encode(self.password)
            password = password.replace("/", "wt!wt")

            try:
                json_data = {
                    "sender": self.username,
                    "receiver": self.chat_name.text(),
                    "content": message,
                    "timestamp": timestamp
                }

                reply_to = None
                if self.to_response:
                    reply_to = {
                        "id": self.to_response['id'],
                        "author": self.to_response['author'],
                        "content": self.to_response['content']
                    }
                    json_data["reply_to"] = reply_to["id"]

                response = requests.post(f"http{'s' if self.ssl else ''}://{self.domain}:{self.port}/send_message/{password}", json=json_data)
                if response.status_code == 200:
                    print(reply_to)
                    self._last_message = (self.username, message, timestamp, response.json()['id'], reply_to)
                else:
                    print("Ошибка при отправке сообщения")
            except Exception as e:
                print(f"Ошибка: {str(e)}")

    def on_message_sent(self):
        if hasattr(self, '_last_message'):
            sender, content, timestamp, message_id, reply_to = self._last_message
            self.handle_new_message(sender, content, timestamp, sender_username=self.username, message_id=message_id,
                                    reply_info=reply_to)
            self.to_response = None
            if hasattr(self, 'response_container'):
                self.response_container.hide()
            delattr(self, '_last_message')

        QTimer.singleShot(0, self.clear_input)



    def clear_input(self):
        self.message_input.clear()
    def select_chat(self, item):
        chat_widget = self.chat_list.itemWidget(item)

        self.chat_name.setText(chat_widget.name.text())
        self.chat_handler.load_chat_messages(chat_widget.name.text())

    def clear_chat_messages(self):
        while self.messages_layout.count():
            item = self.messages_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

    def add_chat(self, username, last_message, display_name, online):
        chat_item = ChatItem(username, last_message, display_name, self.dark_theme, online)
        print(username)
        list_item = QListWidgetItem(self.chat_list)
        list_item.setSizeHint(chat_item.sizeHint())
        self.chat_list.insertItem(0, list_item)
        self.chat_list.setItemWidget(list_item, chat_item)

    def add_message_to_chat(self, content, sender, timestamp, id: int, is_own=False, reply_info=None):
        if self.messages_layout.count() == 0:
            self.messages_layout.addStretch(0)

        message_widget = MessageWidget(content, sender, timestamp, id, is_own, self.dark_theme, reply_to=reply_info,
                                       main_window=self)

        self.messages_layout.addWidget(message_widget,
                                       alignment=Qt.AlignBottom | Qt.AlignRight if is_own else Qt.AlignBottom | Qt.AlignLeft)

        self.chat_messages.verticalScrollBar().setValue(self.chat_messages.verticalScrollBar().maximum())
    def closeEvent(self, event):
        if self.ws_client:
            self.ws_client.stop()

        self.ws_client.wait()

    def start_search_timer(self):
        self.search_timer.start(600)

    def perform_search(self):
        search_query = self.search_bar.text().strip()
        if len(search_query) >= 1:
            self.search_users(search_query)
        else:
            self.restore_original_chats()

    def search_users(self, query):
        response = requests.get(f"http{'s' if self.ssl else ''}://{self.domain}:{self.port}/search_users/{query}")
        users = response.json()
        self.clear_chat_list()
        for user in users:
            self.add_search_result(user['display_name'], user['username'])

    def add_search_result(self, display, username):
        if username == self.username:
            return
        search_item = SearchResultItem(display, username, self.dark_theme)
        list_item = QListWidgetItem(self.chat_list)
        list_item.setSizeHint(search_item.sizeHint())
        self.chat_list.addItem(list_item)
        self.chat_list.setItemWidget(list_item, search_item)

    def clear_chat_list(self):
        self.chat_list.clear()

    def restore_original_chats(self):
        self.clear_chat_list()
        self.load_active_chats()

    def get_theme(self):
        try:
            with open('settings.json', 'r') as f:
                user_data = json.load(f)
            if user_data['theme'] == 'dark':
                return(True)
            elif user_data['theme'] == 'light':
                return(False)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            pass

    def show_settings(self):

        self.current_left_widget = self.layout.itemAt(0).widget()
        self.layout.replaceWidget(self.current_left_widget, self.settings_widget)
        self.current_left_widget.hide()
        self.settings_widget.show()

    def hide_settings(self):
        self.layout.replaceWidget(self.settings_widget, self.current_left_widget)

        self.settings_widget.hide()
        self.current_left_widget.show()

    def change_avatar(self, event):
        print("не кликац по аве пж я тупой")
        pass
    def save_theme_settings(self):
        settings = {"theme": "dark" if self.dark_theme else "light"}

        try:
            with open("settings.json", "w") as file:
                json.dump(settings, file)
            print(f"Настройки темы сохранены: {settings}")
        except Exception as e:
            print(f"Ошибка при сохранении настроек темы: {e}")
    def update_nd_layout(self):
        self.nd_layout = not self.nd_layout
        if self.nd_layout:

            self.new_display_layout.addLayout(self.new_display_layout_w)
        else:
            for i in reversed(range(self.new_display_layout_w.count())):
                self.new_display_layout_w.itemAt(i).widget().setParent(None)
                self.new_display_layout.removeItem(self.new_display_layout_w)

class SearchResultItem(QWidget):
    def __init__(self, display, username, dark_theme=False):
        super().__init__()
        layout = QHBoxLayout()
        self.dark_theme = dark_theme
        print(self.dark_theme)
        self.avatar = Avatar(username)
        self.name = QLabel(display)
        self.name.setFont(QFont('Arial', 10, QFont.Bold))
        self.name.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")

        layout.addWidget(self.avatar)
        layout.addWidget(self.name)
        self.setLayout(layout)

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("background-color: transparent;")
    def toggle_theme(self):
        if self.dark_theme:
            self.dark_theme = False
            self.name.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")
        else:
            self.dark_theme = True
            self.name.setStyleSheet(f"color: {'#B2B2B2' if self.dark_theme else 'black'}")


