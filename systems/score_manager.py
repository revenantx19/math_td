"""systems/score_manager.py — Подсчёт очков и сохранение рекордов в SQLite."""

import sqlite3
import datetime
from constants import (
    DB_PATH,
    SCORE_PER_KILL,
    SCORE_PER_CORRECT,
    SCORE_PER_LIFE,
)


class ScoreManager:
    """Управляет подсчётом очков и хранением результатов в базе данных."""

    def __init__(self) -> None:
        """Инициализирует менеджер и создаёт таблицу, если она не существует."""
        self.kills: int = 0
        self.correct_answers: int = 0
        self.total_answers: int = 0
        self.lives_remaining: int = 0
        self.start_time: float = 0.0
        self._setup_db()

    def _setup_db(self) -> None:
        """Создаёт файл БД и таблицу scores, если ещё нет."""
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    correct_answers INTEGER NOT NULL,
                    total_answers INTEGER NOT NULL,
                    date TEXT NOT NULL
                )
            """)
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка инициализации БД: {e}")

    def calculate_score(self) -> int:
        """Вычисляет итоговые очки по формуле из ТЗ.

        Returns:
            Итоговое количество очков.
        """
        return (
            self.kills * SCORE_PER_KILL
            + self.correct_answers * SCORE_PER_CORRECT
            + self.lives_remaining * SCORE_PER_LIFE
        )

    def save_score(self, level: int) -> int:
        """Сохраняет результат в базу данных.

        Args:
            level: Номер пройденного уровня.

        Returns:
            Итоговые очки.
        """
        score = self.calculate_score()
        date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO scores (level, score, correct_answers, total_answers, date) "
                "VALUES (?, ?, ?, ?, ?)",
                (level, score, self.correct_answers, self.total_answers, date_str),
            )
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка записи результата: {e}")
        return score

    def get_top_scores(self, limit: int = 10) -> list[dict]:
        """Возвращает топ результатов из базы данных.

        Args:
            limit: Максимальное количество записей.

        Returns:
            Список словарей с полями: level, score, correct_answers, total_answers, date.
        """
        results = []
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute(
                "SELECT level, score, correct_answers, total_answers, date "
                "FROM scores ORDER BY score DESC LIMIT ?",
                (limit,),
            )
            for row in cursor:
                results.append({
                    "level": row[0],
                    "score": row[1],
                    "correct_answers": row[2],
                    "total_answers": row[3],
                    "date": row[4],
                })
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка чтения рекордов: {e}")
        return results

    def get_stats(self) -> dict:
        """Возвращает общую статистику по всем играм.

        Returns:
            Словарь с ключами: total_games, best_score, avg_accuracy.
        """
        stats = {"total_games": 0, "best_score": 0, "avg_accuracy": 0.0}
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute(
                "SELECT COUNT(*), MAX(score), "
                "SUM(correct_answers), SUM(total_answers) FROM scores"
            )
            row = cursor.fetchone()
            if row and row[0]:
                stats["total_games"] = row[0]
                stats["best_score"] = row[1] or 0
                total_q = row[3] or 0
                stats["avg_accuracy"] = (
                    row[2] / total_q * 100.0 if total_q > 0 else 0.0
                )
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка получения статистики: {e}")
        return stats
