"""
app/extensions.py - the Flask "extensions" (add-on tools) used by the whole app.

WHY THIS FILE EXISTS
    Flask itself is small. Extra jobs are done by extensions:
      - db      (Flask-SQLAlchemy): talks to the database
      - migrate (Flask-Migrate):    creates and changes tables from code
      - cors    (Flask-CORS):       lets the React app call the API
    They are created HERE, empty, without an app. create_app() later connects
    them to the app with .init_app(app).

HOW IT CONNECTS
    - app/__init__.py  calls db.init_app(app), migrate.init_app(app, db), cors.init_app(app)
    - models (Step 2)  import db from here:   from app.extensions import db
    - services         use db.session to read and write rows

WHAT IF WE DON'T USE IT
    If db were created inside create_app(), every model file would need to
    import the app, and the app would need to import the models: a circular
    import, which crashes Python. Keeping extensions in their own file breaks
    that circle. This is the standard Flask "application factory" pattern.
"""
from flask_cors import CORS
from flask_mail import Mail
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Parent class of every database table (model).

    WHY: SQLAlchemy 2.0 needs one shared base class so it can collect all
    tables in one place (Base.metadata). Flask-Migrate compares that
    collection with the real database to write migrations.
    """


# The database tool. Every model will inherit from db.Model (which is Base).
db = SQLAlchemy(model_class=Base)

# Database migrations: "flask db migrate" and "flask db upgrade" (Step 3).
migrate = Migrate()

# Cross-Origin Resource Sharing: browser security rule. Configured in create_app().
cors = CORS()

# Sends emails through an SMTP server (e.g. Gmail). Settings come from config.py / .env.
mail = Mail()