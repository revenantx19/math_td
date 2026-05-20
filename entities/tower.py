import os
import math
import arcade
from constants import (
    TOWER_STATS, TOWER_SPRITES,
    UPGRADE_MULTIPLIER, UPGRADE_COST_MULTIPLIER, TILE_SIZE,
    TOWER_DISPLAY_SIZE,
)
from utils import calc_sprite_scale


class Tower(arcade.Sprite):

    def __init__(
        self,
        tower_type: str,
        slot_x: float,
        slot_y: float,
    ) -> None:
        sprite_path = TOWER_SPRITES.get(tower_type, "")
        self.use_sprite: bool = bool(sprite_path and os.path.exists(sprite_path))

        if self.use_sprite:
            scale = calc_sprite_scale(sprite_path, TOWER_DISPLAY_SIZE)
            self._base_scale: float = scale
            super().__init__(sprite_path, scale=scale)
        else:
            self._base_scale = 1.0
            super().__init__()
            try:
                from PIL import Image
                self.texture = arcade.Texture(Image.new("RGBA", (1, 1), (0, 0, 0, 0)))
            except ImportError:
                pass
            self.width = TILE_SIZE - 8
            self.height = TILE_SIZE - 8

        self.tower_type = tower_type
        stats = TOWER_STATS[tower_type]

        self.tower_name: str = stats["name"]
        self.level: int = 1
        self.damage: float = float(stats["damage"])
        self.fire_range: float = float(stats["range"])
        self.fire_rate: float = float(stats["fire_rate"])
        self.fire_timer: float = 0.0
        self.base_cost: int = stats["cost"]
        self.tower_color: tuple = stats["color"]
        self.tower_symbol: str = stats["symbol"]

        self.center_x = slot_x
        self.center_y = slot_y
        self.target = None

        self.projectile_list: arcade.SpriteList | None = None
        self.particle_list: arcade.SpriteList | None = None

    @property
    def upgrade_cost(self) -> int:
        return int(self.base_cost * (UPGRADE_COST_MULTIPLIER ** self.level))

    @property
    def sell_price(self) -> int:
        total = self.base_cost
        for lvl in range(1, self.level):
            total += int(self.base_cost * (UPGRADE_COST_MULTIPLIER ** lvl))
        return total // 2

    def upgrade(self) -> bool:
        if self.level >= 3:
            return False
        self.level += 1
        self.damage *= UPGRADE_MULTIPLIER
        self.fire_range *= 1.1
        self.fire_rate *= 0.85
        if self.use_sprite:
            target = TOWER_DISPLAY_SIZE + (self.level - 1) * 6
            self.scale = self._base_scale * target / TOWER_DISPLAY_SIZE
        return True

    def update(self, delta_time: float = 1 / 60) -> None:
        self.fire_timer -= delta_time
        if self.fire_timer <= 0:
            if self.target is None or not self._is_valid_target(self.target):
                self.target = None
            if self.target is None and hasattr(self, "_enemy_list"):
                self.target = self.find_target(self._enemy_list)
            if self.target:
                self.shoot(self.target)
                self.fire_timer = self.fire_rate

    def find_target(self, enemy_list: arcade.SpriteList) -> "arcade.Sprite | None":
        closest = None
        min_dist = float("inf")
        for enemy in enemy_list:
            d = math.hypot(
                enemy.center_x - self.center_x,
                enemy.center_y - self.center_y,
            )
            if d <= self.fire_range and d < min_dist:
                min_dist = d
                closest = enemy
        return closest

    def _is_valid_target(self, target) -> bool:
        d = math.hypot(
            target.center_x - self.center_x,
            target.center_y - self.center_y,
        )
        return d <= self.fire_range and target.hp > 0

    def shoot(self, target) -> None:
        from entities.projectile import Projectile
        if self.projectile_list is None:
            return
        proj = Projectile(
            start_x=self.center_x,
            start_y=self.center_y,
            target=target,
            damage=self.damage,
            tower_type=self.tower_type,
            color=self.tower_color,
            aoe_radius=self._get_aoe_radius(),
            slow_factor=self._get_slow_factor(),
        )
        proj.enemy_list = getattr(self, "_enemy_list", None)
        proj.particle_list = self.particle_list
        self.projectile_list.append(proj)

    def _get_aoe_radius(self) -> float:
        return 0.0

    def _get_slow_factor(self) -> float:
        return 1.0

    def set_enemy_list(self, enemy_list: arcade.SpriteList) -> None:
        self._enemy_list = enemy_list

    def draw(self) -> None:
        if not self.use_sprite:
            r = (TILE_SIZE - 8) // 2
            arcade.draw_circle_filled(self.center_x, self.center_y, r + 4, (40, 40, 40))
            arcade.draw_circle_filled(self.center_x, self.center_y, r, self.tower_color)
            arcade.draw_circle_outline(self.center_x, self.center_y, r, (255, 255, 255), 2)
            arcade.draw_text(
                self.tower_symbol,
                self.center_x, self.center_y,
                arcade.color.WHITE, font_size=14,
                anchor_x="center", anchor_y="center", bold=True,
            )

        r = (TILE_SIZE - 8) // 2
        for i in range(self.level):
            dot_x = self.center_x - 8 + i * 8
            dot_y = self.center_y - r - 8
            arcade.draw_circle_filled(dot_x, dot_y, 3, arcade.color.GOLD)

    def draw_range(self) -> None:
        arcade.draw_circle_outline(
            self.center_x, self.center_y, self.fire_range,
            (200, 200, 255, 80), 2,
        )


class CalculatorTower(Tower):

    def __init__(self, slot_x: float, slot_y: float) -> None:
        super().__init__("calculator", slot_x, slot_y)


class ProtractorTower(Tower):

    def __init__(self, slot_x: float, slot_y: float) -> None:
        super().__init__("protractor", slot_x, slot_y)
        self._slow = TOWER_STATS["protractor"]["slow_factor"]

    def _get_slow_factor(self) -> float:
        return self._slow


class CompassTower(Tower):

    def __init__(self, slot_x: float, slot_y: float) -> None:
        super().__init__("compass", slot_x, slot_y)
        self._aoe = float(TOWER_STATS["compass"]["aoe_radius"])

    def _get_aoe_radius(self) -> float:
        return self._aoe


class LogarithmTower(Tower):

    def __init__(self, slot_x: float, slot_y: float) -> None:
        super().__init__("logarithm", slot_x, slot_y)


TOWER_CLASSES: dict[str, type] = {
    "calculator": CalculatorTower,
    "protractor": ProtractorTower,
    "compass": CompassTower,
    "logarithm": LogarithmTower,
}


def create_tower(tower_type: str, slot_x: float, slot_y: float) -> Tower:
    cls = TOWER_CLASSES.get(tower_type, CalculatorTower)
    return cls(slot_x, slot_y)
