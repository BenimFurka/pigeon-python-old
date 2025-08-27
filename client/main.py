from PyQt5.QtWidgets import QApplication
import sys
from login import LoginRegisterWindow
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = LoginRegisterWindow()
    if not window.check_saved_login():
        window.show()

    sys.exit(app.exec_())
