import math
import os
import arcade
import arcade.gui
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    STARTING_LIVES, STARTING_MONEY,
    TOWER_STATS, TOWER_SPRITES, TILE_SIZE,
    SCORE_PER_KILL, SCORE_PER_CORRECT,
    HUD_TOP_HEIGHT, HUD_BOTTOM_HEIGHT,
    UPGRADE_MULTIPLIER, CORE_SPRITE,
    CORE_DISPLAY_SIZE, PANEL_ICON_SIZE, TOWER_DISPLAY_SIZE,
    MAP_TILE_SCALING,
)
from utils import calc_sprite_scale
from entities.tower import create_tower, Tower
from entities.particles import create_explosion, TOWER_PLACE_COLORS
from systems.path_manager import PathManager
from systems.wave_manager import WaveManager
from systems.quiz_manager import QuizManager
from systems.score_manager import ScoreManager
from views.quiz_overlay import QuizOverlay


class GameView(arcade.View):

    def __init__(self, level: int = 1) -> None:
        super().__init__()
        self.level = level

        self.lives: int = STARTING_LIVES
        self.money: int = STARTING_MONEY
        self.score: int = 0
        self.game_over: bool = False
        self.victory: bool = False
        self.paused: bool = False

        self.pause_menu_open: bool = False

        self.tower_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.projectile_list = arcade.SpriteList()
        self.particle_list = arcade.SpriteList()

        self.path_manager = PathManager()
        self.quiz_manager = QuizManager()
        self.score_manager = ScoreManager()
        self.score_manager.lives_remaining = STARTING_LIVES

        self.core_sprite: arcade.Sprite | None = None
        self.core_base_scale: float = 1.0

        self.tilemap_sprites: dict[str, arcade.SpriteList] = {}
        self._load_map(level)

        self._init_core_sprite()
        self._load_tower_icons()

        self.wave_manager = WaveManager(level, self.path_points)
        self.wave_manager.enemy_list = self.enemy_list
        self.wave_manager.game_view = self

        self.camera = arcade.camera.Camera2D()
        self.gui_camera = arcade.camera.Camera2D()
        self.cam_x: float = 0.0
        self.cam_y: float = 0.0
        self.rmb_held: bool = False
        self.rmb_start: tuple[float, float] = (0.0, 0.0)
        self.cam_start: tuple[float, float] = (0.0, 0.0)
        self.keys_held: set[int] = set()

        self.quiz_overlay = QuizOverlay(self)

        self.selected_tower_type: str | None = None
        self.hover_col: int = -1
        self.hover_row: int = -1

        self._preview_type: str | None = None
        self.preview_sprite: arcade.Sprite | None = None
        self.preview_sprite_list = arcade.SpriteList()

        self.tower_menu_open: bool = False
        self.menu_tower: Tower | None = None
        self.menu_col: int = -1
        self.menu_row: int = -1

        self.pending_col: int = -1
        self.pending_row: int = -1
        self.pending_type: str = ""

        self.core_pulse_timer: float = 0.0
        self.core_flash_timer: float = 0.0

        self.wave_started: bool = False

        self.ui_manager = arcade.gui.UIManager()
        self._build_hud_buttons()

        self.message: str = ""
        self.message_timer: float = 0.0

        self.wave_manager.between_waves = False

    def _load_map(self, level: int) -> None:
        tmx_path = os.path.join("assets", "maps", f"level_{level}.tmx")
        self._load_tmx(level, tmx_path)

    def _load_tmx(self, level: int, tmx_path: str) -> None:
        tile_map = arcade.load_tilemap(tmx_path, scaling=MAP_TILE_SCALING)

        for layer_name, sprite_list in tile_map.sprite_lists.items():
            for sprite in sprite_list:
                sprite.center_y += HUD_BOTTOM_HEIGHT
            self.tilemap_sprites[layer_name] = sprite_list

        self.path_points = self.path_manager.load_from_tilemap(tile_map)

        self.grid_cols = tile_map.width
        self.grid_rows = tile_map.height
        self.map_width = tile_map.width * TILE_SIZE
        self.map_height = tile_map.height * TILE_SIZE

        self.path_tiles = self._extract_path_tiles_from_tilemap(tile_map)
        self._init_grid_from_path()

    def _extract_path_tiles_from_tilemap(self, tile_map) -> set[tuple[int, int]]:
        path_set: set[tuple[int, int]] = set()
        path_sprites = tile_map.sprite_lists.get("path", arcade.SpriteList())
        for sprite in path_sprites:
            col = int(sprite.center_x // TILE_SIZE)
            row = int((sprite.center_y - HUD_BOTTOM_HEIGHT) // TILE_SIZE)
            path_set.add((col, row))
        return path_set

    def _init_grid_from_path(self) -> None:
        self.grid: list[list[str]] = [
            ["empty"] * self.grid_cols for _ in range(self.grid_rows)
        ]
        self.tower_at: dict[tuple[int, int], Tower] = {}

        for col, row in self.path_tiles:
            if 0 <= row < self.grid_rows and 0 <= col < self.grid_cols:
                self.grid[row][col] = "path"

        sx_px, sy_px = self.path_points[0]
        sc = int(sx_px // TILE_SIZE)
        sr = int((sy_px - HUD_BOTTOM_HEIGHT) // TILE_SIZE)
        ex_px, ey_px = self.path_points[-1]
        cc = int(ex_px // TILE_SIZE)
        cr = int((ey_px - HUD_BOTTOM_HEIGHT) // TILE_SIZE)

        if 0 <= sr < self.grid_rows and 0 <= sc < self.grid_cols:
            self.grid[sr][sc] = "spawn"
        if 0 <= cr < self.grid_rows and 0 <= cc < self.grid_cols:
            self.grid[cr][cc] = "core"

    def _init_core_sprite(self) -> None:
        cx, cy = self.path_points[-1]
        self.core_sprite_list = arcade.SpriteList()
        if os.path.exists(CORE_SPRITE):
            scale = calc_sprite_scale(CORE_SPRITE, CORE_DISPLAY_SIZE)
            self.core_base_scale = scale
            self.core_sprite = arcade.Sprite(CORE_SPRITE, scale=scale)
            self.core_sprite.center_x = cx
            self.core_sprite.center_y = cy
            self.core_sprite_list.append(self.core_sprite)
        else:
            self.core_sprite = None

    def _load_tower_icons(self) -> None:
        self.tower_icon_sprites: dict[str, arcade.Sprite | None] = {}
        self.tower_icon_list = arcade.SpriteList()
        for t_type in TOWER_STATS:
            path = TOWER_SPRITES.get(t_type, "")
            if path and os.path.exists(path):
                scale = calc_sprite_scale(path, PANEL_ICON_SIZE)
                icon = arcade.Sprite(path, scale=scale)
                self.tower_icon_sprites[t_type] = icon
                self.tower_icon_list.append(icon)
            else:
                self.tower_icon_sprites[t_type] = None

    def _build_hud_buttons(self) -> None:
        self.ui_manager.clear()
        if not self.wave_started:
            layout = arcade.gui.UIBoxLayout(vertical=False, space_between=10)
            self.btn_start_wave = arcade.gui.UIFlatButton(
                text="▶ Старт волны", width=170, height=38
            )
            self.btn_start_wave.on_click = self._on_start_wave
            layout.add(self.btn_start_wave)
            anchor = arcade.gui.UIAnchorLayout()
            anchor.add(layout, anchor_x="right", anchor_y="top", align_x=-10, align_y=-10)
            self.ui_manager.add(anchor)
        self.ui_manager.enable()

    def on_enemy_killed(self, enemy) -> None:
        self.money += enemy.reward
        self.score += SCORE_PER_KILL
        self.score_manager.kills += 1

    def on_enemy_reached_core(self, enemy) -> None:
        self.lives -= 1
        self.score_manager.lives_remaining = self.lives
        self.core_flash_timer = 0.45
        self._show_message(f"Ядро атаковано! Жизни: {self.lives}")
        if self.lives <= 0:
            self.game_over = True

    def _on_start_wave(self, event) -> None:
        if self.wave_manager.can_start_wave() and not self.wave_started:
            self.wave_started = True
            self.wave_manager.start_wave()
            self._build_hud_buttons()

    def _screen_to_grid(self, screen_x: float, screen_y: float) -> tuple[int, int]:
        world_x = screen_x + self.cam_x
        world_y = screen_y + self.cam_y
        col = int(world_x // TILE_SIZE)
        row = int((world_y - HUD_BOTTOM_HEIGHT) // TILE_SIZE)
        return col, row

    def _grid_to_world(self, col: int, row: int) -> tuple[float, float]:
        return (
            col * TILE_SIZE + TILE_SIZE / 2,
            HUD_BOTTOM_HEIGHT + row * TILE_SIZE + TILE_SIZE / 2,
        )

    def _is_valid_placement(self, col: int, row: int) -> bool:
        if row < 0 or row >= self.grid_rows or col < 0 or col >= self.grid_cols:
            return False
        return self.grid[row][col] == "empty"

    def _try_place_tower(self, tower_type: str, col: int, row: int) -> None:
        cost = TOWER_STATS[tower_type]["cost"]
        if self.money < cost:
            self._show_message(f"Недостаточно монет! Нужно: {cost}")
            return

        self.pending_type = tower_type
        self.pending_col = col
        self.pending_row = row

        q = self.quiz_manager.get_question_for_level(self.level, upgrade=False)
        if q is None:
            self._place_tower_confirmed()
            self.pending_col = self.pending_row = -1
            self.pending_type = ""
            return

        def on_answer(correct: bool):
            self.quiz_manager.check_answer(q, q.correct if correct else -1)
            self.score_manager.total_answers += 1
            if correct:
                self.quiz_manager.correct_answers += 1
                self.score_manager.correct_answers += 1
                self.score += SCORE_PER_CORRECT
                self._place_tower_confirmed()
            else:
                self.money -= cost
                self.money = max(0, self.money)
                self._show_message("Неверный ответ! Монеты потрачены.")
            self.pending_col = self.pending_row = -1
            self.pending_type = ""

        self.quiz_overlay.show(q, on_answer)
        self.paused = True

    def _place_tower_confirmed(self) -> None:
        col, row = self.pending_col, self.pending_row
        tower_type = self.pending_type
        if col < 0 or row < 0 or not self._is_valid_placement(col, row):
            return

        cost = TOWER_STATS[tower_type]["cost"]
        self.money -= cost

        wx, wy = self._grid_to_world(col, row)
        tower = create_tower(tower_type, wx, wy)
        tower.projectile_list = self.projectile_list
        tower.particle_list = self.particle_list
        tower.set_enemy_list(self.enemy_list)

        self.grid[row][col] = "tower"
        self.tower_at[(row, col)] = tower
        self.tower_list.append(tower)

        create_explosion(wx, wy, TOWER_PLACE_COLORS, self.particle_list)
        self._show_message(f"Башня «{tower.tower_name}» установлена!")

    def _try_upgrade_tower(self) -> None:
        tower = self.menu_tower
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
            self.menu_tower = None

        self.quiz_overlay.show(q, on_answer)
        self.paused = True

    def _upgrade_confirmed(self, tower: Tower, cost: int) -> None:
        self.money -= cost
        tower.upgrade()
        create_explosion(tower.center_x, tower.center_y, TOWER_PLACE_COLORS, self.particle_list)
        self._show_message(f"Башня «{tower.tower_name}» улучшена до уровня {tower.level}!")

    def _sell_tower(self) -> None:
        tower = self.menu_tower
        col, row = self.menu_col, self.menu_row
        if tower is None:
            return
        refund = tower.sell_price
        self.money += refund
        tower.remove_from_sprite_lists()
        self.tower_at.pop((row, col), None)
        if 0 <= row < self.grid_rows and 0 <= col < self.grid_cols:
            self.grid[row][col] = "empty"
        self._show_message(f"Башня продана. Возврат: {refund} монет.")
        self.tower_menu_open = False
        self.menu_tower = None
        self.menu_col = self.menu_row = -1

    def on_mouse_release(self, x: float, y: float, button: int, modifiers: int) -> None:
        if button == arcade.MOUSE_BUTTON_RIGHT:
            self.rmb_held = False

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float) -> None:
        if self.rmb_held:
            self.cam_x = self.cam_start[0] + (self.rmb_start[0] - x)
            self.cam_y = self.cam_start[1] + (self.rmb_start[1] - y)
            self._clamp_camera()

        if HUD_BOTTOM_HEIGHT < y < SCREEN_HEIGHT - HUD_TOP_HEIGHT:
            self.hover_col, self.hover_row = self._screen_to_grid(x, y)
        else:
            self.hover_col = self.hover_row = -1

    def on_key_press(self, key: int, modifiers: int) -> None:
        self.keys_held.add(key)

        if key == arcade.key.ESCAPE:
            if self.quiz_overlay.active:
                return
            if self.selected_tower_type is not None:
                self.selected_tower_type = None
            elif self.tower_menu_open:
                self.tower_menu_open = False
                self.menu_tower = None
            elif self.pause_menu_open:
                self.pause_menu_open = False
            else:
                self.pause_menu_open = True

        if key == arcade.key.SPACE and self.wave_manager.can_start_wave() and not self.wave_started:
            self.wave_started = True
            self.wave_manager.start_wave()
            self._build_hud_buttons()

    def on_key_release(self, key: int, modifiers: int) -> None:
        self.keys_held.discard(key)

    def _go_to_menu(self) -> None:
        from views.menu_view import MenuView
        self.ui_manager.disable()
        self.window.show_view(MenuView())

    def _clamp_camera(self) -> None:
        max_x = max(0.0, self.map_width - SCREEN_WIDTH)
        max_y = max(0.0, self.map_height + HUD_BOTTOM_HEIGHT - SCREEN_HEIGHT)
        self.cam_x = max(0.0, min(self.cam_x, max_x))
        self.cam_y = max(0.0, min(self.cam_y, max_y))

    def _update_camera_keys(self, delta_time: float) -> None:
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

    def on_update(self, delta_time: float) -> None:
        if self.game_over or self.victory:
            return

        if self.pause_menu_open:
            return

        self._update_camera_keys(delta_time)
        self.core_pulse_timer += delta_time
        if self.core_flash_timer > 0:
            self.core_flash_timer -= delta_time

        if self.core_sprite is not None:
            pulse = 1.0 + 0.05 * math.sin(self.core_pulse_timer * 3.0)
            self.core_sprite.scale = self.core_base_scale * pulse
            self.core_sprite.color = (
                (255, 80, 80) if self.core_flash_timer > 0 else (255, 255, 255)
            )

        if self.quiz_overlay.active:
            self.quiz_overlay.update(delta_time)
            if not self.quiz_overlay.active:
                self.paused = False
            return

        self.paused = False

        self.wave_manager.update(delta_time)

        for tower in self.tower_list:
            tower.update(delta_time)

        self.enemy_list.update(delta_time)
        self.projectile_list.update(delta_time)

        self.particle_list.update(delta_time)
        for p in [p for p in self.particle_list if p.is_dead()]:
            p.remove_from_sprite_lists()

        if self.message_timer > 0:
            self.message_timer -= delta_time

        if (
            self.wave_manager.wave_active
            and self.wave_manager.is_wave_spawning_done()
            and len(self.enemy_list) == 0
        ):
            self.wave_manager.notify_wave_complete()

        if self.wave_manager.is_level_complete() and len(self.enemy_list) == 0:
            self.victory = True
            self._end_game(victory=True)

        if self.game_over:
            self._end_game(victory=False)

    def _end_game(self, victory: bool) -> None:
        self.score_manager.lives_remaining = self.lives
        final_score = self.score_manager.calculate_score()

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
            score_manager=self.score_manager,
        )
        self.window.show_view(result)

    def on_draw(self) -> None:
        self.clear()

        self.camera.position = (
            self.cam_x + SCREEN_WIDTH / 2,
            self.cam_y + SCREEN_HEIGHT / 2,
        )
        with self.camera.activate():
            self._draw_tilemap()
            self.enemy_list.draw()
            for enemy in self.enemy_list:
                enemy.draw_health_bar()
            self.projectile_list.draw()
            self.tower_list.draw()
            for tower in self.tower_list:
                tower.draw()
            self.particle_list.draw()

            if self.tower_menu_open and self.menu_tower:
                self.menu_tower.draw_range()

            self._draw_preview()

        with self.gui_camera.activate():
            self._draw_hud()
            self._draw_tower_menu()
            self.quiz_overlay.draw()
            self.ui_manager.draw()

            if self.pause_menu_open:
                self._draw_pause_overlay()

    def _draw_tilemap(self) -> None:
        for layer_name in ("ground", "path", "decorations"):
            slist = self.tilemap_sprites.get(layer_name)
            if slist:
                slist.draw()
        self._draw_spawn_and_core()

    def _draw_spawn_and_core(self) -> None:
        sx, sy = self.path_points[0]
        arcade.draw_circle_filled(sx, sy, 24, (185, 28, 28))
        arcade.draw_circle_outline(sx, sy, 24, (255, 90, 90), 3)
        arcade.draw_text(
            ">>", sx, sy, (255, 210, 210), 13,
            anchor_x="center", anchor_y="center", bold=True,
        )
        arcade.draw_text(
            "Спавн", sx, sy + 32, (255, 130, 130), 10,
            anchor_x="center", bold=True,
        )

        ex, ey = self.path_points[-1]
        if self.core_sprite is not None:
            self.core_sprite_list.draw()
            arcade.draw_text(
                "Ядро", ex, ey + 58,
                arcade.color.GOLD, 11, anchor_x="center", bold=True,
            )
        else:
            pulse = 1.0 + 0.05 * math.sin(self.core_pulse_timer * 3.0)
            core_r = 26 * pulse
            if self.core_flash_timer > 0:
                alpha = min(220, int(self.core_flash_timer / 0.45 * 220))
                arcade.draw_circle_filled(ex, ey, core_r + 16, (220, 30, 30, alpha))
                arcade.draw_circle_filled(ex, ey, core_r, (255, 60, 60))
                arcade.draw_circle_outline(ex, ey, core_r, (255, 200, 200), 3)
            else:
                arcade.draw_circle_filled(ex, ey, core_r + 14, (20, 80, 220, 45))
                arcade.draw_circle_filled(ex, ey, core_r + 7, (50, 120, 255, 80))
                arcade.draw_circle_filled(ex, ey, core_r, (40, 100, 245))
                arcade.draw_circle_outline(ex, ey, core_r, arcade.color.GOLD, 3)
            arcade.draw_text(
                "*", ex, ey, arcade.color.WHITE, int(20 * pulse),
                anchor_x="center", anchor_y="center", bold=True,
            )
            arcade.draw_text(
                "Ядро", ex, ey + core_r + 14,
                arcade.color.GOLD, 11, anchor_x="center", bold=True,
            )

    def _draw_preview(self) -> None:
        if self.selected_tower_type is None:
            return
        col, row = self.hover_col, self.hover_row
        if col < 0 or row < 0 or col >= self.grid_cols or row >= self.grid_rows:
            return

        wx, wy = self._grid_to_world(col, row)
        stats = TOWER_STATS[self.selected_tower_type]
        is_valid = self._is_valid_placement(col, row)

        range_fill = (50, 220, 50, 40) if is_valid else (220, 50, 50, 40)
        range_outline = (50, 220, 50, 160) if is_valid else (220, 50, 50, 160)
        arcade.draw_circle_filled(wx, wy, stats["range"], range_fill)
        arcade.draw_circle_outline(wx, wy, stats["range"], range_outline, 2)

        if self._preview_type != self.selected_tower_type:
            self._preview_type = self.selected_tower_type
            self.preview_sprite_list.clear()
            self.preview_sprite = None
            path = TOWER_SPRITES.get(self.selected_tower_type, "")
            if path and os.path.exists(path):
                scale = calc_sprite_scale(path, TOWER_DISPLAY_SIZE)
                spr = arcade.Sprite(path, scale=scale)
                spr.alpha = 128
                self.preview_sprite = spr
                self.preview_sprite_list.append(spr)

        if self.preview_sprite is not None:
            self.preview_sprite.center_x = wx
            self.preview_sprite.center_y = wy
            self.preview_sprite_list.draw()
        else:
            r = (TILE_SIZE - 8) // 2
            gc = (*stats["color"], 110) if len(stats["color"]) == 3 else stats["color"]
            arcade.draw_circle_filled(wx, wy, r + 4, (40, 40, 40, 90))
            arcade.draw_circle_filled(wx, wy, r, gc)
            arcade.draw_circle_outline(wx, wy, r, (255, 255, 255, 160), 2)
            arcade.draw_text(
                stats["symbol"], wx, wy,
                (255, 255, 255, 200), font_size=14,
                anchor_x="center", anchor_y="center", bold=True,
            )

    def _draw_hud(self) -> None:
        arcade.draw_lrbt_rectangle_filled(
            0, SCREEN_WIDTH, SCREEN_HEIGHT - HUD_TOP_HEIGHT, SCREEN_HEIGHT,
            (20, 20, 45, 220),
        )
        arcade.draw_line(
            0, SCREEN_HEIGHT - HUD_TOP_HEIGHT,
            SCREEN_WIDTH, SCREEN_HEIGHT - HUD_TOP_HEIGHT,
            (80, 80, 120), 2,
        )

        y = int(SCREEN_HEIGHT - HUD_TOP_HEIGHT // 2)

        lives_col = (255, 70, 70) if self.lives <= 2 else (220, 50, 50)
        lives_size = 20 if self.lives <= 2 else 18
        arcade.draw_text(f"♥ {self.lives}", 12, y, lives_col, lives_size,
                         anchor_y="center", bold=True)
        arcade.draw_text(f"$ {self.money}", 110, y, (255, 215, 0), 18,
                         anchor_y="center", bold=True)
        arcade.draw_text(f"Очки: {self.score}", 240, y, arcade.color.CYAN, 15,
                         anchor_y="center")

        wave_text = self.wave_manager.get_wave_display()
        arcade.draw_text(wave_text, SCREEN_WIDTH // 2, y,
                         arcade.color.WHITE, 17,
                         anchor_x="center", anchor_y="center")

        if self.wave_manager.between_waves:
            countdown = self.wave_manager.get_pause_countdown()
            arcade.draw_text(
                f"Следующая волна через {countdown}...",
                SCREEN_WIDTH / 2, SCREEN_HEIGHT - HUD_TOP_HEIGHT - 24,
                (255, 220, 50), 14, anchor_x="center",
            )

        if self.message_timer > 0 and self.message:
            alpha = min(255, int(self.message_timer * 255))
            arcade.draw_text(
                self.message,
                SCREEN_WIDTH / 2, SCREEN_HEIGHT - HUD_TOP_HEIGHT - 48,
                (255, 255, 255, alpha), 14, anchor_x="center",
            )

        self._draw_tower_buttons()

    def _draw_tower_buttons(self) -> None:
        panel_h = HUD_BOTTOM_HEIGHT
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, panel_h, (20, 20, 45, 210))
        arcade.draw_line(0, panel_h, SCREEN_WIDTH, panel_h, (80, 80, 120), 2)

        tower_types = list(TOWER_STATS.items())
        btn_w = 220
        total = len(tower_types) * btn_w + (len(tower_types) - 1) * 10
        start_x = int((SCREEN_WIDTH - total) / 2)
        by = 7
        btn_h = panel_h - 14

        for i, (t_type, t_stats) in enumerate(tower_types):
            bx = int(start_x + i * (btn_w + 10))
            can_afford = self.money >= t_stats["cost"]
            is_selected = (self.selected_tower_type == t_type)

            bg = (55, 75, 135) if is_selected else (38, 38, 75) if can_afford else (55, 28, 28)
            arcade.draw_lrbt_rectangle_filled(bx, bx + btn_w, by, by + btn_h, bg)

            border_col = (255, 240, 80) if is_selected else t_stats["color"]
            arcade.draw_lrbt_rectangle_outline(
                bx, bx + btn_w, by, by + btn_h, border_col, 3 if is_selected else 2
            )

            icon = self.tower_icon_sprites.get(t_type)
            if icon:
                icon.center_x = int(bx + 22)
                icon.center_y = int(by + btn_h // 2)
                text_cx = int(bx + btn_w / 2) + 18
            else:
                text_cx = int(bx + btn_w / 2)

            name_col = t_stats["color"] if (can_afford or is_selected) else (110, 110, 110)
            arcade.draw_text(
                f"{t_stats['symbol']} {t_stats['name']}",
                text_cx, int(by + btn_h * 0.65),
                name_col, 13, anchor_x="center", anchor_y="center", bold=True,
            )
            arcade.draw_text(
                f"{t_stats['cost']} монет | Урон:{t_stats['damage']} R:{t_stats['range']}",
                text_cx, int(by + btn_h * 0.28),
                arcade.color.LIGHT_GRAY if (can_afford or is_selected) else (75, 75, 75),
                10, anchor_x="center", anchor_y="center",
            )

        self.tower_icon_list.draw()

    def _draw_tower_menu(self) -> None:
        if not self.tower_menu_open or self.menu_tower is None:
            return

        tower = self.menu_tower
        sx = tower.center_x - self.cam_x
        sy = tower.center_y - self.cam_y

        menu_w = 270
        menu_h = 200 if tower.level < 3 else 160
        mx = max(10, min(sx - menu_w / 2, SCREEN_WIDTH - menu_w - 10))
        my = max(
            HUD_BOTTOM_HEIGHT + 10,
            min(sy + 40, SCREEN_HEIGHT - HUD_TOP_HEIGHT - menu_h - 10),
        )

        arcade.draw_lrbt_rectangle_filled(mx, mx + menu_w, my, my + menu_h, (22, 22, 52, 235))
        arcade.draw_lrbt_rectangle_outline(mx, mx + menu_w, my, my + menu_h, (100, 100, 200), 2)

        arcade.draw_text(
            f"{tower.tower_name}  Ур.{tower.level}/3",
            mx + menu_w / 2, my + menu_h - 16,
            arcade.color.GOLD, 14, anchor_x="center", anchor_y="center", bold=True,
        )

        stat_y = my + menu_h - 40
        dmg_str = f"Урон: {tower.damage:.0f}"
        rng_str = f"R: {tower.fire_range:.0f}"
        spd_str = f"Скор: {tower.fire_rate:.2f}с"

        if tower.level < 3:
            nd = tower.damage * UPGRADE_MULTIPLIER
            nr = tower.fire_range * 1.1
            nfr = tower.fire_rate * 0.85
            arcade.draw_text(
                f"{dmg_str} → {nd:.0f}",
                mx + 10, stat_y, (200, 220, 255), 12,
            )
            arcade.draw_text(
                f"{rng_str} → {nr:.0f}",
                mx + 10, stat_y - 18, (200, 220, 255), 12,
            )
            arcade.draw_text(
                f"{spd_str} → {nfr:.2f}с",
                mx + 10, stat_y - 36, (200, 220, 255), 12,
            )
        else:
            arcade.draw_text(
                f"{dmg_str}  {rng_str}  {spd_str}",
                mx + 10, stat_y, (200, 220, 255), 12,
            )
            arcade.draw_text(
                "Максимальный уровень",
                mx + menu_w / 2, stat_y - 24,
                arcade.color.GOLD, 13, anchor_x="center",
            )

        if tower.level < 3:
            cost = tower.upgrade_cost
            can = self.money >= cost
            btn_top = my + 70
            arcade.draw_lrbt_rectangle_filled(
                mx + 8, mx + menu_w - 8, btn_top, btn_top + 36,
                (40, 180, 40) if can else (70, 70, 70),
            )
            arcade.draw_text(
                f"Улучшить ({cost} монет)",
                mx + menu_w / 2, btn_top + 18,
                arcade.color.WHITE, 13, anchor_x="center", anchor_y="center",
            )

        refund = tower.sell_price
        sell_top = my + 24
        arcade.draw_lrbt_rectangle_filled(
            mx + 8, mx + menu_w - 8, sell_top, sell_top + 36, (155, 38, 38)
        )
        arcade.draw_text(
            f"Продать (+{refund} монет)",
            mx + menu_w / 2, sell_top + 18,
            arcade.color.WHITE, 13, anchor_x="center", anchor_y="center",
        )

    def _draw_pause_overlay(self) -> None:
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (0, 0, 0, 160))

        pw, ph = 380, 220
        px = SCREEN_WIDTH / 2 - pw / 2
        py = SCREEN_HEIGHT / 2 - ph / 2

        arcade.draw_lrbt_rectangle_filled(px, px + pw, py, py + ph, (18, 18, 48, 240))
        arcade.draw_lrbt_rectangle_outline(px, px + pw, py, py + ph, (100, 100, 220), 3)

        arcade.draw_text(
            "ПАУЗА",
            SCREEN_WIDTH / 2, py + ph - 38,
            arcade.color.WHITE, 32,
            anchor_x="center", anchor_y="center", bold=True,
        )

        arcade.draw_lrbt_rectangle_filled(px + 30, px + pw - 30, py + 110, py + 158, (40, 140, 40))
        arcade.draw_text(
            "Продолжить",
            SCREEN_WIDTH / 2, py + 134,
            arcade.color.WHITE, 18,
            anchor_x="center", anchor_y="center",
        )

        arcade.draw_lrbt_rectangle_filled(px + 30, px + pw - 30, py + 44, py + 92, (140, 40, 40))
        arcade.draw_text(
            "В главное меню",
            SCREEN_WIDTH / 2, py + 68,
            arcade.color.WHITE, 18,
            anchor_x="center", anchor_y="center",
        )

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int) -> None:
        if self.quiz_overlay.active:
            return

        if self.pause_menu_open:
            pw, ph = 380, 220
            px = SCREEN_WIDTH / 2 - pw / 2
            py = SCREEN_HEIGHT / 2 - ph / 2
            if px + 30 <= x <= px + pw - 30:
                if py + 110 <= y <= py + 158:
                    self.pause_menu_open = False
                    return
                if py + 44 <= y <= py + 92:
                    self._go_to_menu()
                    return
            return

        if button == arcade.MOUSE_BUTTON_RIGHT:
            if self.selected_tower_type is not None:
                self.selected_tower_type = None
                return
            self.rmb_held = True
            self.rmb_start = (x, y)
            self.cam_start = (self.cam_x, self.cam_y)
            return

        if button != arcade.MOUSE_BUTTON_LEFT:
            return

        if y < HUD_BOTTOM_HEIGHT:
            self._handle_tower_button_click(x)
            return

        if y > SCREEN_HEIGHT - HUD_TOP_HEIGHT:
            return

        if self.tower_menu_open and self.menu_tower is not None:
            tower = self.menu_tower
            sx = tower.center_x - self.cam_x
            sy = tower.center_y - self.cam_y
            menu_w = 270
            menu_h = 200 if tower.level < 3 else 160
            mx = max(10, min(sx - menu_w / 2, SCREEN_WIDTH - menu_w - 10))
            my = max(
                HUD_BOTTOM_HEIGHT + 10,
                min(sy + 40, SCREEN_HEIGHT - HUD_TOP_HEIGHT - menu_h - 10),
            )
            if tower.level < 3:
                btn_top = my + 70
                if mx + 8 <= x <= mx + menu_w - 8 and btn_top <= y <= btn_top + 36:
                    self._try_upgrade_tower()
                    return
            sell_top = my + 24
            if mx + 8 <= x <= mx + menu_w - 8 and sell_top <= y <= sell_top + 36:
                self._sell_tower()
                return
            self.tower_menu_open = False
            self.menu_tower = None
            return

        col, row = self._screen_to_grid(x, y)

        if 0 <= row < self.grid_rows and 0 <= col < self.grid_cols:
            if self.grid[row][col] == "tower":
                tower = self.tower_at.get((row, col))
                if tower:
                    self.tower_menu_open = True
                    self.menu_tower = tower
                    self.menu_col = col
                    self.menu_row = row
                    self.selected_tower_type = None
                    return

        if self.selected_tower_type is not None:
            if self._is_valid_placement(col, row):
                self._try_place_tower(self.selected_tower_type, col, row)
            else:
                self._show_message("Нельзя ставить башню здесь!")
            return

        if self.tower_menu_open:
            self.tower_menu_open = False
            self.menu_tower = None

    def _handle_tower_button_click(self, x: float) -> None:
        tower_types = list(TOWER_STATS.items())
        btn_w = 220
        total = len(tower_types) * btn_w + (len(tower_types) - 1) * 10
        start_x = (SCREEN_WIDTH - total) / 2

        for i, (t_type, _) in enumerate(tower_types):
            bx = start_x + i * (btn_w + 10)
            if bx <= x <= bx + btn_w:
                if self.selected_tower_type == t_type:
                    self.selected_tower_type = None
                else:
                    self.selected_tower_type = t_type
                    self.tower_menu_open = False
                    self.menu_tower = None
                return

    def _show_message(self, text: str, duration: float = 2.5) -> None:
        self.message = text
        self.message_timer = duration

    def on_show_view(self) -> None:
        self.ui_manager.enable()
        arcade.set_background_color((15, 20, 35))

    def on_hide_view(self) -> None:
        self.ui_manager.disable()
