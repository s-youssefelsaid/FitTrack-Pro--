DOMAINS = ("accounts", "insights", "goals", "tracking", "planning")


def register_blueprints(app):
    from importlib import import_module

    for domain in DOMAINS:
        for bp in import_module(f"{__name__}.{domain}").blueprints:
            app.register_blueprint(bp)
