import os
from pathlib import Path
from datetime import timedelta

BASE_DIR = str(Path(__file__).resolve().parents[2])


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


TestingConfig = TestConfig

CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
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

ROUTINE_TITLE_MIN, ROUTINE_TITLE_MAX = 3, 60
ROUTINE_DESCRIPTION_MAX = 500
ROUTINE_EXERCISES_MIN, ROUTINE_EXERCISES_MAX = 1, 30

REMINDER_TYPES = {"WORKOUT": "Workout", "MEAL": "Meal logging"}
REMINDER_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
REMINDER_MAX = 10
REMINDER_LABEL_MAX = 40
REMINDER_WINDOW_MINUTES = 60

COACH_MAX_SHOWN = 3
COACH_DISMISS_DAYS = 14
SR02_MIN_PREVIOUS = 3
SR02_DROP_RATIO = 0.5
SR03_MIN_LOGGED_DAYS = 4
SR03_CALORIE_DEVIATION = 0.20
SR03_GOAL_AGE_DAYS = 14
SR03_FREQUENCY_RATIO = 0.5
COACH_DISCLAIMER = "Suggestion from your own logs only — not medical advice."

WATER_AMOUNT_MIN, WATER_AMOUNT_MAX = 50, 5000
WATER_TARGET_MIN, WATER_TARGET_MAX = 500, 8000
WATER_QUICK_ADD = [250, 500, 750]
EXPORT_TYPES = {"workouts": "Workouts and exercises", "meals": "Meal entries", "weights": "Weight entries",
                "water": "Water intake"}
DELETE_CONFIRM_WORD = "DELETE"
