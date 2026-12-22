from .. import config as c
from ..models import FitnessGoal, User
from ..repositories.goal_repository import GoalRepository
from .errors import ConflictError, NotFoundError, ValidationError
from .validator import InputValidator


class GoalService:
    @staticmethod
    def _validate(form: dict, goal_type: str, v: InputValidator):
        spec = c.GOAL_TYPES[goal_type]
        title = v.text("title", form.get("title"), max_len=c.GOAL_TITLE_MAX, label="Title")
        decimals = 1 if goal_type == "WEIGHT" else 0
        target = v.number("target_value", form.get("target_value"), lo=spec["min"], hi=spec["max"],
                          decimals=decimals, integer=decimals == 0, label="Target")
        start = v.date_value("start_date", form.get("start_date"), allow_future=True,
                             label="Start date")
        end = v.date_value("end_date", form.get("end_date"), required=False, allow_future=True,
                           label="End date")
        if start and end and end < start:
            v.fail("end_date", "End date cannot be before the start date.")
        return title, target, start, end

    @classmethod
    def create_goal(cls, user: User, form: dict) -> FitnessGoal:
        v = InputValidator()
        goal_type = v.choice("goal_type", form.get("goal_type"), list(c.GOAL_TYPES),
                             label="Goal type")
        if goal_type is None:
            raise ValidationError(v.errors)
        title, target, start, end = cls._validate(form, goal_type, v)
        if not v.ok:
            raise ValidationError(v.errors)
        existing = GoalRepository.find_active_of_type(user.user_id, goal_type)
        if existing:
            raise ConflictError(
                f"You already have an active {c.GOAL_TYPES[goal_type]['label'].lower()} goal "
                f"('{existing.title}'). Edit or deactivate it first.")
        goal = FitnessGoal(user_id=user.user_id, goal_type=goal_type, title=title,
                           target_value=target, unit=c.GOAL_TYPES[goal_type]["unit"],
                           start_date=start, end_date=end, status="ACTIVE")
        return GoalRepository.add(goal)

    @staticmethod
    def get_owned(user: User, goal_id: int) -> FitnessGoal:
        goal = GoalRepository.get_owned(goal_id, user.user_id)
        if goal is None:
            raise NotFoundError("Goal not found.")
        return goal

    @staticmethod
    def list_goals(user: User):
        return GoalRepository.list_for_user(user.user_id)

    @classmethod
    def update_goal(cls, user: User, goal_id: int, form: dict) -> FitnessGoal:
        goal = cls.get_owned(user, goal_id)
        v = InputValidator()
        title, target, start, end = cls._validate(form, goal.goal_type, v)
        if not v.ok:
            raise ValidationError(v.errors)
        goal.title, goal.target_value, goal.start_date, goal.end_date = title, target, start, end
        GoalRepository.save()
        return goal

    @classmethod
    def set_active(cls, user: User, goal_id: int, active: bool) -> FitnessGoal:
        goal = cls.get_owned(user, goal_id)
        if active and not goal.is_active:
            clash = GoalRepository.find_active_of_type(user.user_id, goal.goal_type,
                                                       exclude_goal_id=goal.goal_id)
            if clash:
                raise ConflictError("Another active goal of this type exists "
                                    f"('{clash.title}'). Deactivate it first.")
        goal.status = "ACTIVE" if active else "INACTIVE"
        GoalRepository.save()
        return goal
