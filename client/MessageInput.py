from PyQt5.QtCore import Qt, QEvent
from PyQt5.QtWidgets import QTextEdit, QHBoxLayout, QLineEdit, QWidget

class MessageInput(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.text_edit = QTextEdit()
        self.text_edit.setAcceptRichText(False)
        self.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.text_edit.textChanged.connect(self.adjust_height)
        self.text_edit.installEventFilter(self)
        self.layout.addWidget(self.text_edit)
        self.setAutoFillBackground(True)

        self.max_height = 150

    def eventFilter(self, obj, event):
        if obj == self.text_edit and event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Return and not event.modifiers() & Qt.ShiftModifier:
                window = self.window()
                if hasattr(window, 'send_message'):
                    window.send_message()
                    return True
            elif event.key() == Qt.Key_Escape:
                window = self.window()
                window.response_to = None
                if hasattr(window, 'response_container'):
                    window.response_container.hide()
                    return True
        return super().eventFilter(obj, event)
    def adjust_height(self):
        doc_height = self.text_edit.document().size().height()

        margins = self.text_edit.contentsMargins()
        new_height = min(doc_height + margins.top() + margins.bottom(), self.maximumHeight())
        self.setFixedHeight(max(new_height, self.minimumHeight()))

    def setStyleSheet(self, style):
        super().setStyleSheet(style)
        self.text_edit.setStyleSheet(style)


    def setFont(self, font):
        self.text_edit.setFont(font)

    def setPlaceholderText(self, text):
        self.text_edit.setPlaceholderText(text)

    def clear(self):
        self.text_edit.clear()

    def toPlainText(self):
        return self.text_edit.toPlainText()