"""views/quiz_overlay.py — Оверлей математического вопроса поверх GameView."""

import arcade
import arcade.gui
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    QUIZ_TIME_LIMIT,
    COLOR_CORRECT, COLOR_WRONG,
)
from systems.quiz_manager import Question


class QuizOverlay:
    """Отображает вопрос поверх игры, останавливает геймплей на время ответа."""

    def __init__(self, game_view) -> None:
        """Инициализирует оверлей.

        Args:
            game_view: Ссылка на GameView для callbacks.
        """
        self.game_view = game_view
        self.active: bool = False
        self.question: Question | None = None
        self.timer: float = 0.0
        self.flash_timer: float = 0.0
        self.flash_color: tuple | None = None
        self.result_shown: bool = False

        # Callback при завершении: on_answer(correct: bool)
        self.on_answer = None

        self.ui_manager = arcade.gui.UIManager()
        self._answer_buttons: list[arcade.gui.UIFlatButton] = []

    def show(self, question: Question, on_answer) -> None:
        """Показывает оверлей с заданным вопросом.

        Args:
            question: Объект вопроса.
            on_answer: Callable(correct: bool) — вызывается после ответа.
        """
        self.question = question
        self.on_answer = on_answer
        self.timer = QUIZ_TIME_LIMIT
        self.active = True
        self.flash_timer = 0.0
        self.flash_color = None
        self.result_shown = False
        self._build_ui()
        self.ui_manager.enable()

    def hide(self) -> None:
        """Скрывает оверлей и очищает UI."""
        self.active = False
        self.question = None
        self.ui_manager.clear()
        self.ui_manager.disable()

    def _build_ui(self) -> None:
        """Создаёт кнопки вариантов ответа."""
        self.ui_manager.clear()
        self._answer_buttons = []

        if self.question is None:
            return

        layout = arcade.gui.UIBoxLayout(space_between=12)

        for idx, option_text in enumerate(self.question.options):
            btn = arcade.gui.UIFlatButton(text=option_text, width=380, height=52)
            btn.on_click = self._make_answer_handler(idx)
            layout.add(btn)
            self._answer_buttons.append(btn)

        btn_cancel = arcade.gui.UIFlatButton(text="Отмена", width=200, height=40)
        btn_cancel.on_click = lambda _: self._answer(-1)
        layout.add(btn_cancel)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="center", align_y=-80)
        self.ui_manager.add(anchor)

    def _make_answer_handler(self, idx: int):
        """Создаёт обработчик нажатия варианта ответа."""
        def handler(event):
            self._answer(idx)
        return handler

    def _answer(self, idx: int) -> None:
        """Обрабатывает выбор ответа.

        Args:
            idx: Индекс выбранного варианта (-1 = отмена).
        """
        if self.result_shown or self.question is None:
            return
        self.result_shown = True
        self.ui_manager.disable()

        if idx == -1:
            # Отмена — считается как неверный ответ
            self.flash_color = tuple(COLOR_WRONG) + (180,)
            self.flash_timer = 0.5
            if self.on_answer:
                self.on_answer(False)
            return

        correct = (idx == self.question.correct)
        if correct:
            self.flash_color = tuple(COLOR_CORRECT) + (160,)
            from entities.particles import create_explosion, CORRECT_ANSWER_COLORS
            create_explosion(
                SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2,
                CORRECT_ANSWER_COLORS,
                self.game_view.particle_list,
                count=30,
            )
        else:
            self.flash_color = tuple(COLOR_WRONG) + (160,)
            from entities.particles import create_explosion, WRONG_ANSWER_COLORS
            create_explosion(
                SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2,
                WRONG_ANSWER_COLORS,
                self.game_view.particle_list,
                count=20,
            )

        self.flash_timer = 0.6
        if self.on_answer:
            self.on_answer(correct)

    def update(self, delta_time: float) -> None:
        """Обновляет таймер вопроса и эффект вспышки."""
        if not self.active:
            return

        if self.flash_timer > 0:
            self.flash_timer -= delta_time
            if self.flash_timer <= 0:
                self.hide()
            return

        self.timer -= delta_time
        if self.timer <= 0 and not self.result_shown:
            self.result_shown = True
            self.flash_color = tuple(COLOR_WRONG) + (160,)
            self.flash_timer = 0.6
            if self.on_answer:
                self.on_answer(False)

    def draw(self) -> None:
        """Рисует затемнение, панель вопроса и кнопки ответов."""
        if not self.active or self.question is None:
            return

        # Затемнение фона
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 160)
        )

        # Вспышка результата
        if self.flash_color and self.flash_timer > 0:
            alpha = int(200 * (self.flash_timer / 0.6))
            color = self.flash_color[:3] + (alpha,)
            arcade.draw_lrbt_rectangle_filled(
                0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, color
            )

        # Панель вопроса
        panel_w, panel_h = 700, 360
        px = SCREEN_WIDTH / 2 - panel_w / 2
        py = SCREEN_HEIGHT / 2 + 40

        arcade.draw_lrbt_rectangle_filled(
            px, px + panel_w,
            py, py + panel_h,
            (20, 20, 50, 230),
        )
        arcade.draw_lrbt_rectangle_outline(
            px, px + panel_w,
            py, py + panel_h,
            (100, 100, 200), 3,
        )

        # Заголовок панели
        diff_labels = {"easy": "Лёгкий", "medium": "Средний", "hard": "Сложный"}
        diff_text = diff_labels.get(self.question.difficulty, "")
        arcade.draw_text(
            f"Математический вопрос  [{diff_text}]",
            SCREEN_WIDTH / 2, py + panel_h - 30,
            (180, 180, 255), font_size=16,
            anchor_x="center", anchor_y="center",
        )

        # Таймер
        time_color = arcade.color.GREEN if self.timer > 7 else (
            arcade.color.YELLOW if self.timer > 4 else arcade.color.RED
        )
        arcade.draw_text(
            f"⏱ {max(0, self.timer):.1f} сек",
            px + panel_w - 20, py + panel_h - 30,
            time_color, font_size=15,
            anchor_x="right", anchor_y="center",
        )

        # Текст вопроса (с переносом)
        q_text = self.question.text
        arcade.draw_text(
            q_text,
            SCREEN_WIDTH / 2, py + panel_h - 90,
            arcade.color.WHITE, font_size=22,
            anchor_x="center", anchor_y="center",
            bold=True,
            multiline=True, width=660,
        )

        # Прогресс-бар таймера
        bar_total = panel_w - 40
        bar_filled = bar_total * max(0, self.timer) / QUIZ_TIME_LIMIT
        bar_y = py + 14
        arcade.draw_lrbt_rectangle_filled(
            px + 20, px + 20 + bar_total, bar_y, bar_y + 8, (50, 50, 50)
        )
        arcade.draw_lrbt_rectangle_filled(
            px + 20, px + 20 + bar_filled, bar_y, bar_y + 8, time_color
        )

        # Кнопки вариантов ответа
        self.ui_manager.draw()
