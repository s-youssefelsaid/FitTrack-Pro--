def register_blueprints(app):
    from . import auth_controller, dashboard_controller, profile_controller, goal_controller, weight_controller

    for module in (auth_controller, dashboard_controller, profile_controller, goal_controller, weight_controller,):
        app.register_blueprint(module.bp)
