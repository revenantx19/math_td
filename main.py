"""main.py — Точка входа в игру MathTD — Защита разума."""

import os
import arcade
from constants import SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, FPS


def _ensure_data_dir() -> None:
    """Создаёт директорию data/, если она не существует."""
    os.makedirs("data", exist_ok=True)


def main() -> None:
    """Инициализирует окно и запускает игру."""
    _ensure_data_dir()

    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
    window.set_update_rate(1 / FPS)

    from views.menu_view import MenuView
    menu = MenuView()
    window.show_view(menu)

    arcade.run()


if __name__ == "__main__":
    main()
