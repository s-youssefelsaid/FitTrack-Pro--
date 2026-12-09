from datetime import date

from .. import config as c
from ..models import Food, MealEntry, User
from ..repositories.food_repository import FoodRepository
from ..repositories.goal_repository import GoalRepository
from ..repositories.meal_repository import MealRepository
from .errors import ConflictError, NotFoundError, ValidationError
from .validator import InputValidator


class NutritionService:
    @staticmethod
    def foods_for(user: User):
        return FoodRepository.visible_to(user.user_id)

    @staticmethod
    def custom_foods(user: User):
        return FoodRepository.custom_for(user.user_id)

    @staticmethod
    def _validate_food(form):
        v = InputValidator()
        name = v.text("food_name", form.get("food_name"), max_len=c.FOOD_NAME_MAX, label="Name")
        serving = v.text("serving_description", form.get("serving_description"), max_len=60,
                         label="Serving description")
        cal = v.number("calories_per_serving", form.get("calories_per_serving"),
                       lo=c.FOOD_CAL_MIN, hi=c.FOOD_CAL_MAX, label="Calories per serving")
        macros = {k: v.number(k, form.get(k), lo=c.MACRO_MIN, hi=c.MACRO_MAX, required=False,
                              label=label)
                  for k, label in (("protein_g", "Protein (g)"), ("carbs_g", "Carbohydrate (g)"),
                                   ("fat_g", "Fat (g)"))}
        if not v.ok:
            raise ValidationError(v.errors)
        return name, serving, cal, macros

    @classmethod
    def add_custom_food(cls, user: User, form) -> Food:
        name, serving, cal, macros = cls._validate_food(form)
        if FoodRepository.custom_name_exists(user.user_id, name) and form.get("confirm_duplicate") != "1":
            raise ConflictError(f"You already have a custom food called '{name}'. Save anyway?")
        return FoodRepository.add(Food(food_name=name, serving_description=serving,
                                       calories_per_serving=cal, source="CUSTOM",
                                       owner_user_id=user.user_id, **macros))

    @staticmethod
    def get_custom(user: User, food_id: int) -> Food:
        food = FoodRepository.get_owned_custom(food_id, user.user_id)
        if food is None:
            raise NotFoundError("Food not found.")
        return food

    @classmethod
    def update_custom_food(cls, user: User, food_id: int, form) -> Food:
        food = cls.get_custom(user, food_id)
        name, serving, cal, macros = cls._validate_food(form)
        if (FoodRepository.custom_name_exists(user.user_id, name, exclude_id=food.food_id)
                and form.get("confirm_duplicate") != "1"):
            raise ConflictError(f"You already have a custom food called '{name}'. Save anyway?")
        food.food_name, food.serving_description, food.calories_per_serving = name, serving, cal
        food.protein_g, food.carbs_g, food.fat_g = macros["protein_g"], macros["carbs_g"], macros["fat_g"]
        FoodRepository.save()
        return food

    @staticmethod
    def _validate_entry(user, form):
        v = InputValidator()
        day = v.date_value("meal_date", form.get("meal_date"), label="Date")
        meal_type = v.choice("meal_type", form.get("meal_type"), c.MEAL_TYPES, label="Meal type")
        qty = v.number("serving_quantity", form.get("serving_quantity"), lo=c.QUANTITY_MIN,
                       hi=c.QUANTITY_MAX, decimals=2, label="Quantity (servings)")
        notes = v.text("notes", form.get("notes"), required=False, max_len=200, label="Notes")
        food = None
        raw_food = (form.get("food_id") or "").strip()
        if not raw_food:
            v.fail("food_id", "Choose a food (or add a custom food).")
        else:
            try:
                food = FoodRepository.get_visible(int(raw_food), user.user_id)
            except ValueError:
                food = None
            if food is None:
                v.fail("food_id", "Food not found. You can add it as a custom food.")
        if not v.ok:
            raise ValidationError(v.errors)
        return day, meal_type, qty, notes, food

    @classmethod
    def log_meal(cls, user: User, form) -> MealEntry:
        day, meal_type, qty, notes, food = cls._validate_entry(user, form)
        entry = MealEntry(user_id=user.user_id, food_id=food.food_id, meal_date=day,
                          meal_type=meal_type, serving_quantity=qty, notes=notes)
        entry.apply_snapshot(food)
        return MealRepository.add(entry)

    @staticmethod
    def get_entry(user: User, entry_id: int) -> MealEntry:
        e = MealRepository.get_owned(entry_id, user.user_id)
        if e is None:
            raise NotFoundError("Meal entry not found.")
        return e

    @classmethod
    def update_meal(cls, user: User, entry_id: int, form) -> MealEntry:
        entry = cls.get_entry(user, entry_id)
        day, meal_type, qty, notes, food = cls._validate_entry(user, form)
        entry.meal_date, entry.meal_type, entry.serving_quantity, entry.notes = day, meal_type, qty, notes
        entry.food_id = food.food_id
        entry.apply_snapshot(food)
        MealRepository.save()
        return entry

    @classmethod
    def delete_meal(cls, user: User, entry_id: int) -> None:
        MealRepository.delete(cls.get_entry(user, entry_id))

    @staticmethod
    def summarize(entries) -> dict:
        n = len(entries)
        total_kcal = round(sum(float(e.estimated_calories) for e in entries), 1)
        macros = {}
        for key in ("protein", "carbs", "fat"):
            vals = [float(getattr(e, f"estimated_{key}")) for e in entries
                    if getattr(e, f"estimated_{key}") is not None]
            macros[key] = {"value": round(sum(vals), 1) if vals else None,
                           "known": len(vals), "of": n, "complete": len(vals) == n}
        return {"count": n, "calories": total_kcal, "macros": macros}

    @classmethod
    def day_summary(cls, user: User, day: date | None = None) -> dict:
        day = day or date.today()
        entries = MealRepository.for_day(user.user_id, day)
        summary = cls.summarize(entries)
        summary["day"] = day
        summary["entries"] = entries
        goal = GoalRepository.find_active_of_type(user.user_id, "CALORIES")
        summary["goal"] = None
        if goal and entries:
            target = float(goal.target_value)
            diff = round(summary["calories"] - target, 1)
            summary["goal"] = {"title": goal.title, "target": target,
                               "remaining": max(0.0, -diff), "over": max(0.0, diff),
                               "pct": round(summary["calories"] / target * 100, 1)}
        elif goal:
            summary["goal"] = {"title": goal.title, "target": float(goal.target_value),
                               "remaining": float(goal.target_value), "over": 0.0, "pct": 0.0}
        return summary
