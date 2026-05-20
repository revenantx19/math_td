SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
SCREEN_TITLE = "MathTD — Защита разума"
FPS = 60

HUD_TOP_HEIGHT = 60
HUD_BOTTOM_HEIGHT = 75

TILE_SIZE = 64

STARTING_LIVES = 10
STARTING_MONEY = 100

TOWER_STATS = {
    "calculator": {
        "cost": 30,
        "damage": 8,
        "range": 150,
        "fire_rate": 0.8,
        "name": "Калькулятор",
        "color": (70, 130, 180),
        "symbol": "÷",
    },
    "protractor": {
        "cost": 40,
        "damage": 4,
        "range": 130,
        "fire_rate": 1.0,
        "name": "Транспортир",
        "slow_factor": 0.5,
        "color": (60, 179, 113),
        "symbol": "∠",
    },
    "compass": {
        "cost": 55,
        "damage": 12,
        "range": 110,
        "fire_rate": 1.5,
        "name": "Циркуль",
        "aoe_radius": 55,
        "color": (218, 165, 32),
        "symbol": "⊙",
    },
    "logarithm": {
        "cost": 75,
        "damage": 30,
        "range": 190,
        "fire_rate": 2.5,
        "name": "Логарифм",
        "color": (148, 0, 211),
        "symbol": "ln",
    },
}

UPGRADE_MULTIPLIER = 1.5
UPGRADE_COST_MULTIPLIER = 1.8

ENEMY_STATS = {
    "bug": {
        "hp": 60,
        "speed": 55,
        "reward": 10,
        "name": "Баг",
        "color": (220, 50, 50),
    },
    "glitch": {
        "hp": 35,
        "speed": 110,
        "reward": 12,
        "name": "Глитч",
        "color": (255, 165, 0),
    },
    "virus": {
        "hp": 180,
        "speed": 35,
        "reward": 20,
        "name": "Вирус",
        "color": (128, 0, 128),
    },
    "boss": {
        "hp": 600,
        "speed": 28,
        "reward": 70,
        "name": "Босс",
        "color": (139, 0, 0),
    },
}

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

PARTICLE_COUNT_EXPLOSION = 20
PARTICLE_LIFETIME = 0.8

CAMERA_SCROLL_SPEED = 8.0

MAP_TILE_SCALING = 1.0

PROJECTILE_SPEED = 400

SLOW_DURATION = 2.0

WAVE_PAUSE_DURATION = 5.0

SELL_REFUND = 0.5

QUIZ_TIME_LIMIT = 15.0

LEVEL_DIFFICULTY = {1: "easy", 2: "medium", 3: "hard"}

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

TOWER_SLOT_RADIUS = 28

SCORE_PER_KILL = 10
SCORE_PER_CORRECT = 5
SCORE_PER_LIFE = 20

DB_PATH = "data/scores.db"
QUESTIONS_PATH = "data/questions.json"

TOWER_SPRITES = {
    "calculator": "assets/sprites/towers/tower_calculator.png",
    "protractor": "assets/sprites/towers/tower_protractor.png",
    "compass":    "assets/sprites/towers/tower_compass.png",
    "logarithm":  "assets/sprites/towers/tower_logarithm.png",
}

ENEMY_SPRITES = {
    "bug":    "assets/sprites/enemies/enemy_bug.png",
    "glitch": "assets/sprites/enemies/enemy_glitch.png",
    "virus":  "assets/sprites/enemies/enemy_virus.png",
    "boss":   "assets/sprites/enemies/enemy_boss.png",
}

PROJECTILE_SPRITES = {
    "calculator": "assets/sprites/projectiles/proj_blue.png",
    "protractor": "assets/sprites/projectiles/proj_green.png",
    "compass":    "assets/sprites/projectiles/proj_gold.png",
    "logarithm":  "assets/sprites/projectiles/proj_purple.png",
}

CORE_SPRITE = "assets/sprites/core/core_knowledge.png"

TOWER_DISPLAY_SIZE = 64
ENEMY_DISPLAY_SIZE = 32
BOSS_DISPLAY_SIZE = 48
PROJECTILE_DISPLAY_SIZE = 28
CORE_DISPLAY_SIZE = 80
PANEL_ICON_SIZE = 40

DIFFICULTY_ORDER = ["easy", "medium", "hard"]
