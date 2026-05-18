"""entities/projectile.py — Снаряды башен."""

import math
import arcade
from PIL import Image
from constants import PROJECTILE_SPEED


class Projectile(arcade.Sprite):
    """Снаряд, летящий от башни к позиции цели."""

    def __init__(
        self,
        start_x: float,
        start_y: float,
        target_x: float,
        target_y: float,
        damage: float,
        color: tuple = (255, 255, 0),
        radius: int = 5,
        aoe_radius: float = 0.0,
        slow_factor: float = 1.0,
    ) -> None:
        """Инициализирует снаряд.

        Args:
            start_x: Начальная X.
            start_y: Начальная Y.
            target_x: Целевая X.
            target_y: Целевая Y.
            damage: Урон при попадании.
            color: Цвет снаряда.
            radius: Радиус снаряда (px).
            aoe_radius: Радиус взрыва (0 = одиночный урон).
            slow_factor: Коэффициент замедления (1.0 = нет замедления).
        """
        super().__init__()
        self.center_x = start_x
        self.center_y = start_y

        self.target_x = target_x
        self.target_y = target_y
        self.damage = damage
        self.proj_color = color
        self.proj_radius = radius
        self.aoe_radius = aoe_radius
        self.slow_factor = slow_factor

        # Вычисляем направление
        dx = target_x - start_x
        dy = target_y - start_y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.vel_x = dx / dist * PROJECTILE_SPEED
            self.vel_y = dy / dist * PROJECTILE_SPEED
        else:
            self.vel_x = 0.0
            self.vel_y = 0.0

        # Ссылки для обработки попаданий
        self.enemy_list: arcade.SpriteList | None = None
        self.particle_list: arcade.SpriteList | None = None
        self.game_view = None

        # Невидимая текстура-заглушка (рисуем вручную)
        self.texture = arcade.Texture(Image.new("RGBA", (1, 1), (0, 0, 0, 0)))
        self.width = radius * 2
        self.height = radius * 2

    def update(self, delta_time: float = 1 / 60) -> None:
        """Двигает снаряд к цели, при попадании наносит урон."""
        self.center_x += self.vel_x * delta_time
        self.center_y += self.vel_y * delta_time

        dist = math.hypot(
            self.center_x - self.target_x,
            self.center_y - self.target_y,
        )

        if dist < 12:
            self._on_hit()

    def _on_hit(self) -> None:
        """Обрабатывает попадание снаряда в цель."""
        if self.enemy_list is None:
            self.remove_from_sprite_lists()
            return

        if self.aoe_radius > 0:
            # Урон по области
            for enemy in list(self.enemy_list):
                d = math.hypot(
                    enemy.center_x - self.center_x,
                    enemy.center_y - self.center_y,
                )
                if d <= self.aoe_radius:
                    enemy.take_damage(self.damage)
        else:
            # Урон ближайшему врагу
            closest = None
            min_d = float("inf")
            for enemy in self.enemy_list:
                d = math.hypot(
                    enemy.center_x - self.center_x,
                    enemy.center_y - self.center_y,
                )
                if d < min_d:
                    min_d = d
                    closest = enemy
            if closest and min_d < 40:
                closest.take_damage(self.damage)
                if self.slow_factor < 1.0:
                    closest.apply_slow(self.slow_factor)

        # Визуальный эффект попадания
        if self.particle_list is not None:
            from entities.particles import create_explosion
            from entities.particles import EXPLOSION_COLORS
            create_explosion(
                self.center_x, self.center_y, EXPLOSION_COLORS,
                self.particle_list, count=5,
            )

        self.remove_from_sprite_lists()

    def draw(self) -> None:
        """Рисует снаряд как цветной круг."""
        arcade.draw_circle_filled(
            self.center_x, self.center_y, self.proj_radius, self.proj_color
        )
