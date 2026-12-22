import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "fittrack.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_REFRESH_EACH_REQUEST = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True

    WTF_CSRF_ENABLED = True


class DevelopmentConfig(Config):
    DEBUG = True


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test"


class ProductionConfig(Config):
    DEBUG = False


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestConfig,
    "production": ProductionConfig,
}


MAX_FAILED_LOGINS = 5
FAILED_LOGIN_WINDOW = timedelta(minutes=15)
LOCKOUT_DURATION = timedelta(minutes=15)

NAME_MIN, NAME_MAX = 2, 60
PASSWORD_MIN = 8
HEIGHT_MIN, HEIGHT_MAX = 50, 250

ROUTINE_CATEGORIES = ["Strength", "Cardio", "Flexibility", "HIIT", "Mixed", "Other"]

GOAL_TYPES = {
    "CALORIES": {"label": "Daily calorie target", "unit": "kcal", "min": 500, "max": 10000},
    "FREQUENCY": {"label": "Weekly workout frequency", "unit": "sessions", "min": 1, "max": 21},
    "DURATION": {"label": "Weekly workout duration", "unit": "minutes", "min": 10, "max": 3000},
    "WEIGHT": {"label": "Target body weight", "unit": "kg", "min": 20, "max": 400},
}
GOAL_TITLE_MAX = 80
CALORIE_TOLERANCE = 0.10
OPEN_ENDED_CALORIE_ON_TRACK = 0.50

ACTIVITY_TYPES = ["Running", "Walking", "Cycling", "Swimming",
                  "Strength Training", "Yoga", "HIIT", "Other"]
DURATION_MIN, DURATION_MAX = 1, 600
NOTES_MAX = 500
EXERCISE_NAME_MAX = 60
SETS_MIN, SETS_MAX = 1, 20
REPS_MIN, REPS_MAX = 1, 200
RESISTANCE_MIN, RESISTANCE_MAX = 0, 1000

PAGE_SIZE = 10

MEAL_TYPES = ["Breakfast", "Lunch", "Dinner", "Snack"]
QUANTITY_MIN, QUANTITY_MAX = 0.1, 50
FOOD_NAME_MAX = 60
FOOD_CAL_MIN, FOOD_CAL_MAX = 0, 5000
MACRO_MIN, MACRO_MAX = 0, 1000

WEIGHT_MIN, WEIGHT_MAX = 20, 400

MET_VALUES = {
    "Running": 9.8,
    "Walking": 3.5,
    "Cycling": 7.5,
    "Swimming": 8.0,
    "Strength Training": 5.0,
    "Yoga": 2.5,
    "HIIT": 8.0,
}

RANGE_MAX_DAYS = 366
PERIOD_PRESETS = {
    "this_week": "This week",
    "last_7": "Last 7 days",
    "this_month": "This month",
    "last_30": "Last 30 days",
    "custom": "Custom range",
}
