"""entities/enemy.py — Базовый класс врага и его подклассы."""

import math
import arcade
from PIL import Image
from constants import ENEMY_STATS, SLOW_DURATION, TILE_SIZE


class Enemy(arcade.Sprite):
    """Базовый класс врага, движущегося по пути к ядру знаний."""

    def __init__(
        self,
        enemy_type: str,
        path_points: list[tuple[float, float]],
    ) -> None:
        """Инициализирует врага с типом и маршрутом движения."""
        super().__init__()
        self.enemy_type = enemy_type
        stats = ENEMY_STATS[enemy_type]

        self.hp: float = float(stats["hp"])
        self.max_hp: float = float(stats["hp"])
        self.base_speed: float = float(stats["speed"])
        self.speed: float = self.base_speed
        self.reward: int = stats["reward"]
        self.enemy_name: str = stats["name"]
        self.enemy_color: tuple = stats["color"]

        self.path_points: list[tuple[float, float]] = path_points
        self.current_point_index: int = 1

        self.slow_timer: float = 0.0
        self.slow_factor: float = 1.0

        # Ссылки для callbacks
        self.game_view = None
        self.particle_list: arcade.SpriteList | None = None

        # Размер спрайта
        self._size = TILE_SIZE // 2
        self._setup_texture()

        if path_points:
            self.center_x, self.center_y = path_points[0]

    def _setup_texture(self) -> None:
        """Создаёт текстуру врага как цветной круг."""
        size = self._size
        color = self.enemy_color if len(self.enemy_color) == 4 else (*self.enemy_color, 255)
        self.texture = arcade.Texture(Image.new("RGBA", (size, size), color))
        self.width = size
        self.height = size

    def update(self, delta_time: float = 1 / 60) -> None:
        """Перемещает врага по маршруту, обрабатывает замедление."""
        # Обновляем таймер замедления
        if self.slow_timer > 0:
            self.slow_timer -= delta_time
            self.speed = self.base_speed * self.slow_factor
            if self.slow_timer <= 0:
                self.speed = self.base_speed
                self.slow_factor = 1.0

        if self.current_point_index >= len(self.path_points):
            self._reach_core()
            return

        target_x, target_y = self.path_points[self.current_point_index]
        dx = target_x - self.center_x
        dy = target_y - self.center_y
        dist = math.hypot(dx, dy)

        step = self.speed * delta_time

        if dist <= step:
            self.center_x = target_x
            self.center_y = target_y
            self.current_point_index += 1
        else:
            self.center_x += dx / dist * step
            self.center_y += dy / dist * step

    def apply_slow(self, factor: float, duration: float = SLOW_DURATION) -> None:
        """Накладывает эффект замедления на врага."""
        self.slow_factor = factor
        self.slow_timer = duration
        self.speed = self.base_speed * factor

    def take_damage(self, amount: float) -> None:
        """Уменьшает HP врага; при смерти вызывает on_death()."""
        self.hp -= amount
        if self.hp <= 0:
            self.on_death()

    def on_death(self) -> None:
        """Обрабатывает смерть врага: частицы, награда, удаление."""
        from entities.particles import create_explosion, EXPLOSION_COLORS
        if self.particle_list is not None:
            create_explosion(self.center_x, self.center_y, EXPLOSION_COLORS, self.particle_list)
        if self.game_view is not None:
            self.game_view.on_enemy_killed(self)
        self.remove_from_sprite_lists()

    def _reach_core(self) -> None:
        """Враг достиг ядра — отнимает жизнь."""
        if self.game_view is not None:
            self.game_view.on_enemy_reached_core(self)
        self.remove_from_sprite_lists()

    def draw_health_bar(self) -> None:
        """Рисует полоску HP над спрайтом."""
        bar_width = self._size
        bar_height = 6
        bar_x = self.center_x - bar_width / 2
        bar_y = self.center_y + self._size / 2 + 4

        ratio = self.hp / self.max_hp
        if ratio > 0.6:
            fill_color = arcade.color.GREEN
        elif ratio > 0.3:
            fill_color = arcade.color.YELLOW
        else:
            fill_color = arcade.color.RED

        # Фон
        arcade.draw_lrbt_rectangle_filled(
            bar_x, bar_x + bar_width, bar_y, bar_y + bar_height,
            (50, 50, 50, 180),
        )
        # Заполненная часть
        if ratio > 0:
            arcade.draw_lrbt_rectangle_filled(
                bar_x, bar_x + bar_width * ratio, bar_y, bar_y + bar_height,
                fill_color,
            )

    def draw(self) -> None:
        """Рисует врага и полоску здоровья."""
        # Тело
        arcade.draw_circle_filled(self.center_x, self.center_y, self._size / 2, self.enemy_color)
        # Обводка
        arcade.draw_circle_outline(self.center_x, self.center_y, self._size / 2, (0, 0, 0), 2)
        # Буква типа
        initial = self.enemy_name[0]
        arcade.draw_text(
            initial,
            self.center_x,
            self.center_y,
            arcade.color.WHITE,
            font_size=12,
            anchor_x="center",
            anchor_y="center",
            bold=True,
        )
        self.draw_health_bar()


class Bug(Enemy):
    """Обычный враг-«Баг»: средние HP, средняя скорость."""

    def __init__(self, path_points: list[tuple[float, float]]) -> None:
        """Инициализирует врага типа «Баг»."""
        super().__init__("bug", path_points)


class Glitch(Enemy):
    """Быстрый враг-«Глитч»: малые HP, высокая скорость."""

    def __init__(self, path_points: list[tuple[float, float]]) -> None:
        """Инициализирует врага типа «Глитч»."""
        super().__init__("glitch", path_points)


class Virus(Enemy):
    """Прочный враг-«Вирус»: высокие HP, малая скорость."""

    def __init__(self, path_points: list[tuple[float, float]]) -> None:
        """Инициализирует врага типа «Вирус»."""
        super().__init__("virus", path_points)


class Boss(Enemy):
    """Босс: огромные HP, большой размер, медленный."""

    def __init__(self, path_points: list[tuple[float, float]]) -> None:
        """Инициализирует врага типа «Босс»."""
        super().__init__("boss", path_points)
        # Боссы крупнее
        self._size = int(TILE_SIZE * 0.9)


# Фабрика врагов по типу
ENEMY_CLASSES: dict[str, type] = {
    "bug": Bug,
    "glitch": Glitch,
    "virus": Virus,
    "boss": Boss,
}


def create_enemy(
    enemy_type: str,
    path_points: list[tuple[float, float]],
) -> Enemy:
    """Создаёт врага нужного типа по строковому идентификатору.

    Args:
        enemy_type: Тип врага («bug», «glitch», «virus», «boss»).
        path_points: Список координат маршрута.

    Returns:
        Экземпляр подкласса Enemy.
    """
    cls = ENEMY_CLASSES.get(enemy_type, Bug)
    return cls(path_points)
