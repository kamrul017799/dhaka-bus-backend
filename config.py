"""
config.py - ALL settings for the app, in one place.

WHY THIS FILE EXISTS
    An app needs settings: where the database is, the secret key for login
    tokens, the bus fare rate, which websites may call the API...
    Some of them are secrets (passwords!), so they must NOT be written in the
    code that goes to GitHub. They live in the .env file on your computer,
    and this file reads them from there.

HOW IT CONNECTS
    .env  --(python-dotenv)-->  os.environ  -->  Config class  -->  app.config
    - create_app() in app/__init__.py loads Config into app.config.
    - Flask-SQLAlchemy reads SQLALCHEMY_DATABASE_URI from app.config:
      this is how the whole app finds PostgreSQL.
    - SECRET_KEY will sign the login tokens (JWT) on Day 3.
    - FARE_PER_KM and MIN_FARE will be used by the fare calculation on Day 5.

WHAT IF WE DON'T USE IT
    Settings would be scattered across many files, and the database password
    would be inside the code - anyone who sees the GitHub repo could read it.
"""
import os

from dotenv import load_dotenv

# Folder that contains this file (the project root). Used to find .env
# no matter which folder you start the app from.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Read the .env file and put its lines into os.environ (environment variables).
# Without this, os.environ.get("DATABASE_URL") would return None.
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _split_list(value: str) -> list[str]:
    """Turn "a, b, c" into ["a", "b", "c"].

    WHY: .env files can only hold text, but CORS needs a LIST of addresses.
    We write them comma-separated in .env and split them here.
    """
    return [item.strip() for item in value.split(",") if item.strip()]


class Config:
    """Settings used when the app runs normally (on your computer or online).

    WHY A CLASS: Flask can load all UPPERCASE attributes of a class into
    app.config with one line (app.config.from_object(Config)). A class also
    lets TestConfig below inherit everything and change only a few values.
    """

    # Signs login tokens (Day 3) and Flask's own security features.
    # Anyone who knows it could create fake logins, so it lives only in .env.
    SECRET_KEY = os.environ.get("SECRET_KEY")
    JWT_EXPIRES_MINUTES = int(os.environ.get("JWT_EXPIRES_MINUTES", "60"))  # how long a login lasts

    # Where the database is. Flask-SQLAlchemy reads exactly this name.
    # Example: postgresql+psycopg://postgres:PASSWORD@localhost:5432/dhaka_bus_flask
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")

    # Official Dhaka city-bus fare (BRTA, Sep 2026). Kept here, not in the code,
    # so a fare change only needs a .env change - no code change.
    FARE_PER_KM = float(os.environ.get("FARE_PER_KM", "2.70"))
    MIN_FARE = int(os.environ.get("MIN_FARE", "10"))

    # Frontend addresses that may call the API from a browser (CORS, see app/__init__.py).
    CORS_ORIGINS = _split_list(os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"))



        # Email (Flask-Mail reads these names). If MAIL_SERVER is empty, emails are
    # printed in the terminal instead of being sent - handy while developing.
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER") or os.environ.get("MAIL_USERNAME")

    # The React app's address, used to build links in emails (e.g. the reset-password page).
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")
    RESET_TOKEN_MINUTES = int(os.environ.get("RESET_TOKEN_MINUTES", "30"))





    # Text shown at the top of the Swagger page (/docs). APIFlask reads this name.
    DESCRIPTION = "Find buses, transfers and fares between stops in Dhaka."


class TestConfig(Config):
    """Settings for automated tests (pytest).

    WHY: tests must never touch your real database. They use an empty
    in-memory SQLite database that disappears when the test ends.
    WHAT IF WE DON'T USE IT: running the tests could delete or change real data.
    """

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"  # in-memory database
    # SECRET_KEY = "test-secret-key-only-for-tests"
    SECRET_KEY = "test-secret-key-only-for-tests-0123456789abcdef"
    MAIL_SERVER = ""  # tests never send real emails