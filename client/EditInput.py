from PyQt5.QtCore import QEvent, Qt

from MessageInput import MessageInput

class EditMessage(MessageInput):
    def eventFilter(self, obj, event):
        if obj == self.text_edit and event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Return and not event.modifiers() & Qt.ShiftModifier:
                window = self.window()
                if hasattr(window, 'edit_message'):
                    window.edit_message()
                    return True
            elif event.key() == Qt.Key_Escape:
                window = self.window()
                window.response_to = None
                if hasattr(window, 'wtf_container'):
                    window.wtf_container.hide()
                    return True
        return super().eventFilter(obj, event)