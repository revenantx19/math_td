import os
import math
import arcade
from constants import PROJECTILE_SPRITES, PROJECTILE_SPEED, PROJECTILE_DISPLAY_SIZE
from utils import calc_sprite_scale


class Projectile(arcade.Sprite):

    def __init__(
        self,
        start_x: float,
        start_y: float,
        target,
        damage: float,
        tower_type: str = "calculator",
        color: tuple = (255, 255, 0),
        radius: int = 7,
        aoe_radius: float = 0.0,
        slow_factor: float = 1.0,
    ) -> None:
        sprite_path = PROJECTILE_SPRITES.get(tower_type, "")
        if sprite_path and os.path.exists(sprite_path):
            scale = calc_sprite_scale(sprite_path, PROJECTILE_DISPLAY_SIZE)
            super().__init__(sprite_path, scale=scale)
        else:
            super().__init__()
            color_rgb = color[:3] if len(color) > 3 else tuple(color)
            _fc = arcade.SpriteCircle(radius, color_rgb)
            self.texture = _fc.texture
            self.width = radius * 2
            self.height = radius * 2

        self.center_x = start_x
        self.center_y = start_y

        self.tracked_target = target
        self.target_x: float = target.center_x
        self.target_y: float = target.center_y

        self.damage = damage
        self.aoe_radius = aoe_radius
        self.slow_factor = slow_factor

        self.vel_x: float = 0.0
        self.vel_y: float = 0.0
        self._update_velocity()

        self.enemy_list: arcade.SpriteList | None = None
        self.particle_list: arcade.SpriteList | None = None

    def _update_velocity(self) -> None:
        dx = self.target_x - self.center_x
        dy = self.target_y - self.center_y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.vel_x = dx / dist * PROJECTILE_SPEED
            self.vel_y = dy / dist * PROJECTILE_SPEED

    def _is_target_alive(self) -> bool:
        t = self.tracked_target
        return (
            t is not None
            and hasattr(t, "hp")
            and t.hp > 0
            and len(t.sprite_lists) > 0
        )

    def update(self, delta_time: float = 1 / 60) -> None:
        if not self._is_target_alive():
            self.remove_from_sprite_lists()
            return

        self.target_x = self.tracked_target.center_x
        self.target_y = self.tracked_target.center_y
        self._update_velocity()

        self.center_x += self.vel_x * delta_time
        self.center_y += self.vel_y * delta_time

        dist = math.hypot(
            self.center_x - self.target_x,
            self.center_y - self.target_y,
        )
        if dist < 10:
            self._on_hit()

    def _on_hit(self) -> None:
        if self.enemy_list is None:
            self.remove_from_sprite_lists()
            return

        if self.aoe_radius > 0:
            for enemy in list(self.enemy_list):
                d = math.hypot(
                    enemy.center_x - self.center_x,
                    enemy.center_y - self.center_y,
                )
                if d <= self.aoe_radius:
                    enemy.take_damage(self.damage)
        else:
            target = self.tracked_target
            if self._is_target_alive():
                target.take_damage(self.damage)
                if self.slow_factor < 1.0:
                    target.apply_slow(self.slow_factor)

        if self.particle_list is not None:
            from entities.particles import create_explosion, EXPLOSION_COLORS
            create_explosion(
                self.center_x, self.center_y, EXPLOSION_COLORS,
                self.particle_list, count=5,
            )

        self.remove_from_sprite_lists()
