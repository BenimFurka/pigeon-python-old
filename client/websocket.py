import asyncio
import websockets
import json
from PyQt5.QtCore import QThread, pyqtSignal

from Cipher import Cipher


class WebSocketClient(QThread):
    new_message = pyqtSignal(str, str, str, str, int,
                             object)  # sender, content, timestamp, sender_username, message_id, reply_to
    status_update = pyqtSignal(str, str)
    connection_status = pyqtSignal(bool)
    message_deleted = pyqtSignal(int)  # message_id, sender
    message_updated = pyqtSignal(int, str)  # message_id, new_content
    online_users_update = pyqtSignal(list)  # список онлайн пользователей
    def __init__(self, username, password, server_url):
        super().__init__()

        self.username = username
        self.oldpassword = password
        self.cipher = Cipher(seed=self.username)
        self.password = self.cipher.encode(password)
        self.password = self.password.replace("/", "wt!wt")
        self.server_url = server_url
        self.ws = None
        self.running = True

    async def connect(self):
        while self.running:
            try:
                self.password = self.cipher.encode(self.oldpassword)
                self.password = self.password.replace("/", "wt!wt")
                self.ws = await websockets.connect(f"{self.server_url}/ws/{self.username}/{self.password}")
                self.connection_status.emit(True)
                await self.receive_messages()
            except (websockets.ConnectionClosed, OSError) as e:
                print(f"Соединение потеряно: {e}")
                self.connection_status.emit(False)
                await asyncio.sleep(10)
            except Exception as e:
                print(f"Неожиданная ошибка: {e}")
                await asyncio.sleep(10)

    async def receive_messages(self):
        while self.running:
            try:
                message = await asyncio.wait_for(self.ws.recv(), timeout=1.0)

                data = json.loads(message)
                self.process_message(data)
            except asyncio.TimeoutError:
                pass
            except websockets.ConnectionClosed:
                print("WebSocket соединение закрыто")
                break

    def process_message(self, data):
        message_type = data.get('type')

        if message_type == 'chat_message':
            sender = data['sender']
            content = data['content']
            timestamp = data['timestamp']
            sender_username = data['sender_username']
            message_id = data.get('id', 0)
            reply_to = data.get('reply_to')

            reply_info = None
            if reply_to:
                reply_info = {
                    'id': reply_to.get('id'),
                    'sender': reply_to.get('sender'),
                    'content': reply_to.get('content')
                }

            self.new_message.emit(sender, content, timestamp, sender_username, message_id, reply_info)

        elif message_type == 'status_update':
            self.status_update.emit(data['username'], data['status'])
        elif message_type == 'online_users':
            self.online_users_update.emit(data['users'])

        elif message_type == 'message_deleted':
            self.message_deleted.emit(data['message_id'])
        elif message_type == 'message_updated':
            self.message_updated.emit(data['message_id'], data['new_content'])\

        else:
            print(f"Получено неизвестное сообщение: {data}")

    def run(self):
        asyncio.run(self.connect())

    def stop(self):
        self.running = False