"""systems/wave_manager.py — Управление волнами врагов."""

import arcade
from constants import WAVES, WAVE_PAUSE_DURATION
from entities.enemy import create_enemy, Enemy


class WaveManager:
    """Управляет спавном волн врагов и отслеживает прогресс уровня."""

    def __init__(self, level: int, path_points: list[tuple[float, float]]) -> None:
        """Инициализирует менеджер волн для заданного уровня.

        Args:
            level: Номер игрового уровня (1–3).
            path_points: Маршрут движения врагов.
        """
        self.level = level
        self.path_points = path_points
        self.waves = WAVES.get(level, WAVES[1])
        self.total_waves = len(self.waves)

        self.current_wave_index: int = 0
        self.enemy_queue: list[str] = []  # Очередь врагов для спавна
        self.spawn_timer: float = 0.0
        self.spawn_delay: float = 1.0
        self.wave_active: bool = False
        self.between_waves: bool = True
        self.pause_timer: float = 0.0

        # Ссылки, устанавливаются извне
        self.enemy_list: arcade.SpriteList | None = None
        self.game_view = None

    def start_wave(self) -> bool:
        """Запускает следующую волну.

        Returns:
            True, если волна успешно запущена; False — если все волны завершены.
        """
        if self.current_wave_index >= self.total_waves:
            return False

        wave_data = self.waves[self.current_wave_index]
        # Формируем очередь врагов из состава волны
        self.enemy_queue = []
        for enemy_type, count in wave_data["enemies"]:
            self.enemy_queue.extend([enemy_type] * count)

        self.spawn_delay = wave_data.get("delay", 1.0)
        self.spawn_timer = 0.0
        self.wave_active = True
        self.between_waves = False
        return True

    def update(self, delta_time: float) -> None:
        """Обновляет состояние менеджера волн: спавн и паузы между волнами."""
        if self.between_waves:
            self.pause_timer -= delta_time
            return

        if not self.wave_active:
            return

        if not self.enemy_queue:
            return

        self.spawn_timer -= delta_time
        if self.spawn_timer <= 0:
            self._spawn_next_enemy()
            if self.enemy_queue:
                self.spawn_timer = self.spawn_delay
            else:
                self.spawn_timer = 0.0

    def _spawn_next_enemy(self) -> None:
        """Создаёт следующего врага из очереди и добавляет в список."""
        if not self.enemy_queue or self.enemy_list is None:
            return

        enemy_type = self.enemy_queue.pop(0)
        enemy = create_enemy(enemy_type, list(self.path_points))
        enemy.game_view = self.game_view
        enemy.particle_list = getattr(self.game_view, "particle_list", None)
        self.enemy_list.append(enemy)

    def notify_wave_complete(self) -> None:
        """Вызывается из GameView, когда все враги волны уничтожены."""
        if not self.wave_active:
            return
        self.wave_active = False
        self.current_wave_index += 1
        if self.current_wave_index < self.total_waves:
            self.between_waves = True
            self.pause_timer = WAVE_PAUSE_DURATION
        # Если все волны пройдены — GameView проверит is_level_complete()

    def is_wave_spawning_done(self) -> bool:
        """True, когда все враги волны уже заспавнены (очередь пуста)."""
        return len(self.enemy_queue) == 0

    def is_level_complete(self) -> bool:
        """True, когда все волны пройдены и враги закончились."""
        return self.current_wave_index >= self.total_waves and not self.wave_active

    def get_pause_countdown(self) -> int:
        """Возвращает оставшиеся секунды паузы между волнами."""
        return max(0, int(self.pause_timer) + 1)

    def get_wave_display(self) -> str:
        """Текст для отображения текущей волны в HUD."""
        if self.is_level_complete():
            return "Все волны пройдены!"
        wave_num = min(self.current_wave_index + 1, self.total_waves)
        return f"Волна {wave_num}/{self.total_waves}"

    def can_start_wave(self) -> bool:
        """True, если можно начать следующую волну."""
        return (
            not self.wave_active
            and self.current_wave_index < self.total_waves
            and not self.between_waves
        )
