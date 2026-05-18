# constants.py — Все константы игры MathTD

# Экран
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
SCREEN_TITLE = "MathTD — Защита разума"
FPS = 60

# Тайлы
TILE_SIZE = 64
TILE_SCALING = 1.0

# Игрок
STARTING_LIVES = 20
STARTING_MONEY = 100

# Башни (стоимость, урон, радиус, скорострельность в секундах)
TOWER_STATS = {
    "calculator": {
        "cost": 25,
        "damage": 10,
        "range": 150,
        "fire_rate": 0.8,
        "name": "Калькулятор",
        "color": (70, 130, 180),
        "symbol": "÷",
    },
    "protractor": {
        "cost": 35,
        "damage": 5,
        "range": 120,
        "fire_rate": 1.2,
        "name": "Транспортир",
        "slow_factor": 0.5,
        "color": (60, 179, 113),
        "symbol": "∠",
    },
    "compass": {
        "cost": 50,
        "damage": 15,
        "range": 100,
        "fire_rate": 1.5,
        "name": "Циркуль",
        "aoe_radius": 60,
        "color": (218, 165, 32),
        "symbol": "⊙",
    },
    "logarithm": {
        "cost": 70,
        "damage": 40,
        "range": 200,
        "fire_rate": 3.0,
        "name": "Логарифм",
        "color": (148, 0, 211),
        "symbol": "ln",
    },
}

# Улучшения
UPGRADE_MULTIPLIER = 1.5
UPGRADE_COST_MULTIPLIER = 1.8

# Враги (HP, скорость в пикселях/сек, награда за убийство)
ENEMY_STATS = {
    "bug": {
        "hp": 50,
        "speed": 60,
        "reward": 10,
        "name": "Баг",
        "color": (220, 50, 50),
    },
    "glitch": {
        "hp": 30,
        "speed": 120,
        "reward": 15,
        "name": "Глитч",
        "color": (255, 165, 0),
    },
    "virus": {
        "hp": 150,
        "speed": 35,
        "reward": 25,
        "name": "Вирус",
        "color": (128, 0, 128),
    },
    "boss": {
        "hp": 500,
        "speed": 30,
        "reward": 100,
        "name": "Босс",
        "color": (139, 0, 0),
    },
}

# Волны для каждого уровня
WAVES = {
    1: [
        {"enemies": [("bug", 8)], "delay": 1.0},
        {"enemies": [("bug", 5), ("glitch", 3)], "delay": 0.8},
        {"enemies": [("bug", 5), ("glitch", 5), ("virus", 1)], "delay": 0.7},
        {"enemies": [("boss", 1)], "delay": 0.0},
    ],
    2: [
        {"enemies": [("bug", 10), ("glitch", 5)], "delay": 0.8},
        {"enemies": [("glitch", 8), ("virus", 3)], "delay": 0.7},
        {"enemies": [("virus", 5), ("glitch", 5)], "delay": 0.6},
        {"enemies": [("bug", 10), ("virus", 3), ("glitch", 5)], "delay": 0.5},
        {"enemies": [("boss", 1), ("virus", 2)], "delay": 0.5},
    ],
    3: [
        {"enemies": [("glitch", 15)], "delay": 0.5},
        {"enemies": [("virus", 8), ("glitch", 5)], "delay": 0.6},
        {"enemies": [("virus", 5), ("bug", 10), ("glitch", 10)], "delay": 0.4},
        {"enemies": [("boss", 2), ("virus", 5)], "delay": 0.5},
        {"enemies": [("boss", 3)], "delay": 0.3},
    ],
}

# Частицы
PARTICLE_COUNT_EXPLOSION = 20
PARTICLE_LIFETIME = 0.8

# Камера
CAMERA_SPEED = 5.0
CAMERA_SCROLL_SPEED = 8.0

# Снаряды
PROJECTILE_SPEED = 400

# Слой замедления
SLOW_DURATION = 2.0

# Интервал между волнами (секунды)
WAVE_PAUSE_DURATION = 5.0

# Возврат денег при продаже башни
SELL_REFUND = 0.5

# Таймер ответа на вопрос
QUIZ_TIME_LIMIT = 15.0

# Сложность вопросов по уровням
LEVEL_DIFFICULTY = {1: "easy", 2: "medium", 3: "hard"}

# Цвета для UI
COLOR_LIVES = (220, 50, 50)
COLOR_MONEY = (255, 215, 0)
COLOR_HUD_BG = (20, 20, 40, 200)
COLOR_SLOT = (100, 100, 100, 180)
COLOR_SLOT_HOVER = (150, 150, 200, 200)
COLOR_CORRECT = (50, 205, 50)
COLOR_WRONG = (220, 50, 50)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_DARK_BG = (15, 15, 30)

# Размер слота башни
TOWER_SLOT_RADIUS = 28

# Формула очков
SCORE_PER_KILL = 10
SCORE_PER_CORRECT = 5
SCORE_PER_LIFE = 20

# Пути к файлам данных
DB_PATH = "data/scores.db"
QUESTIONS_PATH = "data/questions.json"

# Размеры карт (в тайлах)
MAP_SIZES = {
    1: (22, 14),
    2: (26, 16),
    3: (30, 18),
}

# Слой сложности для улучшений
DIFFICULTY_ORDER = ["easy", "medium", "hard"]
