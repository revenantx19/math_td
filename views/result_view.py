import random
import arcade
import arcade.gui
from constants import SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_DARK_BG
from entities.particles import create_explosion, CORRECT_ANSWER_COLORS, EXPLOSION_COLORS


class ResultView(arcade.View):

    def __init__(
        self,
        victory: bool,
        level: int,
        score: int,
        kills: int,
        correct_answers: int,
        total_answers: int,
        lives: int,
        score_manager=None,
    ) -> None:
        super().__init__()
        self.victory = victory
        self.level = level
        self.score = score
        self.kills = kills
        self.correct_answers = correct_answers
        self.total_answers = total_answers
        self.lives = lives
        self.score_manager = score_manager

        self.name_saved: bool = score_manager is None

        self.particle_list = arcade.SpriteList()
        self.confetti_timer: float = 0.0
        self.ui_manager = arcade.gui.UIManager()
        self.name_input: arcade.gui.UIInputText | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.ui_manager.clear()

        if not self.name_saved:
            self._build_name_input_ui()
        else:
            self._build_navigation_ui()

        self.ui_manager.enable()

    def _build_name_input_ui(self) -> None:
        layout = arcade.gui.UIBoxLayout(space_between=16)

        label = arcade.gui.UILabel(
            text="Введите ваш ник:",
            font_size=18,
            text_color=arcade.color.WHITE,
        )
        self.name_input = arcade.gui.UIInputText(
            width=300, height=46, text="Игрок",
            font_size=16, text_color=(255, 255, 255, 255),
        )
        notice = arcade.gui.UILabel(
            text="Результат попадёт в таблицу рекордов!",
            font_size=13,
            text_color=(190, 190, 220),
        )
        btn_save = arcade.gui.UIFlatButton(
            text="Сохранить результат", width=280, height=48
        )
        btn_save.on_click = self._on_save_name
        btn_skip = arcade.gui.UIFlatButton(
            text="Пропустить", width=180, height=40
        )
        btn_skip.on_click = lambda _: self._on_save_name(None)

        layout.add(label)
        layout.add(self.name_input)
        layout.add(notice)
        layout.add(btn_save)
        layout.add(btn_skip)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="center", align_y=-30)
        self.ui_manager.add(anchor)

    def _build_navigation_ui(self) -> None:
        layout = arcade.gui.UIBoxLayout(space_between=14)

        if self.victory and self.level < 3:
            btn_next = arcade.gui.UIFlatButton(
                text="Следующий уровень →", width=300, height=52
            )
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

    def _on_save_name(self, event) -> None:
        if self.score_manager is not None:
            name = "Игрок"
            if self.name_input is not None:
                name = (self.name_input.text or "").strip() or "Игрок"
            self.score_manager.save_score(self.level, player_name=name)
        self.name_saved = True
        self._build_ui()

    def _on_next_level(self, event) -> None:
        from views.game_view import GameView
        self.ui_manager.disable()
        self.window.show_view(GameView(level=self.level + 1))

    def _on_retry(self, event) -> None:
        from views.game_view import GameView
        self.ui_manager.disable()
        self.window.show_view(GameView(level=self.level))

    def _on_menu(self, event) -> None:
        from views.menu_view import MenuView
        self.ui_manager.disable()
        self.window.show_view(MenuView())

    def on_show_view(self) -> None:
        self.ui_manager.enable()
        arcade.set_background_color(COLOR_DARK_BG)
        if self.victory:
            self._spawn_confetti()

    def on_hide_view(self) -> None:
        self.ui_manager.disable()

    def _spawn_confetti(self) -> None:
        colors = CORRECT_ANSWER_COLORS + [(255, 215, 0), (200, 50, 255), (50, 200, 255)]
        for _ in range(6):
            x = random.randint(100, SCREEN_WIDTH - 100)
            y = random.randint(300, SCREEN_HEIGHT - 100)
            create_explosion(x, y, colors, self.particle_list, count=12)

    def on_update(self, delta_time: float) -> None:
        self.particle_list.update(delta_time)
        dead = [p for p in self.particle_list if p.is_dead()]
        for p in dead:
            p.remove_from_sprite_lists()

        if self.victory:
            self.confetti_timer += delta_time
            if self.confetti_timer > 1.5:
                self.confetti_timer = 0.0
                self._spawn_confetti()

    def on_draw(self) -> None:
        self.clear()

        bg_color = (10, 30, 10) if self.victory else (30, 10, 10)
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, bg_color)

        self.particle_list.draw()

        title = "Уровень пройден!" if self.victory else "Ядро знаний разрушено!"
        title_color = arcade.color.GOLD if self.victory else arcade.color.RED
        arcade.draw_text(
            title, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 100,
            title_color, font_size=42, anchor_x="center", bold=True,
        )

        arcade.draw_text(
            f"Уровень {self.level}",
            SCREEN_WIDTH / 2, SCREEN_HEIGHT - 155,
            (180, 180, 180), font_size=20, anchor_x="center",
        )

        stats_y = SCREEN_HEIGHT - 220
        self._draw_stat("Очки:", str(self.score), stats_y, arcade.color.GOLD)
        self._draw_stat("Уничтожено врагов:", str(self.kills), stats_y - 40)
        acc = (
            f"{self.correct_answers}/{self.total_answers} "
            f"({self.correct_answers / max(1, self.total_answers) * 100:.0f}%)"
        )
        self._draw_stat("Правильных ответов:", acc, stats_y - 80)
        self._draw_stat("Осталось жизней:", str(self.lives), stats_y - 120)

        pct = self.correct_answers / max(1, self.total_answers) * 100
        grade = "Отлично!" if pct >= 80 else "Хорошо!" if pct >= 60 else "Можно лучше"
        arcade.draw_text(
            f"Точность ответов: {grade}",
            SCREEN_WIDTH / 2, stats_y - 165,
            (150, 200, 255), font_size=16, anchor_x="center",
        )

        if not self.name_saved:
            arcade.draw_lrbt_rectangle_filled(
                0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 180)
            )
            pw, ph = 460, 340
            px = int(SCREEN_WIDTH / 2 - pw / 2)
            py = int(SCREEN_HEIGHT / 2 - ph / 2)
            arcade.draw_lrbt_rectangle_filled(px, px + pw, py, py + ph, (20, 20, 55, 255))
            arcade.draw_lrbt_rectangle_outline(px, px + pw, py, py + ph, (100, 100, 210), 2)
            arcade.draw_text(
                "Сохранение результата",
                SCREEN_WIDTH / 2, py + ph - 22,
                arcade.color.GOLD, font_size=17,
                anchor_x="center", anchor_y="center", bold=True,
            )

        self.ui_manager.draw()

    def _draw_stat(
        self,
        label: str,
        value: str,
        y: float,
        value_color: tuple = (255, 255, 255),
    ) -> None:
        cx = SCREEN_WIDTH / 2
        arcade.draw_text(label, cx - 20, y, (180, 180, 200), font_size=18, anchor_x="right")
        arcade.draw_text(value, cx + 20, y, value_color, font_size=18, bold=True)
