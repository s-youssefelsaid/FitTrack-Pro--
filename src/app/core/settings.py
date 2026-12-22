import json
import os
import threading

from .. import config as c


class RuleSettings:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._load()
                    cls._instance = instance
        return cls._instance

    def _load(self):
        self.met_values = dict(c.MET_VALUES)
        overrides = os.environ.get("FITTRACK_MET_OVERRIDES")
        if overrides:
            self.met_values.update({k: float(v) for k, v in json.loads(overrides).items()})
        self.reminder_window_minutes = c.REMINDER_WINDOW_MINUTES
        self.coach_max_shown = c.COACH_MAX_SHOWN
        self.coach_dismiss_days = c.COACH_DISMISS_DAYS
        self.sr02_min_previous = c.SR02_MIN_PREVIOUS
        self.sr02_drop_ratio = c.SR02_DROP_RATIO
        self.sr03_min_logged_days = c.SR03_MIN_LOGGED_DAYS
        self.sr03_calorie_deviation = c.SR03_CALORIE_DEVIATION
        self.sr03_goal_age_days = c.SR03_GOAL_AGE_DAYS
        self.sr03_frequency_ratio = c.SR03_FREQUENCY_RATIO

    def met_for(self, activity: str):
        return self.met_values.get(activity)

    @classmethod
    def reset(cls):
        with cls._lock:
            cls._instance = None


def settings() -> RuleSettings:
    return RuleSettings()
