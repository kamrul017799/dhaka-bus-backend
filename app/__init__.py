"""
app/__init__.py - builds the Flask application: the "application factory".

WHY THIS FILE EXISTS
    create_app() puts every piece together, in this order:
        1. create the APIFlask app (Flask + validation + Swagger)
        2. load settings from config.py
        3. connect the extensions (database, migrations, CORS)
        4. set the error format
        5. register the blueprints (groups of URLs, one per feature)

    It is a FUNCTION (not a global app) so we can build different apps:
        create_app()            -> normal app, real PostgreSQL
        create_app(TestConfig)  -> test app, empty in-memory database

HOW IT CONNECTS
    run.py and the "flask" command call create_app().
    Every feature (health, auth, stops, buses, search...) is plugged in here.

WHAT IF WE DON'T USE IT
    With one global app, tests would use the real database, and settings
    could not change between your computer, the tests and the live server.
"""



from apiflask import APIFlask

from app.errors import register_error_handlers
from app.extensions import cors, db, mail, migrate
from config import Config


def create_app(config_class: type[Config] = Config) -> APIFlask:
    """Create and configure the app. See the file header for the steps."""

    # 1. The app. APIFlask = Flask + request validation + Swagger UI at /docs.
    app = APIFlask(__name__, title="Dhaka Bus Route Finder API", version="0.1.0", docs_path="/docs")

    # 2. Settings: copies every UPPERCASE value of the Config class into app.config.
    app.config.from_object(config_class)
    _check_required_settings(app)

    # 3. Extensions: connect the tools created in app/extensions.py to this app.
    db.init_app(app)  # database (reads SQLALCHEMY_DATABASE_URI)
    from app import models  # noqa: F401  - loads the 7 tables so Flask-Migrate can see them
    migrate.init_app(app, db)  # "flask db ..." commands
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})  # only our frontend



    mail.init_app(app)  # emails (reads MAIL_* settings)

    # 4. Errors: every error becomes {"error", "message", "detail"}.
    register_error_handlers(app)

    # 5. Blueprints (features). More are added day by day.
    from app.auth.routes import bp as auth_bp
    from app.buses.routes import bp as buses_bp
    from app.health.routes import bp as health_bp
    from app.search.routes import bp as search_bp
    from app.stops.routes import bp as stops_bp
    from app.favorites.routes import bp as favorites_bp
    from app.reports.routes import bp as reports_bp
    from app.stats.routes import bp as stats_bp


    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(stops_bp)
    app.register_blueprint(buses_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(stats_bp)
    # 6. Terminal commands (app/cli.py): "flask seed" loads the data, "flask map" draws it.
    from app.cli import create_admin_command, map_command, seed_command, try_search_command

    app.cli.add_command(seed_command)
    app.cli.add_command(map_command)
    app.cli.add_command(create_admin_command)
    app.cli.add_command(try_search_command)
    return app

def _check_required_settings(app: APIFlask) -> None:
    """Stop at start-up with a clear message if .env is missing a value.

    WHY: without this, a missing DATABASE_URL causes a confusing error much
    later, at the first database query. Failing early saves debugging time.
    """
    missing = [name for name in ("SQLALCHEMY_DATABASE_URI", "SECRET_KEY") if not app.config.get(name)]
    if missing:
        names = ", ".join("DATABASE_URL" if n == "SQLALCHEMY_DATABASE_URI" else n for n in missing)
        raise RuntimeError(f"Missing setting(s) in .env: {names}. Copy .env.example to .env and fill it in.")