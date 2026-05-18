"""systems/quiz_manager.py — Загрузка вопросов из JSON и проверка ответов."""

import json
import random
from constants import QUESTIONS_PATH, LEVEL_DIFFICULTY, DIFFICULTY_ORDER


class Question:
    """Хранит данные об одном вопросе."""

    def __init__(self, data: dict) -> None:
        """Инициализирует вопрос из словаря данных JSON.

        Args:
            data: Словарь с полями id, difficulty, text, options, correct.
        """
        self.id: int = data["id"]
        self.difficulty: str = data["difficulty"]
        self.text: str = data["text"]
        self.options: list[str] = data["options"]
        self.correct: int = data["correct"]


class QuizManager:
    """Управляет банком вопросов: выбор, проверка ответов, статистика."""

    def __init__(self) -> None:
        """Загружает вопросы из JSON-файла и инициализирует статистику."""
        self._questions: dict[str, list[Question]] = {
            "easy": [],
            "medium": [],
            "hard": [],
        }
        self._used_ids: set[int] = set()
        self.total_answers: int = 0
        self.correct_answers: int = 0
        self._load_questions()

    def _load_questions(self) -> None:
        """Читает questions.json и группирует вопросы по сложности."""
        try:
            with open(QUESTIONS_PATH, encoding="utf-8") as f:
                data = json.load(f)
            for q_data in data.get("questions", []):
                q = Question(q_data)
                if q.difficulty in self._questions:
                    self._questions[q.difficulty].append(q)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"[QuizManager] Ошибка загрузки вопросов: {e}")
            self._load_fallback_questions()

    def _load_fallback_questions(self) -> None:
        """Загружает минимальный набор вопросов, если файл недоступен."""
        fallback = [
            {"id": 1001, "difficulty": "easy", "text": "2 + 2 = ?",
             "options": ["3", "4", "5", "6"], "correct": 1},
            {"id": 1002, "difficulty": "medium", "text": "√25 = ?",
             "options": ["3", "4", "5", "6"], "correct": 2},
            {"id": 1003, "difficulty": "hard", "text": "2³ = ?",
             "options": ["4", "6", "8", "16"], "correct": 2},
        ]
        for q_data in fallback:
            q = Question(q_data)
            self._questions[q.difficulty].append(q)

    def get_question(self, difficulty: str) -> Question | None:
        """Возвращает случайный вопрос заданной сложности (без повторений).

        Args:
            difficulty: «easy», «medium» или «hard».

        Returns:
            Объект Question или None, если вопросы закончились.
        """
        pool = [
            q for q in self._questions.get(difficulty, [])
            if q.id not in self._used_ids
        ]
        if not pool:
            # Сбрасываем использованные вопросы данной сложности
            self._used_ids -= {q.id for q in self._questions.get(difficulty, [])}
            pool = list(self._questions.get(difficulty, []))

        if not pool:
            return None

        chosen = random.choice(pool)
        self._used_ids.add(chosen.id)
        return chosen

    def get_question_for_level(self, level: int, upgrade: bool = False) -> Question | None:
        """Возвращает вопрос по уровню игры.

        Args:
            level: Номер уровня (1–3).
            upgrade: Если True, сложность повышается на 1 уровень.

        Returns:
            Объект Question.
        """
        base_diff = LEVEL_DIFFICULTY.get(level, "easy")
        if upgrade:
            idx = min(DIFFICULTY_ORDER.index(base_diff) + 1, len(DIFFICULTY_ORDER) - 1)
            base_diff = DIFFICULTY_ORDER[idx]
        return self.get_question(base_diff)

    def check_answer(self, question: Question, answer_index: int) -> bool:
        """Проверяет ответ и обновляет статистику.

        Args:
            question: Вопрос, на который дан ответ.
            answer_index: Индекс выбранного варианта (0–3).

        Returns:
            True, если ответ верный.
        """
        self.total_answers += 1
        if answer_index == question.correct:
            self.correct_answers += 1
            return True
        return False

    def get_accuracy(self) -> float:
        """Возвращает процент правильных ответов (0.0–100.0)."""
        if self.total_answers == 0:
            return 0.0
        return self.correct_answers / self.total_answers * 100.0
