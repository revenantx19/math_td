"""entities/tower.py — Базовый класс башни и четыре подкласса."""

import math
import arcade
from PIL import Image
from constants import TOWER_STATS, UPGRADE_MULTIPLIER, UPGRADE_COST_MULTIPLIER, TILE_SIZE


class Tower(arcade.Sprite):
    """Базовый класс башни, стреляющей по ближайшему врагу."""

    def __init__(
        self,
        tower_type: str,
        slot_x: float,
        slot_y: float,
    ) -> None:
        """Инициализирует башню на заданном слоте.

        Args:
            tower_type: Тип башни из TOWER_STATS.
            slot_x: X-координата слота.
            slot_y: Y-координата слота.
        """
        super().__init__()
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

        # Ссылки
        self.projectile_list: arcade.SpriteList | None = None
        self.particle_list: arcade.SpriteList | None = None

        # Текстура-заглушка
        self.texture = arcade.Texture(Image.new("RGBA", (1, 1), (0, 0, 0, 0)))
        self.width = TILE_SIZE - 8
        self.height = TILE_SIZE - 8

    @property
    def upgrade_cost(self) -> int:
        """Стоимость следующего улучшения."""
        return int(self.base_cost * (UPGRADE_COST_MULTIPLIER ** self.level))

    @property
    def sell_price(self) -> int:
        """Цена продажи (50% от суммарных вложений)."""
        total = self.base_cost
        for lvl in range(1, self.level):
            total += int(self.base_cost * (UPGRADE_COST_MULTIPLIER ** lvl))
        return total // 2

    def upgrade(self) -> bool:
        """Улучшает башню, если уровень < 3.

        Returns:
            True при успешном улучшении.
        """
        if self.level >= 3:
            return False
        self.level += 1
        self.damage *= UPGRADE_MULTIPLIER
        self.fire_range *= 1.1
        self.fire_rate *= 0.85  # скорострельность увеличивается
        return True

    def update(self, delta_time: float = 1 / 60) -> None:
        """Ищет цель и стреляет при готовности."""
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
        """Возвращает ближайшего врага в зоне обстрела.

        Args:
            enemy_list: Список всех врагов на карте.

        Returns:
            Ближайший враг или None.
        """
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
        """Проверяет, что цель ещё в радиусе и жива."""
        d = math.hypot(
            target.center_x - self.center_x,
            target.center_y - self.center_y,
        )
        return d <= self.fire_range and target.hp > 0

    def shoot(self, target) -> None:
        """Создаёт снаряд и добавляет в projectile_list."""
        from entities.projectile import Projectile
        if self.projectile_list is None:
            return
        proj = Projectile(
            start_x=self.center_x,
            start_y=self.center_y,
            target_x=target.center_x,
            target_y=target.center_y,
            damage=self.damage,
            color=self.tower_color,
            aoe_radius=self._get_aoe_radius(),
            slow_factor=self._get_slow_factor(),
        )
        proj.enemy_list = getattr(self, "_enemy_list", None)
        proj.particle_list = self.particle_list
        self.projectile_list.append(proj)

    def _get_aoe_radius(self) -> float:
        """Радиус взрыва (переопределяется в CompassTower)."""
        return 0.0

    def _get_slow_factor(self) -> float:
        """Коэффициент замедления (переопределяется в ProtractorTower)."""
        return 1.0

    def set_enemy_list(self, enemy_list: arcade.SpriteList) -> None:
        """Привязывает список врагов к башне."""
        self._enemy_list = enemy_list

    def draw(self) -> None:
        """Рисует башню: основание, тело, символ, индикатор уровня."""
        r = (TILE_SIZE - 8) // 2

        # Основание
        arcade.draw_circle_filled(self.center_x, self.center_y, r + 4, (40, 40, 40))
        # Тело башни
        arcade.draw_circle_filled(self.center_x, self.center_y, r, self.tower_color)
        arcade.draw_circle_outline(self.center_x, self.center_y, r, (255, 255, 255), 2)

        # Символ
        arcade.draw_text(
            self.tower_symbol,
            self.center_x,
            self.center_y,
            arcade.color.WHITE,
            font_size=14,
            anchor_x="center",
            anchor_y="center",
            bold=True,
        )

        # Уровень
        for i in range(self.level):
            dot_x = self.center_x - 8 + i * 8
            dot_y = self.center_y - r - 8
            arcade.draw_circle_filled(dot_x, dot_y, 3, arcade.color.GOLD)

    def draw_range(self) -> None:
        """Рисует радиус обстрела при выделении."""
        arcade.draw_circle_outline(
            self.center_x, self.center_y, self.fire_range,
            (200, 200, 255, 80), 2,
        )


class CalculatorTower(Tower):
    """Калькулятор — стандартный одиночный урон."""

    def __init__(self, slot_x: float, slot_y: float) -> None:
        """Инициализирует башню «Калькулятор»."""
        super().__init__("calculator", slot_x, slot_y)


class ProtractorTower(Tower):
    """Транспортир — замедляет врагов при попадании."""

    def __init__(self, slot_x: float, slot_y: float) -> None:
        """Инициализирует башню «Транспортир»."""
        super().__init__("protractor", slot_x, slot_y)
        self._slow = TOWER_STATS["protractor"]["slow_factor"]

    def _get_slow_factor(self) -> float:
        """Возвращает коэффициент замедления."""
        return self._slow


class CompassTower(Tower):
    """Циркуль — снаряд взрывается, нанося урон по области."""

    def __init__(self, slot_x: float, slot_y: float) -> None:
        """Инициализирует башню «Циркуль»."""
        super().__init__("compass", slot_x, slot_y)
        self._aoe = float(TOWER_STATS["compass"]["aoe_radius"])

    def _get_aoe_radius(self) -> float:
        """Возвращает радиус взрыва снаряда."""
        return self._aoe


class LogarithmTower(Tower):
    """Логарифм — высокий урон, медленная перезарядка."""

    def __init__(self, slot_x: float, slot_y: float) -> None:
        """Инициализирует башню «Логарифм»."""
        super().__init__("logarithm", slot_x, slot_y)


# Фабрика башен по типу
TOWER_CLASSES: dict[str, type] = {
    "calculator": CalculatorTower,
    "protractor": ProtractorTower,
    "compass": CompassTower,
    "logarithm": LogarithmTower,
}


def create_tower(tower_type: str, slot_x: float, slot_y: float) -> Tower:
    """Создаёт башню нужного типа.

    Args:
        tower_type: Тип башни.
        slot_x: X-координата слота.
        slot_y: Y-координата слота.

    Returns:
        Экземпляр подкласса Tower.
    """
    cls = TOWER_CLASSES.get(tower_type, CalculatorTower)
    return cls(slot_x, slot_y)
