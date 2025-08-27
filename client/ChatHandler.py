import asyncio

import requests
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtWidgets import QApplication

from MessageWidget import MessageWidget
from Cipher import Cipher


class ChatHandler:
    def __init__(self, main_window):
        self.offset = 0
        self.messages_per_load = 50
        self.is_loading = False
        self.all_messages_loaded = False
        self.current_chat_user = None
        self.load_timer = QTimer()
        self.load_timer.setSingleShot(True)
        self.load_timer.timeout.connect(self.load_more_messages)
        #self.loop = asyncio.get_event_loop()
        self.main_window = main_window
        self.username = main_window.username
        self.chat_messages = main_window.chat_messages
    #def load_chat_messages(self, other_user, initial_load=True):
    #    self.main_window.async_manager.run_async(2, self._a_load_chat_messages, other_user, initial_load)

    def load_chat_messages(self, other_user, initial_load=True): #async def _a_load_
        if initial_load:
            self.offset = 0
            self.all_messages_loaded = False
            self.clear_chat_messages()
            self.current_chat_user = other_user

        if self.is_loading or self.all_messages_loaded:
            return

        self.is_loading = True

        cipher = Cipher(seed=self.username)
        password = cipher.encode(self.main_window.password)
        password = password.replace("/", "wt!wt")
        response = requests.get(f"http{'s' if self.main_window.ssl else ''}://{self.main_window.domain}:{self.main_window.port}/messages/{password}/{self.username}/{other_user}",
                                params={"offset": self.offset, "limit": self.messages_per_load})
        if response.status_code == 200:
            messages = response.json()
            if not messages:
                self.all_messages_loaded = True
            else:
                if initial_load:
                    for message in messages:
                        is_own = message['sender'] == self.username
                        self.add_message_to_chat(message['content'], message['sender'], message['timestamp'], is_own, message['id'],
                                                 message.get('reply_to'))
                    self.scroll_to_bottom()
                else:
                    scroll_position = self.get_first_visible_item()
                    messages_height = 0
                    for message in reversed(messages):
                        is_own = message['sender'] == self.username
                        widget = self.prepend_message_to_chat(message['content'], message['sender'],
                                                              message['timestamp'], is_own, message['id'], message.get('reply_to'))
                        messages_height += widget.height()
                        new_position = scroll_position + messages_height
                        self.restore_scroll_position(new_position)

                    self.offset += len(messages)
        elif response.status_code == 404:
            self.all_messages_loaded = True
        else:
            print("Ошибка при загрузке сообщений")

        self.is_loading = False


    def load_more_messages(self):
        if not self.is_loading and not self.all_messages_loaded:
            self.load_chat_messages(self.current_chat_user, initial_load=False)

    def restore_scroll_position(self, position):
        scrollbar = self.chat_messages.verticalScrollBar()

        scrollbar.setValue(position)

    def get_first_visible_item(self):
        scrollbar = self.chat_messages.verticalScrollBar()

        scroll_position = scrollbar.value()
        return scroll_position
    def scroll_to_bottom(self):
        self.chat_messages.verticalScrollBar().setValue(
            self.chat_messages.verticalScrollBar().maximum()
        )




    def scroll_to_item(self, item):
        if item:
            self.chat_messages.ensureWidgetVisible(item)
    def check_scroll_position(self):
        if self.chat_messages.verticalScrollBar().value() == 0 and not self.all_messages_loaded:
            self.load_timer.start(200)

    def clear_chat_messages(self):
        self.main_window.clear_chat_messages()

    def add_message_to_chat(self, content, sender, timestamp, is_own, id, reply_to=None):
        self.main_window.add_message_to_chat(
            content=content,
            sender=sender,
            timestamp=timestamp,
            id=id,
            is_own=is_own,
            reply_info=reply_to
        )

    def prepend_message_to_chat(self, content, sender, timestamp, is_own, id, reply_to=None):
        message_widget = MessageWidget(
            content,
            sender,
            timestamp,
            id,
            is_own,
            self.main_window.dark_theme,
            reply_to=reply_to,
            main_window=self.main_window
        )

        layout = self.chat_messages.widget().layout()
        layout.insertWidget(
            0,
            message_widget,
            alignment=Qt.AlignBottom | Qt.AlignRight if is_own else Qt.AlignBottom | Qt.AlignLeft
        )
        return message_widget