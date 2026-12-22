def register_blueprints(app):
    from . import (auth_controller, coach_controller, dashboard_controller, food_controller,
                   goal_controller, history_controller, meal_controller, profile_controller,
                   reminder_controller, report_controller, routine_controller, weight_controller,
                   workout_controller)

    for module in (auth_controller, dashboard_controller, profile_controller, goal_controller,
                   weight_controller, workout_controller, history_controller, meal_controller,
                   food_controller, report_controller, routine_controller, reminder_controller,
                   coach_controller):
        app.register_blueprint(module.bp)
