import arcade
import arcade.gui
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    QUIZ_TIME_LIMIT,
    COLOR_CORRECT, COLOR_WRONG,
)
from systems.quiz_manager import Question


class QuizOverlay:

    def __init__(self, game_view) -> None:
        self.game_view = game_view
        self.active: bool = False
        self.question: Question | None = None
        self.timer: float = 0.0
        self.flash_timer: float = 0.0
        self.flash_color: tuple | None = None
        self.result_shown: bool = False

        self.on_answer = None

        self.ui_manager = arcade.gui.UIManager()
        self._answer_buttons: list[arcade.gui.UIFlatButton] = []

    def show(self, question: Question, on_answer) -> None:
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
        self.active = False
        self.question = None
        self.ui_manager.clear()
        self.ui_manager.disable()

    def _build_ui(self) -> None:
        self.ui_manager.clear()
        self._answer_buttons = []

        if self.question is None:
            return

        layout = arcade.gui.UIBoxLayout(space_between=10)

        for idx, option_text in enumerate(self.question.options):
            btn = arcade.gui.UIFlatButton(text=option_text, width=380, height=48)
            btn.on_click = self._make_answer_handler(idx)
            layout.add(btn)
            self._answer_buttons.append(btn)

        btn_cancel = arcade.gui.UIFlatButton(text="Отмена", width=200, height=38)
        btn_cancel.on_click = lambda _: self._answer(-1)
        layout.add(btn_cancel)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="center", align_y=-69)
        self.ui_manager.add(anchor)

    def _make_answer_handler(self, idx: int):
        def handler(event):
            self._answer(idx)
        return handler

    def _answer(self, idx: int) -> None:
        if self.result_shown or self.question is None:
            return
        self.result_shown = True
        self.ui_manager.disable()

        if idx == -1:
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
        if not self.active or self.question is None:
            return

        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 160)
        )

        if self.flash_color and self.flash_timer > 0:
            alpha = int(200 * (self.flash_timer / 0.6))
            color = self.flash_color[:3] + (alpha,)
            arcade.draw_lrbt_rectangle_filled(
                0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, color
            )

        panel_w, panel_h = 700, 480
        px = SCREEN_WIDTH // 2 - panel_w // 2
        py = SCREEN_HEIGHT // 2 - panel_h // 2
        overlay_top = py + panel_h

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

        diff_labels = {"easy": "Лёгкий", "medium": "Средний", "hard": "Сложный"}
        diff_text = diff_labels.get(self.question.difficulty, "")
        arcade.draw_text(
            f"Математический вопрос  [{diff_text}]",
            SCREEN_WIDTH / 2, overlay_top - 30,
            (180, 180, 255), font_size=16,
            anchor_x="center", anchor_y="center",
        )

        time_color = arcade.color.GREEN if self.timer > 7 else (
            arcade.color.YELLOW if self.timer > 4 else arcade.color.RED
        )
        arcade.draw_text(
            f"⏱ {max(0, self.timer):.1f} сек",
            px + panel_w - 20, overlay_top - 30,
            time_color, font_size=15,
            anchor_x="right", anchor_y="center",
        )

        arcade.draw_text(
            self.question.text,
            SCREEN_WIDTH / 2, overlay_top - 90,
            arcade.color.WHITE, font_size=22,
            anchor_x="center", anchor_y="center",
            bold=True,
            multiline=True, width=660,
        )

        bar_total = panel_w - 40
        bar_filled = bar_total * max(0, self.timer) / QUIZ_TIME_LIMIT
        bar_y = overlay_top - 140
        arcade.draw_lrbt_rectangle_filled(
            px + 20, px + 20 + bar_total, bar_y, bar_y + 8, (50, 50, 50)
        )
        arcade.draw_lrbt_rectangle_filled(
            px + 20, px + 20 + bar_filled, bar_y, bar_y + 8, time_color
        )

        self.ui_manager.draw()
