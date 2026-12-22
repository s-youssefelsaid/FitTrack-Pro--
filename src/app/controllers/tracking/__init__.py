from .food_controller import bp as food_bp
from .history_controller import bp as history_bp
from .meal_controller import bp as meal_bp
from .water_controller import bp as water_bp
from .weight_controller import bp as weight_bp
from .workout_controller import bp as workout_bp

blueprints = [workout_bp, history_bp, meal_bp, food_bp, weight_bp, water_bp]
