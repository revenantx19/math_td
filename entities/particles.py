"""entities/particles.py — Система частиц для визуальных эффектов."""

import random
import math
import arcade
from constants import PARTICLE_COUNT_EXPLOSION, PARTICLE_LIFETIME


class Particle(arcade.SpriteCircle):
    """Частица для визуальных эффектов (взрывы, установка башни и т.д.)."""

    def __init__(
        self,
        x: float,
        y: float,
        color: tuple,
        radius: int = 5,
        lifetime: float = PARTICLE_LIFETIME,
    ) -> None:
        """Инициализирует частицу с позицией, цветом и временем жизни."""
        super().__init__(radius, color, soft=True)
        self.center_x = x
        self.center_y = y
        self.lifetime = lifetime
        self.age = 0.0

        # Случайная скорость в произвольном направлении
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(30, 120)
        self.change_x = math.cos(angle) * speed
        self.change_y = math.sin(angle) * speed

        # Замедление и затухание
        self.drag = 0.95
        self.initial_alpha = 255

    def update(self, delta_time: float = 1 / 60) -> None:
        """Обновляет позицию и прозрачность частицы."""
        self.age += delta_time
        progress = self.age / self.lifetime  # 0.0 → 1.0

        self.center_x += self.change_x * delta_time
        self.center_y += self.change_y * delta_time

        # Замедление
        self.change_x *= self.drag
        self.change_y *= self.drag

        # Затухание альфы
        self.alpha = max(0, int(self.initial_alpha * (1.0 - progress)))

    def is_dead(self) -> bool:
        """Возвращает True, если время жизни истекло."""
        return self.age >= self.lifetime


def create_explosion(
    x: float,
    y: float,
    color_set: list[tuple],
    sprite_list: arcade.SpriteList,
    count: int = PARTICLE_COUNT_EXPLOSION,
) -> None:
    """Создаёт взрыв из частиц в заданной точке.

    Args:
        x: Координата X центра взрыва.
        y: Координата Y центра взрыва.
        color_set: Список цветов для случайного выбора.
        sprite_list: Спрайт-лист, куда добавляются частицы.
        count: Количество создаваемых частиц.
    """
    num_particles = random.randint(count - 5, count + 5)
    for _ in range(num_particles):
        color = random.choice(color_set)
        radius = random.randint(3, 8)
        lifetime = random.uniform(0.4, 1.0)
        particle = Particle(x, y, color, radius, lifetime)
        sprite_list.append(particle)


# Наборы цветов для разных событий
EXPLOSION_COLORS = [
    (255, 80, 0),
    (255, 160, 0),
    (255, 220, 50),
    (200, 50, 50),
]

TOWER_PLACE_COLORS = [
    (50, 150, 255),
    (100, 200, 255),
    (200, 230, 255),
    (255, 255, 255),
]

CORRECT_ANSWER_COLORS = [
    (50, 205, 50),
    (100, 255, 100),
    (200, 255, 200),
    (255, 255, 100),
]

WRONG_ANSWER_COLORS = [
    (220, 50, 50),
    (255, 100, 50),
    (255, 150, 100),
]
