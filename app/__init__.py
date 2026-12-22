import os

from flask import Flask, render_template, session

from .config import CONFIGS
from .extensions import csrf, db, login_manager


def create_app(config=None):
    if config is None:
        config = os.environ.get("FLASK_CONFIG", "development")
    config_class = CONFIGS[config] if isinstance(config, str) else config
    app = Flask(
        __name__,
        template_folder="views/templates",
        static_folder="views/static",
        instance_relative_config=True,
    )
    app.config.from_object(config_class)
    if config_class.__name__ == "ProductionConfig" and not os.environ.get("SECRET_KEY"):
        raise RuntimeError("Set the SECRET_KEY environment variable for production.")
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."
    login_manager.login_message_category = "info"
    login_manager.refresh_view = "auth.login"

    from .repositories.user_repository import UserRepository

    @login_manager.user_loader
    def load_user(user_id):
        return UserRepository.get(int(user_id))

    from .controllers import register_blueprints
    register_blueprints(app)

    @app.before_request
    def keep_session_alive():
        session.permanent = True

    @app.after_request
    def no_store(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    @app.context_processor
    def inject_constants():
        from datetime import date

        from . import config as c
        return {"cfg": c, "cfg_today": date.today().isoformat()}

    with app.app_context():
        db.create_all()
        _add_missing_columns()

    return app


def _add_missing_columns():
    from sqlalchemy import inspect, text

    columns = {c["name"] for c in inspect(db.engine).get_columns("workouts")}
    if "routine_id" not in columns:
        with db.engine.begin() as conn:
            conn.execute(text("ALTER TABLE workouts ADD COLUMN routine_id INTEGER "
                              "REFERENCES workout_routines(routine_id) ON DELETE SET NULL"))
