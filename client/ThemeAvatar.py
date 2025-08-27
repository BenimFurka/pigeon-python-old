from PyQt5.QtWidgets import QLabel
from PyQt5.QtGui import QPixmap, QPainter, QPainterPath
from PyQt5.QtCore import Qt, QRectF

from Avatar import Avatar


class ThemeAvatar(Avatar):
    def __init__(self, size=50, dark_theme=False):
        super().__init__(size)
        self.dark_theme = dark_theme
        self.load_theme_avatar()

    def load_theme_avatar(self):
        theme = "dark" if self.dark_theme else "light"
        image_path = f"data/settings/{theme}_theme.jpg"
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            print(f"Ошибка загрузки изображения: {image_path}")
            return
        rounded_pixmap = self.round_corners(pixmap, self.size, self.size)
        self.setPixmap(rounded_pixmap)

    def toggle_theme(self):
        self.dark_theme = not self.dark_theme
        self.load_theme_avatar()