"""views/game_view.py — Основной игровой экран."""

import math
import arcade
import arcade.gui
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    STARTING_LIVES, STARTING_MONEY,
    TOWER_STATS, TILE_SIZE,
    TOWER_SLOT_RADIUS,
    COLOR_SLOT, COLOR_SLOT_HOVER, COLOR_WHITE,
    SCORE_PER_KILL, SCORE_PER_CORRECT,
    WAVE_PAUSE_DURATION,
)
from entities.tower import create_tower, Tower
from entities.particles import create_explosion, TOWER_PLACE_COLORS, EXPLOSION_COLORS
from systems.path_manager import PathManager
from systems.wave_manager import WaveManager
from systems.quiz_manager import QuizManager
from systems.score_manager import ScoreManager
from views.quiz_overlay import QuizOverlay


HUD_HEIGHT = 70  # Высота верхней панели HUD


class TowerSlot:
    """Слот для размещения башни на карте."""

    def __init__(self, x: float, y: float) -> None:
        """Инициализирует слот на заданных координатах."""
        self.x = x
        self.y = y
        self.tower: Tower | None = None
        self.hovered: bool = False

    @property
    def occupied(self) -> bool:
        """Возвращает True, если слот занят башней."""
        return self.tower is not None

    def contains_point(self, px: float, py: float) -> bool:
        """Проверяет, попадает ли точка в зону слота."""
        return math.hypot(px - self.x, py - self.y) <= TOWER_SLOT_RADIUS


class GameView(arcade.View):
    """Основной игровой экран: карта, башни, враги, HUD."""

    def __init__(self, level: int = 1) -> None:
        """Инициализирует игровой экран для заданного уровня.

        Args:
            level: Номер уровня (1–3).
        """
        super().__init__()
        self.level = level

        # Состояние игры
        self.lives: int = STARTING_LIVES
        self.money: int = STARTING_MONEY
        self.score: int = 0
        self.game_over: bool = False
        self.victory: bool = False
        self.paused: bool = False

        # Спрайт-листы
        self.tower_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.projectile_list = arcade.SpriteList()
        self.particle_list = arcade.SpriteList()

        # Системы
        self.path_manager = PathManager()
        self.quiz_manager = QuizManager()
        self.score_manager = ScoreManager()
        self.score_manager.lives_remaining = STARTING_LIVES

        self.path_points = self.path_manager.get_path(level)
        self.slots: list[TowerSlot] = [
            TowerSlot(x, y)
            for x, y in self.path_manager.get_slots(level)
        ]

        self.wave_manager = WaveManager(level, self.path_points)
        self.wave_manager.enemy_list = self.enemy_list
        self.wave_manager.game_view = self

        # Камера
        map_w, map_h = self.path_manager.get_map_size_px(level)
        self.map_width = map_w
        self.map_height = map_h
        self.camera = arcade.camera.Camera2D()
        self.gui_camera = arcade.camera.Camera2D()
        self.cam_x: float = 0.0
        self.cam_y: float = 0.0
        self.rmb_held: bool = False
        self.rmb_start: tuple[float, float] = (0.0, 0.0)
        self.cam_start: tuple[float, float] = (0.0, 0.0)
        self.keys_held: set[int] = set()

        # UI
        self.quiz_overlay = QuizOverlay(self)
        self.selected_slot: TowerSlot | None = None
        self.selected_tower: Tower | None = None
        self.pending_tower_type: str | None = None
        self.tower_menu_open: bool = False

        self.ui_manager = arcade.gui.UIManager()
        self._build_hud_buttons()

        # Карта уровня (сгенерированная)
        self.level_colors = self.path_manager.get_level_colors(level)
        self.path_tiles = self.path_manager.get_path_tiles(level)

        # Сообщения
        self.message: str = ""
        self.message_timer: float = 0.0

        # Начальная волна
        self.wave_manager.between_waves = False  # Позволяем нажать «Старт»

    def _build_hud_buttons(self) -> None:
        """Создаёт кнопки HUD: выбор башен и кнопку «Старт волны»."""
        self.ui_manager.clear()
        layout = arcade.gui.UIBoxLayout(vertical=False, space_between=10)

        self.btn_start_wave = arcade.gui.UIFlatButton(
            text="▶ Старт волны", width=170, height=40
        )
        self.btn_start_wave.on_click = self._on_start_wave

        layout.add(self.btn_start_wave)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(layout, anchor_x="right", anchor_y="top", align_x=-10, align_y=-15)
        self.ui_manager.add(anchor)
        self.ui_manager.enable()

    # ─── Callbacks от врагов ──────────────────────────────────────────────────

    def on_enemy_killed(self, enemy) -> None:
        """Начисляет награду и обновляет статистику."""
        self.money += enemy.reward
        self.score += SCORE_PER_KILL
        self.score_manager.kills += 1

    def on_enemy_reached_core(self, enemy) -> None:
        """Отнимает жизнь при достижении врагом ядра."""
        self.lives -= 1
        self.score_manager.lives_remaining = self.lives
        self._show_message(f"Ядро атаковано! Жизни: {self.lives}")
        if self.lives <= 0:
            self.game_over = True

    # ─── Обработчики UI ───────────────────────────────────────────────────────

    def _on_start_wave(self, event) -> None:
        """Запускает следующую волну."""
        if self.wave_manager.can_start_wave():
            self.wave_manager.start_wave()

    def _open_tower_select(self, slot: TowerSlot) -> None:
        """Открывает меню выбора башни для пустого слота."""
        self.selected_slot = slot
        self.tower_menu_open = True
        self.selected_tower = None

    def _open_tower_menu(self, slot: TowerSlot) -> None:
        """Открывает меню действий с существующей башней."""
        self.selected_tower = slot.tower
        self.selected_slot = slot
        self.tower_menu_open = True

    def _try_place_tower(self, tower_type: str) -> None:
        """Запускает квиз для установки башни.

        Args:
            tower_type: Тип выбранной башни.
        """
        cost = TOWER_STATS[tower_type]["cost"]
        if self.money < cost:
            self._show_message(f"Недостаточно монет! Нужно: {cost}")
            self.tower_menu_open = False
            self.selected_slot = None
            return

        self.pending_tower_type = tower_type
        self.tower_menu_open = False
        q = self.quiz_manager.get_question_for_level(self.level, upgrade=False)
        if q is None:
            self._place_tower_confirmed(tower_type)
            return

        def on_answer(correct: bool):
            self.quiz_manager.check_answer(q, q.correct if correct else -1)
            self.score_manager.total_answers += 1
            if correct:
                self.quiz_manager.correct_answers += 1
                self.score_manager.correct_answers += 1
                self.score += SCORE_PER_CORRECT
                self._place_tower_confirmed(tower_type)
            else:
                self.money -= cost  # штраф за неверный ответ
                self.money = max(0, self.money)
                self._show_message("Неверный ответ! Монеты потрачены.")
            self.selected_slot = None
            self.pending_tower_type = None

        self.quiz_overlay.show(q, on_answer)
        self.paused = True

    def _place_tower_confirmed(self, tower_type: str) -> None:
        """Устанавливает башню после верного ответа."""
        if self.selected_slot is None:
            return
        cost = TOWER_STATS[tower_type]["cost"]
        self.money -= cost
        tower = create_tower(tower_type, self.selected_slot.x, self.selected_slot.y)
        tower.projectile_list = self.projectile_list
        tower.particle_list = self.particle_list
        tower.set_enemy_list(self.enemy_list)
        self.selected_slot.tower = tower
        self.tower_list.append(tower)
        create_explosion(
            self.selected_slot.x, self.selected_slot.y,
            TOWER_PLACE_COLORS, self.particle_list,
        )
        self._show_message(f"Башня «{tower.tower_name}» установлена!")

    def _try_upgrade_tower(self) -> None:
        """Запускает квиз для улучшения выбранной башни."""
        tower = self.selected_tower
        if tower is None or tower.level >= 3:
            return
        cost = tower.upgrade_cost
        if self.money < cost:
            self._show_message(f"Недостаточно монет! Нужно: {cost}")
            self.tower_menu_open = False
            return

        self.tower_menu_open = False
        q = self.quiz_manager.get_question_for_level(self.level, upgrade=True)
        if q is None:
            self._upgrade_confirmed(tower, cost)
            return

        def on_answer(correct: bool):
            self.quiz_manager.check_answer(q, q.correct if correct else -1)
            self.score_manager.total_answers += 1
            if correct:
                self.quiz_manager.correct_answers += 1
                self.score_manager.correct_answers += 1
                self.score += SCORE_PER_CORRECT
                self._upgrade_confirmed(tower, cost)
            else:
                self.money -= cost
                self.money = max(0, self.money)
                self._show_message("Неверный ответ! Улучшение провалилось.")
            self.selected_tower = None
            self.selected_slot = None

        self.quiz_overlay.show(q, on_answer)
        self.paused = True

    def _upgrade_confirmed(self, tower: Tower, cost: int) -> None:
        """Применяет улучшение башни."""
        self.money -= cost
        tower.upgrade()
        create_explosion(tower.center_x, tower.center_y, TOWER_PLACE_COLORS, self.particle_list)
        self._show_message(f"Башня «{tower.tower_name}» улучшена до уровня {tower.level}!")

    def _sell_tower(self) -> None:
        """Продаёт выбранную башню."""
        tower = self.selected_tower
        slot = self.selected_slot
        if tower is None or slot is None:
            return
        refund = tower.sell_price
        self.money += refund
        tower.remove_from_sprite_lists()
        slot.tower = None
        self._show_message(f"Башня продана. Возврат: {refund} монет.")
        self.tower_menu_open = False
        self.selected_tower = None
        self.selected_slot = None

    # ─── Ввод мыши ────────────────────────────────────────────────────────────

    def on_mouse_release(self, x: float, y: float, button: int, modifiers: int) -> None:
        """Обрабатывает отпускание кнопки мыши."""
        if button == arcade.MOUSE_BUTTON_RIGHT:
            self.rmb_held = False

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float) -> None:
        """Обрабатывает движение мыши."""
        # Скроллинг при зажатой ПКМ
        if self.rmb_held:
            ddx = self.rmb_start[0] - x
            ddy = self.rmb_start[1] - y
            self.cam_x = self.cam_start[0] + ddx
            self.cam_y = self.cam_start[1] + ddy
            self._clamp_camera()

        # Подсветка слотов при наведении
        world_x = x + self.cam_x
        world_y = y + self.cam_y
        for slot in self.slots:
            slot.hovered = slot.contains_point(world_x, world_y)

    def on_key_press(self, key: int, modifiers: int) -> None:
        """Обрабатывает нажатие клавиши."""
        self.keys_held.add(key)
        if key == arcade.key.ESCAPE:
            self._go_to_menu()
        if key == arcade.key.SPACE and self.wave_manager.can_start_wave():
            self.wave_manager.start_wave()

    def on_key_release(self, key: int, modifiers: int) -> None:
        """Обрабатывает отпускание клавиши."""
        self.keys_held.discard(key)

    def _go_to_menu(self) -> None:
        """Возвращается в главное меню."""
        from views.menu_view import MenuView
        self.ui_manager.disable()
        self.window.show_view(MenuView())

    # ─── Камера ───────────────────────────────────────────────────────────────

    def _clamp_camera(self) -> None:
        """Ограничивает камеру в пределах карты."""
        max_x = max(0.0, self.map_width - SCREEN_WIDTH)
        max_y = max(0.0, self.map_height - SCREEN_HEIGHT + HUD_HEIGHT)
        self.cam_x = max(0.0, min(self.cam_x, max_x))
        self.cam_y = max(0.0, min(self.cam_y, max_y))

    def _update_camera_keys(self, delta_time: float) -> None:
        """Обновляет позицию камеры при зажатых WASD."""
        from constants import CAMERA_SCROLL_SPEED
        speed = CAMERA_SCROLL_SPEED * TILE_SIZE * delta_time
        if arcade.key.A in self.keys_held or arcade.key.LEFT in self.keys_held:
            self.cam_x -= speed
        if arcade.key.D in self.keys_held or arcade.key.RIGHT in self.keys_held:
            self.cam_x += speed
        if arcade.key.S in self.keys_held or arcade.key.DOWN in self.keys_held:
            self.cam_y -= speed
        if arcade.key.W in self.keys_held or arcade.key.UP in self.keys_held:
            self.cam_y += speed
        self._clamp_camera()

    # ─── Игровой цикл ─────────────────────────────────────────────────────────

    def on_update(self, delta_time: float) -> None:
        """Главный игровой тик."""
        if self.game_over or self.victory:
            return

        self._update_camera_keys(delta_time)

        if self.quiz_overlay.active:
            self.quiz_overlay.update(delta_time)
            if not self.quiz_overlay.active:
                self.paused = False
            return

        self.paused = False

        # Обновляем менеджер волн
        self.wave_manager.update(delta_time)

        # Обновляем башни
        for tower in self.tower_list:
            tower.update(delta_time)

        # Обновляем врагов
        self.enemy_list.update(delta_time)

        # Обновляем снаряды
        self.projectile_list.update(delta_time)

        # Обновляем частицы
        self.particle_list.update(delta_time)
        dead_particles = [p for p in self.particle_list if p.is_dead()]
        for p in dead_particles:
            p.remove_from_sprite_lists()

        # Сообщение
        if self.message_timer > 0:
            self.message_timer -= delta_time

        # Проверяем завершение волны
        if (
            self.wave_manager.wave_active
            and self.wave_manager.is_wave_spawning_done()
            and len(self.enemy_list) == 0
        ):
            self.wave_manager.notify_wave_complete()

        # Автозапуск паузы между волнами
        if self.wave_manager.between_waves and self.wave_manager.pause_timer <= 0:
            self.wave_manager.between_waves = False

        # Проверяем победу
        if self.wave_manager.is_level_complete() and len(self.enemy_list) == 0:
            self.victory = True
            self._end_game(victory=True)

        # Проверяем поражение
        if self.game_over:
            self._end_game(victory=False)

    def _end_game(self, victory: bool) -> None:
        """Завершает игру и показывает экран результата."""
        self.score_manager.lives_remaining = self.lives
        final_score = self.score_manager.save_score(self.level)

        from views.result_view import ResultView
        self.ui_manager.disable()
        result = ResultView(
            victory=victory,
            level=self.level,
            score=final_score,
            kills=self.score_manager.kills,
            correct_answers=self.score_manager.correct_answers,
            total_answers=self.score_manager.total_answers,
            lives=self.lives,
        )
        self.window.show_view(result)

    # ─── Отрисовка ────────────────────────────────────────────────────────────

    def on_draw(self) -> None:
        """Рисует весь игровой экран."""
        self.clear()

        # Применяем игровую камеру
        self.camera.position = (
            self.cam_x + SCREEN_WIDTH / 2,
            self.cam_y + SCREEN_HEIGHT / 2,
        )
        with self.camera.activate():
            self._draw_map()
            self._draw_slots()
            self.enemy_list.draw()
            for enemy in self.enemy_list:
                enemy.draw_health_bar()
            self.projectile_list.draw()
            for tower in self.tower_list:
                tower.draw()
            self.particle_list.draw()

            # Радиус выделенной башни
            if self.selected_tower:
                self.selected_tower.draw_range()

        # HUD на GUI-камере (не скроллится)
        with self.gui_camera.activate():
            self._draw_hud()
            self._draw_tower_menu()
            self.quiz_overlay.draw()
            self.ui_manager.draw()

    def _draw_map(self) -> None:
        """Рисует карту уровня (фон, путь, декор)."""
        cols, rows = self.path_manager.get_map_size_px(self.level)
        cols = cols // TILE_SIZE
        rows = rows // TILE_SIZE
        gc = self.level_colors["ground"]
        pc = self.level_colors["path"]
        dc = self.level_colors["decor"]

        # Фон
        arcade.draw_lrbt_rectangle_filled(
            0, cols * TILE_SIZE, 0, rows * TILE_SIZE, gc
        )

        # Путь
        for col, row in self.path_tiles:
            arcade.draw_lrbt_rectangle_filled(
                col * TILE_SIZE, (col + 1) * TILE_SIZE,
                row * TILE_SIZE, (row + 1) * TILE_SIZE,
                pc,
            )

        # Линия пути для наглядности
        if len(self.path_points) > 1:
            arcade.draw_line_strip(self.path_points, (50, 50, 50, 80), 3)

        # Точка спавна
        sx, sy = self.path_points[0]
        arcade.draw_circle_filled(sx, sy, 20, (50, 200, 50))
        arcade.draw_text("СТАРТ", sx, sy + 24, arcade.color.WHITE, 10, anchor_x="center")

        # Ядро знаний
        ex, ey = self.path_points[-1]
        arcade.draw_circle_filled(ex, ey, 24, (50, 100, 220))
        arcade.draw_circle_outline(ex, ey, 24, arcade.color.GOLD, 3)
        arcade.draw_text("ЯДРО", ex, ey + 28, arcade.color.WHITE, 10, anchor_x="center")

        # Декоративные деревья/камни (детерминированные)
        import random
        rng = random.Random(self.level * 7 + 13)
        for _ in range(20):
            tx = rng.randint(0, cols - 1) * TILE_SIZE + TILE_SIZE // 2
            ty = rng.randint(0, rows - 1) * TILE_SIZE + TILE_SIZE // 2
            if (tx // TILE_SIZE, ty // TILE_SIZE) not in self.path_tiles:
                arcade.draw_circle_filled(tx, ty, 16, dc)

    def _draw_slots(self) -> None:
        """Рисует слоты для башен."""
        for slot in self.slots:
            if slot.occupied:
                continue
            color = COLOR_SLOT_HOVER if slot.hovered else COLOR_SLOT
            arcade.draw_circle_filled(slot.x, slot.y, TOWER_SLOT_RADIUS, color)
            arcade.draw_circle_outline(slot.x, slot.y, TOWER_SLOT_RADIUS, (200, 200, 255), 2)
            arcade.draw_text("+", slot.x, slot.y, arcade.color.WHITE, 18,
                             anchor_x="center", anchor_y="center", bold=True)

    def _draw_hud(self) -> None:
        """Рисует верхнюю панель HUD."""
        # Фоновая полоса
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, SCREEN_HEIGHT - HUD_HEIGHT, SCREEN_HEIGHT,
            (20, 20, 45, 220),
        )
        arcade.draw_line(
            0, SCREEN_HEIGHT - HUD_HEIGHT,
            SCREEN_WIDTH, SCREEN_HEIGHT - HUD_HEIGHT,
            (80, 80, 120), 2,
        )

        y = SCREEN_HEIGHT - HUD_HEIGHT / 2

        # Жизни
        arcade.draw_text(
            f"❤  {self.lives}",
            20, y, (220, 50, 50), font_size=20, anchor_y="center", bold=True,
        )

        # Деньги
        arcade.draw_text(
            f"💰 {self.money}",
            160, y, (255, 215, 0), font_size=20, anchor_y="center", bold=True,
        )

        # Волна
        wave_text = self.wave_manager.get_wave_display()
        arcade.draw_text(
            wave_text,
            SCREEN_WIDTH / 2, y,
            arcade.color.WHITE, font_size=18,
            anchor_x="center", anchor_y="center",
        )

        # Пауза между волнами
        if self.wave_manager.between_waves:
            countdown = self.wave_manager.get_pause_countdown()
            arcade.draw_text(
                f"Следующая волна через {countdown}...",
                SCREEN_WIDTH / 2, SCREEN_HEIGHT - HUD_HEIGHT - 30,
                (255, 220, 50), font_size=16, anchor_x="center",
            )

        # Очки
        arcade.draw_text(
            f"Очки: {self.score}",
            SCREEN_WIDTH - 230, y,
            arcade.color.CYAN, font_size=16, anchor_y="center",
        )

        # Сообщение
        if self.message_timer > 0 and self.message:
            alpha = min(255, int(self.message_timer * 255))
            arcade.draw_text(
                self.message,
                SCREEN_WIDTH / 2, SCREEN_HEIGHT - HUD_HEIGHT - 55,
                (255, 255, 255, alpha), font_size=15,
                anchor_x="center",
            )

        # Кнопки башен внизу экрана
        self._draw_tower_buttons()

    def _draw_tower_buttons(self) -> None:
        """Рисует кнопки выбора типа башни в нижней панели."""
        panel_h = 70
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, 0, panel_h, (20, 20, 45, 200)
        )
        arcade.draw_line(0, panel_h, SCREEN_WIDTH, panel_h, (80, 80, 120), 2)

        tower_types = list(TOWER_STATS.items())
        btn_w = 220
        total = len(tower_types) * btn_w + (len(tower_types) - 1) * 10
        start_x = (SCREEN_WIDTH - total) / 2

        for i, (t_type, t_stats) in enumerate(tower_types):
            bx = start_x + i * (btn_w + 10)
            by = 8
            can_afford = self.money >= t_stats["cost"]
            bg = (40, 40, 80) if can_afford else (60, 30, 30)
            arcade.draw_lrbt_rectangle_filled(bx, bx + btn_w, by, by + 54, bg)
            arcade.draw_lrbt_rectangle_outline(bx, bx + btn_w, by, by + 54, t_stats["color"], 2)

            arcade.draw_text(
                f"{t_stats['symbol']} {t_stats['name']}",
                bx + btn_w / 2, by + 36,
                t_stats["color"] if can_afford else (120, 120, 120),
                font_size=13, anchor_x="center", bold=True,
            )
            arcade.draw_text(
                f"{t_stats['cost']} монет | Урон:{t_stats['damage']} R:{t_stats['range']}",
                bx + btn_w / 2, by + 16,
                arcade.color.LIGHT_GRAY if can_afford else (80, 80, 80),
                font_size=10, anchor_x="center",
            )

    def _draw_tower_menu(self) -> None:
        """Рисует контекстное меню башни (улучшить/продать)."""
        if not self.tower_menu_open:
            return

        if self.selected_tower is not None:
            # Меню существующей башни
            tower = self.selected_tower
            slot = self.selected_slot
            # Конвертируем мировые координаты в экранные
            sx = slot.x - self.cam_x
            sy = slot.y - self.cam_y

            menu_w, menu_h = 240, 140
            mx = sx - menu_w / 2
            my = sy + 40

            arcade.draw_lrbt_rectangle_filled(mx, mx + menu_w, my, my + menu_h, (25, 25, 55, 230))
            arcade.draw_lrbt_rectangle_outline(mx, mx + menu_w, my, my + menu_h, (100, 100, 200), 2)

            arcade.draw_text(
                f"{tower.tower_name}  Ур.{tower.level}",
                mx + menu_w / 2, my + menu_h - 18,
                arcade.color.GOLD, font_size=14, anchor_x="center", bold=True,
            )

            if tower.level < 3:
                cost = tower.upgrade_cost
                can = self.money >= cost
                btn_color = (40, 180, 40) if can else (80, 80, 80)
                arcade.draw_lrbt_rectangle_filled(mx + 10, mx + menu_w - 10, my + 70, my + 110, btn_color)
                arcade.draw_text(
                    f"Улучшить ({cost} монет)",
                    mx + menu_w / 2, my + 90,
                    arcade.color.WHITE, font_size=13, anchor_x="center",
                )

            refund = tower.sell_price
            arcade.draw_lrbt_rectangle_filled(mx + 10, mx + menu_w - 10, my + 20, my + 60, (160, 40, 40))
            arcade.draw_text(
                f"Продать (+{refund} монет)",
                mx + menu_w / 2, my + 40,
                arcade.color.WHITE, font_size=13, anchor_x="center",
            )

        elif self.selected_slot is not None:
            # Меню выбора типа башни для пустого слота
            slot = self.selected_slot
            sx = slot.x - self.cam_x
            sy = slot.y - self.cam_y

            menu_w = 260
            row_h = 54
            tower_types = list(TOWER_STATS.items())
            menu_h = len(tower_types) * row_h + 30

            mx = sx - menu_w / 2
            my = sy + 40

            # Ограничиваем в пределах экрана
            mx = max(10, min(mx, SCREEN_WIDTH - menu_w - 10))
            my = min(my, SCREEN_HEIGHT - menu_h - HUD_HEIGHT - 10)

            arcade.draw_lrbt_rectangle_filled(mx, mx + menu_w, my, my + menu_h, (25, 25, 55, 230))
            arcade.draw_lrbt_rectangle_outline(mx, mx + menu_w, my, my + menu_h, (100, 100, 200), 2)
            arcade.draw_text(
                "Выберите башню:", mx + menu_w / 2, my + menu_h - 16,
                arcade.color.WHITE, 13, anchor_x="center",
            )

            for i, (t_type, t_stats) in enumerate(tower_types):
                by = my + (len(tower_types) - 1 - i) * row_h + 10
                can = self.money >= t_stats["cost"]
                bg = (35, 35, 75) if can else (50, 30, 30)
                arcade.draw_lrbt_rectangle_filled(mx + 8, mx + menu_w - 8, by, by + row_h - 4, bg)
                arcade.draw_lrbt_rectangle_outline(
                    mx + 8, mx + menu_w - 8, by, by + row_h - 4, t_stats["color"], 1
                )
                arcade.draw_text(
                    f"{t_stats['symbol']} {t_stats['name']} — {t_stats['cost']} монет",
                    mx + menu_w / 2, by + row_h / 2,
                    t_stats["color"] if can else (100, 100, 100),
                    font_size=13, anchor_x="center", anchor_y="center",
                )

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int) -> None:
        """Обрабатывает клик мыши (переопределение с учётом меню башни)."""
        if self.quiz_overlay.active:
            return

        if button == arcade.MOUSE_BUTTON_RIGHT:
            self.rmb_held = True
            self.rmb_start = (x, y)
            self.cam_start = (self.cam_x, self.cam_y)
            return

        if button == arcade.MOUSE_BUTTON_LEFT:
            # Проверяем нажатие кнопок башен внизу
            panel_h = 70
            if y < panel_h:
                self._handle_tower_button_click(x)
                return

            # Проверяем меню башни
            if self.tower_menu_open and self.selected_tower is not None:
                slot = self.selected_slot
                sx = slot.x - self.cam_x
                sy = slot.y - self.cam_y
                menu_w, menu_h = 240, 140
                mx = sx - menu_w / 2
                my = sy + 40
                # Улучшить
                if self.selected_tower.level < 3:
                    if mx + 10 <= x <= mx + menu_w - 10 and my + 70 <= y <= my + 110:
                        self._try_upgrade_tower()
                        return
                # Продать
                if mx + 10 <= x <= mx + menu_w - 10 and my + 20 <= y <= my + 60:
                    self._sell_tower()
                    return
                self.tower_menu_open = False
                self.selected_tower = None
                self.selected_slot = None
                return

            if self.tower_menu_open and self.selected_slot is not None:
                slot = self.selected_slot
                sx = slot.x - self.cam_x
                sy = slot.y - self.cam_y
                menu_w = 260
                tower_types = list(TOWER_STATS.items())
                row_h = 54
                menu_h = len(tower_types) * row_h + 30
                mx = sx - menu_w / 2
                my = sy + 40
                mx = max(10, min(mx, SCREEN_WIDTH - menu_w - 10))
                my = min(my, SCREEN_HEIGHT - menu_h - HUD_HEIGHT - 10)

                for i, (t_type, _) in enumerate(tower_types):
                    by = my + (len(tower_types) - 1 - i) * row_h + 10
                    if mx + 8 <= x <= mx + menu_w - 8 and by <= y <= by + row_h - 4:
                        self._try_place_tower(t_type)
                        return
                self.tower_menu_open = False
                self.selected_slot = None
                return

            # Клик не попал в меню — закрываем
            if self.tower_menu_open:
                self.tower_menu_open = False
                self.selected_slot = None
                self.selected_tower = None
                return

            # Клики по миру
            world_x = x + self.cam_x
            world_y = y + self.cam_y
            for slot in self.slots:
                if slot.contains_point(world_x, world_y):
                    if slot.occupied:
                        self._open_tower_menu(slot)
                    else:
                        self._open_tower_select(slot)
                    return

    def _handle_tower_button_click(self, x: float) -> None:
        """Обрабатывает нажатие кнопки выбора башни в нижней панели."""
        tower_types = list(TOWER_STATS.items())
        btn_w = 220
        total = len(tower_types) * btn_w + (len(tower_types) - 1) * 10
        start_x = (SCREEN_WIDTH - total) / 2

        for i, (t_type, _) in enumerate(tower_types):
            bx = start_x + i * (btn_w + 10)
            if bx <= x <= bx + btn_w and self.selected_slot:
                self._try_place_tower(t_type)
                return

    def _show_message(self, text: str, duration: float = 2.5) -> None:
        """Показывает временное сообщение на экране."""
        self.message = text
        self.message_timer = duration

    def on_show_view(self) -> None:
        """Активирует UI при показе экрана."""
        self.ui_manager.enable()
        arcade.set_background_color((15, 20, 35))

    def on_hide_view(self) -> None:
        """Деактивирует UI."""
        self.ui_manager.disable()
