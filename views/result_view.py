"""views/result_view.py — Экран победы или поражения."""

import random
import arcade
import arcade.gui
from constants import SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_DARK_BG
from entities.particles import create_explosion, CORRECT_ANSWER_COLORS, EXPLOSION_COLORS


class ResultView(arcade.View):
    """Отображает итоги уровня: статистику, очки, кнопки перехода."""

    def __init__(
        self,
        victory: bool,
        level: int,
        score: int,
        kills: int,
        correct_answers: int,
        total_answers: int,
        lives: int,
    ) -> None:
        """Инициализирует экран результата.

        Args:
            victory: True — победа, False — поражение.
            level: Номер уровня.
            score: Итоговые очки.
            kills: Убито врагов.
            correct_answers: Правильных ответов.
            total_answers: Всего ответов.
            lives: Оставшихся жизней.
        """
        super().__init__()
        self.victory = victory
        self.level = level
        self.score = score
        self.kills = kills
        self.correct_answers = correct_answers
        self.total_answers = total_answers
        self.lives = lives

        self.particle_list = arcade.SpriteList()
        self.confetti_timer: float = 0.0
        self.ui_manager = arcade.gui.UIManager()
        self._build_ui()

    def _build_ui(self) -> None:
        """Создаёт кнопки результирующего экрана."""
        layout = arcade.gui.UIBoxLayout(space_between=14)

        if self.victory and self.level < 3:
            btn_next = arcade.gui.UIFlatButton(text="Следующий уровень →", width=300, height=52)
            btn_next.on_click = self._on_next_level
            layout.add(btn_next)

        btn_retry = arcade.gui.UIFlatButton(text="Повторить уровень", width=280, height=52)
        btn_retry.on_click = self._on_retry
        layout.add(btn_retry)

        btn_menu = arcade.gui.UIFlatButton(text="В главное меню", width=280, height=52)
        btn_menu.on_click = self._on_menu
        layout.add(btn_menu)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="center", align_y=-180)
        self.ui_manager.add(anchor)

    def _on_next_level(self, event) -> None:
        """Переходит к следующему уровню."""
        from views.game_view import GameView
        self.ui_manager.disable()
        self.window.show_view(GameView(level=self.level + 1))

    def _on_retry(self, event) -> None:
        """Повторяет текущий уровень."""
        from views.game_view import GameView
        self.ui_manager.disable()
        self.window.show_view(GameView(level=self.level))

    def _on_menu(self, event) -> None:
        """Возвращается в главное меню."""
        from views.menu_view import MenuView
        self.ui_manager.disable()
        self.window.show_view(MenuView())

    def on_show_view(self) -> None:
        """Активирует UI и запускает конфетти при победе."""
        self.ui_manager.enable()
        arcade.set_background_color(COLOR_DARK_BG)
        if self.victory:
            self._spawn_confetti()

    def on_hide_view(self) -> None:
        """Деактивирует UI."""
        self.ui_manager.disable()

    def _spawn_confetti(self) -> None:
        """Создаёт конфетти-частицы при победе."""
        colors = CORRECT_ANSWER_COLORS + [(255, 215, 0), (200, 50, 255), (50, 200, 255)]
        for _ in range(6):
            x = random.randint(100, SCREEN_WIDTH - 100)
            y = random.randint(300, SCREEN_HEIGHT - 100)
            create_explosion(x, y, colors, self.particle_list, count=12)

    def on_update(self, delta_time: float) -> None:
        """Обновляет частицы и периодически добавляет конфетти."""
        self.particle_list.update(delta_time)

        # Удаляем мёртвые частицы
        dead = [p for p in self.particle_list if p.is_dead()]
        for p in dead:
            p.remove_from_sprite_lists()

        if self.victory:
            self.confetti_timer += delta_time
            if self.confetti_timer > 1.5:
                self.confetti_timer = 0.0
                self._spawn_confetti()

    def on_draw(self) -> None:
        """Рисует экран результата."""
        self.clear()

        # Фон
        bg_color = (10, 30, 10) if self.victory else (30, 10, 10)
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, bg_color)

        # Частицы
        self.particle_list.draw()

        # Заголовок
        title = "Уровень пройден!" if self.victory else "Ядро знаний разрушено!"
        title_color = arcade.color.GOLD if self.victory else arcade.color.RED
        arcade.draw_text(
            title,
            SCREEN_WIDTH / 2, SCREEN_HEIGHT - 120,
            title_color, font_size=44,
            anchor_x="center", bold=True,
        )

        # Подзаголовок уровня
        arcade.draw_text(
            f"Уровень {self.level}",
            SCREEN_WIDTH / 2, SCREEN_HEIGHT - 175,
            (180, 180, 180), font_size=20,
            anchor_x="center",
        )

        # Статистика
        stats_y = SCREEN_HEIGHT - 240
        self._draw_stat("Очки:", str(self.score), stats_y, arcade.color.GOLD)
        self._draw_stat("Уничтожено врагов:", str(self.kills), stats_y - 44)

        acc = (
            f"{self.correct_answers}/{self.total_answers} "
            f"({self.correct_answers / max(1, self.total_answers) * 100:.0f}%)"
        )
        self._draw_stat("Правильных ответов:", acc, stats_y - 88)
        self._draw_stat("Осталось жизней:", str(self.lives), stats_y - 132)

        # Оценка
        pct = self.correct_answers / max(1, self.total_answers) * 100
        grade = "Отлично!" if pct >= 80 else "Хорошо!" if pct >= 60 else "Можно лучше"
        arcade.draw_text(
            f"Точность ответов: {grade}",
            SCREEN_WIDTH / 2, stats_y - 185,
            (150, 200, 255), font_size=17,
            anchor_x="center",
        )

        self.ui_manager.draw()

    def _draw_stat(
        self,
        label: str,
        value: str,
        y: float,
        value_color: tuple = (255, 255, 255),
    ) -> None:
        """Рисует строку статистики (метка слева, значение справа)."""
        center_x = SCREEN_WIDTH / 2
        arcade.draw_text(
            label, center_x - 20, y,
            (180, 180, 200), font_size=19,
            anchor_x="right",
        )
        arcade.draw_text(
            value, center_x + 20, y,
            value_color, font_size=19, bold=True,
        )
