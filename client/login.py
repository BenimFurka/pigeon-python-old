import json
import os
import re
import sys

import requests
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QLabel, QStackedWidget, \
    QDesktopWidget, QTextEdit
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtCore import Qt

from Cipher import Cipher
from app import MainWindow

class CustomButton(QPushButton):
    def __init__(self, text):
        super().__init__(text)
        self.setStyleSheet("""
        * { font-family: 'Arial'; }
        QPushButton {
        background-color: #4CAF50;
        border: none;
        color: white;
        padding: 10px 20px;
        text-align: center;
        font-size: 16px;
        margin: 4px 2px;
        border-radius: 12px;
        }
        QPushButton:hover {
        background-color: #45a049;
        }
        """)
        self.setFixedWidth(200)

class HoverLabel(QLabel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setStyleSheet("color: gray;")
        self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self, event):
        self.setStyleSheet("color: gray; text-decoration: underline;")

    def leaveEvent(self, event):
        self.setStyleSheet("color: gray; text-decoration: none;")
class LoginRegisterWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

        with open('config.json', 'r') as file:
            data = json.load(file)

        self.domain = data.get('domain')
        self.port = data.get('port')
        self.ssl = data.get('ssl')

        self.user_data_file = "user_data.json"


    def initUI(self):
        self.setGeometry(300, 300, 300, 400)
        self.setWindowTitle('Pigeon: Вход / Регистрация')
        self.setWindowIcon(QIcon("logo.ico"))

        self.stacked_widget = QStackedWidget()
        self.register_widget = self.create_register_widget()
        self.login_widget = self.create_login_widget()

        self.stacked_widget.addWidget(self.register_widget)
        self.stacked_widget.addWidget(self.login_widget)

        main_layout = QVBoxLayout()
        main_layout.addWidget(self.stacked_widget)


        warning = QLabel('Не указывайте реальный пароль\nэто неофициальный сервер!')
        warning.setStyleSheet("color: gray;")
        warning.setAlignment(Qt.AlignCenter)
        warning.setFont(QFont('Arial', 10))
        main_layout.addWidget(warning)

        self.setLayout(main_layout)

        qtRectangle = self.frameGeometry()
        centerPoint = QDesktopWidget().availableGeometry().center()
        qtRectangle.moveCenter(centerPoint)
        self.move(qtRectangle.topLeft())


        self.setFixedSize(self.size())

    def create_register_widget(self):
        widget = QWidget()

        layout = QVBoxLayout()

        title = QLabel('Регистрация')
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont('Arial', 16))

        self.register_error_label = QTextEdit()
        self.register_error_label.setStyleSheet("""
            QTextEdit {
                color: red;
                border: none;
                background-color: transparent;
            }
        """)
        self.register_error_label.setFixedWidth(250)
        self.register_error_label.setReadOnly(True)
        self.register_error_label.setFixedHeight(50)
        self.register_error_label.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        name = QLineEdit()
        name.setPlaceholderText('Отображаемое Имя')
        name.setStyleSheet("""
        QLineEdit {
        padding: 10px;
        border: 2px solid #ccc;
        border-radius: 10px;
        font-size: 14px;
        }
        """)

        user_id = QLineEdit()
        user_id.setPlaceholderText('Уникальный ID')
        user_id.setStyleSheet(name.styleSheet())

        password = QLineEdit()
        password.setPlaceholderText('Пароль')
        password.setEchoMode(QLineEdit.Password)
        password.setStyleSheet(name.styleSheet())

        register_button = CustomButton('Регистрация')
        register_button.clicked.connect(lambda: self.register(name.text(), user_id.text(), password.text()))

        login_link = HoverLabel('Есть аккаунт? Войти')
        login_link.mousePressEvent = self.switch_to_login

        user_id.setFixedWidth(200)
        name.setFixedWidth(200)
        password.setFixedWidth(200)

        layout.addWidget(title, alignment=Qt.AlignCenter)
        layout.addWidget(self.register_error_label, alignment=Qt.AlignCenter)
        layout.addWidget(name, alignment=Qt.AlignCenter)
        layout.addWidget(user_id, alignment=Qt.AlignCenter)
        layout.addWidget(password, alignment=Qt.AlignCenter)
        layout.addWidget(register_button, alignment=Qt.AlignCenter)
        layout.addWidget(login_link, alignment=Qt.AlignCenter)

        widget.setLayout(layout)
        return widget

    def create_login_widget(self):
        widget = QWidget()

        layout = QVBoxLayout()

        title = QLabel('Вход')
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont('Arial', 18))

        self.login_error_label = QTextEdit()
        self.login_error_label.setStyleSheet("""
                    QTextEdit {
                        color: red;
                        border: none;
                        background-color: transparent;
                    }
                """)
        self.login_error_label.setReadOnly(True)
        self.login_error_label.setFixedHeight(50)
        self.login_error_label.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        user_id = QLineEdit()
        user_id.setPlaceholderText('Уникальный ID')
        user_id.setStyleSheet("""
        QLineEdit {
        padding: 10px;
        border: 2px solid #ccc;
        border-radius: 10px;
        font-size: 14px;
        }
        """)

        password = QLineEdit()
        password.setPlaceholderText('Пароль')
        password.setEchoMode(QLineEdit.Password)
        password.setStyleSheet(user_id.styleSheet())

        login_button = CustomButton('Вход')
        login_button.clicked.connect(lambda: self.login(user_id.text(), password.text()))

        register_link = HoverLabel('Нет аккаунта? Регистрация')
        register_link.mousePressEvent = self.switch_to_register
        user_id.setFixedWidth(200)
        password.setFixedWidth(200)

        layout.addWidget(title, alignment=Qt.AlignCenter)
        layout.addWidget(self.login_error_label, alignment=Qt.AlignCenter)
        layout.addWidget(user_id, alignment=Qt.AlignCenter)
        layout.addWidget(password, alignment=Qt.AlignCenter)
        layout.addWidget(login_button, alignment=Qt.AlignCenter)
        layout.addWidget(register_link, alignment=Qt.AlignCenter)

        widget.setLayout(layout)
        return widget

    def register(self, display_name, username, password):
        if not display_name:
            self.register_error_label.setText("Введите отображаемое имя")

            return

        if not re.match(r'^[a-z0-9_-]+$', username):
            self.register_error_label.setText(
                "В уникальном ID могут быть только английские буквы в нижнем регистре, цифры, дефисы и подчёркивания")
            return

        if len(username) < 3 or len(username) > 20:
            self.register_error_label.setText("Длина уникального ID должна быть от 3 до 20 символов")
            return

        if len(password) < 6:
            self.register_error_label.setText("Пароль должен быть не менее 6 символов")
            return

        cipher = Cipher(seed=username)
        passwordencoded = cipher.encode(password)

        try:
            response = requests.post(f"http{'s' if self.ssl else ''}://{self.domain}:{self.port}/register", json={
                "username": username,
                "display_name": display_name,
                "password": passwordencoded
            })
            response.raise_for_status()
            self.save_user_data(username, password)
            self.show_main_window(username, password)
        except requests.exceptions.RequestException as e:
            if response.status_code == 400 and "Username already exists" in response.text:
                self.register_error_label.setText("Этот уникальный ID уже занят")
            else:
                self.register_error_label.setText(f"Ошибка: {str(e)}")

    def login(self, username, password):
        if not username:
            self.login_error_label.setText("Введите уникальный ID")

            return

        if not password:
            self.login_error_label.setText("Введите пароль")
            return

        if not re.match(r'^[a-z0-9_-]+$', username):
            self.login_error_label.setText("Неверный формат ID")
            return

        try:
            cipher = Cipher(seed=username)
            passwordencoded = cipher.encode(password)
            response = requests.post(f"http{'s' if self.ssl else ''}://{self.domain}:{self.port}/login", json={
                "username": username,
                "password": passwordencoded
            })

            print(response)
            if response.status_code == 200:
                self.save_user_data(username, password)
                self.show_main_window(username, password)
        except requests.exceptions.RequestException as e:
            if response.status_code == 401:
                self.login_error_label.setText("Неверный ID или пароль")
            else:
                self.login_error_label.setText(f"Ошибка: {str(e)}")

    def save_user_data(self, username, password):
        try:
            with open('user_data.json', 'w') as f:
                json.dump({"username": username, "password": password}, f)

        except IOError:
            print("Ошибка при сохранении данных пользователя")

    def check_existing_user(self):
        try:
            with open('user_data.json', 'r') as f:
                user_data = json.load(f)
            cipher = Cipher(seed=user_data['username'])
            user_data['password'] = cipher.encode(user_data['password'])

            response = requests.post("http://127.0.0.1:8000/login", json=user_data)
            if response.status_code == 200:

                self.show_main_window(user_data['username'], user_data['password'])
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        except requests.exceptions.RequestException:
            print("Ошибка при проверке существующего пользователя")
    def show_main_window(self, username, password):
        self.hide()

        print("Показываем MainWindow")

        self.main_window = MainWindow(username=username, password=password)
        self.main_window.show()
    def check_saved_login(self):
        if os.path.exists(self.user_data_file):
            with open(self.user_data_file, "r") as file:
                data = json.load(file)
            cipher = Cipher(seed=data['username'])
            password = cipher.encode(data['password'])
            validate = self.validate_login(data["username"], password)
            print(validate)
            if validate == True:
                self.show_main_window(data["username"], data['password'])
                return True
            elif not validate == False:
                try:
                    error = str(validate[1])
                except:
                    error = str(validate[0])
                print(error)
                self.register_error_label.setText(error)
                self.login_error_label.setText(error)
                return False
        return False
    def validate_login(self, username, password):
        try:
            response = requests.post(f"http{'s' if self.ssl else ''}://{self.domain}:{self.port}/login", json={"username": username, "password": password})
            return response.status_code == 200 if response.status_code == 200 else response.text
        except Exception as e:
            return (False, e.args)
    def switch_to_login(self, event):
        self.stacked_widget.setCurrentIndex(1)

        self.login_error_label.clear()

    def switch_to_register(self, event):
        self.stacked_widget.setCurrentIndex(0)

        self.register_error_label.clear()


