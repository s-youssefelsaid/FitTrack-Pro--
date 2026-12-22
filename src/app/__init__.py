import os

import click
from flask import Flask, render_template, session

from .config import BASE_DIR, CONFIGS
from .extensions import csrf, db, login_manager


def resolve_config(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_CONFIG", "development")
    if isinstance(config_name, str):
        if config_name not in CONFIGS:
            raise ValueError(f"Unknown config '{config_name}'. Use one of: {', '.join(CONFIGS)}.")
        return CONFIGS[config_name]
    return config_name


def create_app(config_name=None):
    config_class = resolve_config(config_name)
    app = Flask(__name__, template_folder="views/templates", static_folder="views/static",
                instance_path=os.path.join(BASE_DIR, "instance"), instance_relative_config=True)
    app.config.from_object(config_class)
    app.config["CONFIG_NAME"] = config_class.__name__
    if config_class.__name__ == "ProductionConfig" and not os.environ.get("SECRET_KEY"):
        raise RuntimeError("Set the SECRET_KEY environment variable for production.")
    os.makedirs(app.instance_path, exist_ok=True)

    register_extensions(app)
    from .controllers import register_blueprints
    register_blueprints(app)
    register_request_hooks(app)
    register_error_handlers(app)
    register_cli(app)

    with app.app_context():
        db.create_all()
        _add_missing_columns()
    return app


def register_extensions(app):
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


def register_request_hooks(app):
    @app.before_request
    def keep_session_alive():
        session.permanent = True

    @app.after_request
    def no_store(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.context_processor
    def inject_constants():
        from datetime import date

        from . import config as c
        return {"cfg": c, "cfg_today": date.today().isoformat()}


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404


def register_cli(app):
    @app.cli.command("seed")
    @click.option("--reset", is_flag=True, help="Drop all tables first.")
    def seed_command(reset):
        from database.seed import seed_all
        seed_all(reset=reset)
        click.echo("Seed complete.")


def _add_missing_columns():
    from sqlalchemy import inspect, text

    missing = {
        ("workouts", "routine_id"): "INTEGER REFERENCES workout_routines(routine_id) ON DELETE SET NULL",
        ("users", "water_target_ml"): "INTEGER",
    }
    for (table, column), ddl in missing.items():
        if column not in {c["name"] for c in inspect(db.engine).get_columns(table)}:
            with db.engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
