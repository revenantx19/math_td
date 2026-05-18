"""views/menu_view.py — Главное меню игры."""

import math
import arcade
import arcade.gui
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE,
    COLOR_DARK_BG, COLOR_WHITE,
)
from systems.score_manager import ScoreManager


class MenuView(arcade.View):
    """Главное меню с кнопками и анимированным заголовком."""

    def __init__(self) -> None:
        """Инициализирует меню."""
        super().__init__()
        self.score_manager = ScoreManager()
        self.ui_manager = arcade.gui.UIManager()

        self.title_scale: float = 1.0
        self.title_scale_dir: float = 1.0
        self.title_timer: float = 0.0

        self.current_screen: str = "main"  # main / records / help
        self.records: list[dict] = []
        self._build_main_menu()

    def _build_main_menu(self) -> None:
        """Строит кнопки главного меню."""
        self.ui_manager.clear()
        self.current_screen = "main"

        layout = arcade.gui.UIBoxLayout(space_between=16)

        btn_new = arcade.gui.UIFlatButton(text="Новая игра", width=260, height=52)
        btn_records = arcade.gui.UIFlatButton(text="Рекорды", width=260, height=52)
        btn_help = arcade.gui.UIFlatButton(text="Как играть", width=260, height=52)
        btn_exit = arcade.gui.UIFlatButton(text="Выход", width=260, height=52)

        btn_new.on_click = self._on_new_game
        btn_records.on_click = self._on_records
        btn_help.on_click = self._on_help
        btn_exit.on_click = self._on_exit

        layout.add(btn_new)
        layout.add(btn_records)
        layout.add(btn_help)
        layout.add(btn_exit)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="center", align_y=-60)
        self.ui_manager.add(anchor)
        self.ui_manager.enable()

    def _build_level_select(self) -> None:
        """Строит экран выбора уровня."""
        self.ui_manager.clear()
        self.current_screen = "level_select"

        layout = arcade.gui.UIBoxLayout(space_between=16)

        stats = self.score_manager.get_stats()
        best = stats.get("best_score", 0)

        title_label = arcade.gui.UILabel(
            text="Выберите уровень",
            font_size=22,
            text_color=arcade.color.WHITE,
        )
        layout.add(title_label)

        for lvl in range(1, 4):
            level_names = {1: "Лесная поляна", 2: "Пустыня", 3: "Вулкан"}
            difficulty = {1: "★☆☆", 2: "★★☆", 3: "★★★"}
            label = f"Уровень {lvl}: {level_names[lvl]}  {difficulty[lvl]}"
            btn = arcade.gui.UIFlatButton(text=label, width=360, height=52)
            btn.on_click = self._make_level_handler(lvl)
            layout.add(btn)

        btn_back = arcade.gui.UIFlatButton(text="← Назад", width=200, height=44)
        btn_back.on_click = lambda _: self._build_main_menu()
        layout.add(btn_back)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="center")
        self.ui_manager.add(anchor)

    def _make_level_handler(self, level: int):
        """Создаёт обработчик нажатия кнопки уровня."""
        def handler(event):
            self._start_level(level)
        return handler

    def _start_level(self, level: int) -> None:
        """Запускает игровой экран для выбранного уровня."""
        from views.game_view import GameView
        self.ui_manager.disable()
        game_view = GameView(level=level)
        self.window.show_view(game_view)

    def _on_new_game(self, event) -> None:
        """Открывает выбор уровня."""
        self._build_level_select()

    def _on_records(self, event) -> None:
        """Переходит к экрану рекордов."""
        self.ui_manager.clear()
        self.current_screen = "records"
        self.records = self.score_manager.get_top_scores(10)

        layout = arcade.gui.UIBoxLayout(space_between=10)
        btn_back = arcade.gui.UIFlatButton(text="← Назад", width=200, height=44)
        btn_back.on_click = lambda _: self._build_main_menu()
        layout.add(btn_back)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="bottom", align_y=60)
        self.ui_manager.add(anchor)

    def _on_help(self, event) -> None:
        """Переходит к экрану помощи."""
        self.ui_manager.clear()
        self.current_screen = "help"

        layout = arcade.gui.UIBoxLayout(space_between=12)
        btn_back = arcade.gui.UIFlatButton(text="← Назад", width=200, height=44)
        btn_back.on_click = lambda _: self._build_main_menu()
        layout.add(btn_back)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="center", anchor_y="bottom", align_y=60)
        self.ui_manager.add(anchor)

    def _on_exit(self, event) -> None:
        """Закрывает окно игры."""
        arcade.exit()

    def on_show_view(self) -> None:
        """Активирует UI при показе меню."""
        self.ui_manager.enable()
        arcade.set_background_color(COLOR_DARK_BG)

    def on_hide_view(self) -> None:
        """Деактивирует UI при скрытии меню."""
        self.ui_manager.disable()

    def on_update(self, delta_time: float) -> None:
        """Анимирует пульсацию заголовка."""
        self.title_timer += delta_time
        self.title_scale = 1.0 + 0.06 * math.sin(self.title_timer * 2.0)

    def on_draw(self) -> None:
        """Рисует меню."""
        self.clear()

        # Фон: градиент через прямоугольники
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (15, 15, 35)
        )
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, SCREEN_HEIGHT // 2, SCREEN_HEIGHT, (20, 20, 55)
        )

        # Декоративные звёзды
        import random
        rng = random.Random(42)
        for _ in range(60):
            sx = rng.randint(0, SCREEN_WIDTH)
            sy = rng.randint(SCREEN_HEIGHT // 2, SCREEN_HEIGHT)
            sr = rng.uniform(1, 3)
            sa = rng.randint(100, 255)
            arcade.draw_circle_filled(sx, sy, sr, (255, 255, 255, sa))

        # Заголовок с пульсацией
        title_y = SCREEN_HEIGHT - 130
        arcade.draw_text(
            SCREEN_TITLE,
            SCREEN_WIDTH / 2,
            title_y,
            arcade.color.GOLD,
            font_size=int(42 * self.title_scale),
            anchor_x="center",
            anchor_y="center",
            bold=True,
        )
        arcade.draw_text(
            "Обучающая игра-стратегия",
            SCREEN_WIDTH / 2,
            title_y - 54,
            (180, 180, 200),
            font_size=16,
            anchor_x="center",
        )

        if self.current_screen == "records":
            self._draw_records()
        elif self.current_screen == "help":
            self._draw_help()

        self.ui_manager.draw()

    def _draw_records(self) -> None:
        """Рисует таблицу рекордов."""
        y = SCREEN_HEIGHT - 180
        arcade.draw_text(
            "Таблица рекордов",
            SCREEN_WIDTH / 2, y,
            arcade.color.GOLD, font_size=26,
            anchor_x="center", bold=True,
        )
        y -= 40

        if not self.records:
            arcade.draw_text(
                "Рекордов пока нет. Сыграйте первую партию!",
                SCREEN_WIDTH / 2, y,
                arcade.color.WHITE, font_size=18,
                anchor_x="center",
            )
            return

        headers = ["#", "Ур.", "Очки", "Точность", "Дата"]
        col_x = [200, 340, 460, 620, 820]
        for i, h in enumerate(headers):
            arcade.draw_text(
                h, col_x[i], y,
                arcade.color.YELLOW, font_size=15, bold=True,
            )
        y -= 30

        for rank, rec in enumerate(self.records, start=1):
            color = arcade.color.WHITE if rank % 2 == 0 else (210, 210, 230)
            acc = (
                f"{rec['correct_answers']}/{rec['total_answers']}"
                if rec["total_answers"] > 0 else "—"
            )
            row = [str(rank), str(rec["level"]), str(rec["score"]), acc, rec["date"]]
            for i, val in enumerate(row):
                arcade.draw_text(val, col_x[i], y, color, font_size=14)
            y -= 26

    def _draw_help(self) -> None:
        """Рисует инструкцию по игре."""
        y = SCREEN_HEIGHT - 180
        arcade.draw_text(
            "Как играть",
            SCREEN_WIDTH / 2, y,
            arcade.color.GOLD, font_size=26,
            anchor_x="center", bold=True,
        )
        y -= 44

        lines = [
            "Враги-«Баги» движутся по дорожке к Ядру Знаний.",
            "Нажмите на слот (серый круг), чтобы выбрать и поставить башню.",
            "Для установки башни ответьте на математический вопрос.",
            "Правильный ответ — башня появляется и автоматически стреляет!",
            "Неправильный ответ — башня не устанавливается (деньги теряются).",
            "Враг добрался до ядра — теряете жизнь (начинаете с 20).",
            "Уничтожайте врагов → получайте монеты → стройте больше башен.",
            "",
            "Управление:",
            "   ЛКМ по слоту — выбор башни / постройка",
            "   ЛКМ по башне — улучшить (Ур.1→2→3) или продать (50% возврат)",
            "   WASD / ПКМ + перетаскивание — прокрутка карты",
            "   Пробел — запуск следующей волны",
            "   ESC — пауза / выход в меню",
            "",
            "Башни:  Калькулятор (25 монет) | Транспортир-замедление (35)",
            "        Циркуль-взрыв (50) | Логарифм-снайпер (70)",
        ]

        for line in lines:
            arcade.draw_text(
                line,
                SCREEN_WIDTH / 2, y,
                arcade.color.WHITE, font_size=14,
                anchor_x="center",
            )
            y -= 26
