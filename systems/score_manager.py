import sqlite3
import datetime
from constants import (
    DB_PATH,
    SCORE_PER_KILL,
    SCORE_PER_CORRECT,
    SCORE_PER_LIFE,
)


class ScoreManager:

    def __init__(self) -> None:
        self.kills: int = 0
        self.correct_answers: int = 0
        self.total_answers: int = 0
        self.lives_remaining: int = 0
        self.start_time: float = 0.0
        self._setup_db()

    def _setup_db(self) -> None:
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    correct_answers INTEGER NOT NULL,
                    total_answers INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    player_name TEXT DEFAULT 'Игрок'
                )
            """)
            try:
                conn.execute(
                    "ALTER TABLE scores ADD COLUMN player_name TEXT DEFAULT 'Игрок'"
                )
            except sqlite3.OperationalError:
                pass
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка инициализации БД: {e}")

    def calculate_score(self) -> int:
        return (
            self.kills * SCORE_PER_KILL
            + self.correct_answers * SCORE_PER_CORRECT
            + self.lives_remaining * SCORE_PER_LIFE
        )

    def save_score(self, level: int, player_name: str = "Игрок") -> int:
        score = self.calculate_score()
        date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                "INSERT INTO scores "
                "(level, score, correct_answers, total_answers, date, player_name) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (level, score, self.correct_answers, self.total_answers,
                 date_str, player_name),
            )
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка записи результата: {e}")
        return score

    def is_top_score(self, score: int, limit: int = 10) -> bool:
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute(
                "SELECT COUNT(*) FROM scores WHERE score > ?", (score,)
            )
            count = cursor.fetchone()[0]
            conn.close()
            return count < limit
        except sqlite3.Error:
            return True

    def get_top_scores(self, limit: int = 10) -> list[dict]:
        results = []
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.execute(
                "SELECT level, score, correct_answers, total_answers, date, player_name "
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
                    "player_name": row[5] or "Игрок",
                })
            conn.close()
        except sqlite3.Error as e:
            print(f"[ScoreManager] Ошибка чтения рекордов: {e}")
        return results

    def get_stats(self) -> dict:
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
