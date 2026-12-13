"""
app/health/routes.py - "is everything working?" endpoints.

WHY THIS FILE EXISTS
    Before building real features, we need proof that:
      1. the Flask app starts and answers requests   -> GET /api/health
      2. the app can reach PostgreSQL                 -> GET /api/health/db
    Hosting services (Day 9) also call a health URL to check the app is alive.

HOW IT CONNECTS
    - A Blueprint is a group of related URLs. create_app() registers it.
    - /api/health/db uses db.session (from app/extensions.py), which uses
      SQLALCHEMY_DATABASE_URI (from config.py / .env) -> PostgreSQL.

WHAT IF WE DON'T USE IT
    When something fails later, we could not tell quickly whether the problem
    is our feature code, the server, or the database connection.
"""
from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import String
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db

# All URLs in this file start with /api/health and appear under "Health" in Swagger.
bp = APIBlueprint("health", __name__, url_prefix="/api/health", tag="Health")


class HealthOut(Schema):
    """Shape of the answer, so Swagger can show it.

    WHY: an output schema documents the response and removes any field that
    is not listed (so we never leak data by accident).
    """

    status = String()
    message = String()


class DatabaseHealthOut(Schema):
    """Shape of the database check answer."""

    status = String()
    database = String()


@bp.get("")
@bp.output(HealthOut)
@bp.doc(summary="Check the API is running")
def health():
    """Answer immediately, without touching the database.

    WHY: if this fails, the problem is the server itself, not the database.
    """
    return {"status": "ok", "message": "Dhaka Bus Route Finder API is running"}


@bp.get("/db")
@bp.output(DatabaseHealthOut)
@bp.doc(summary="Check the API can reach the database", responses=[503])
def database_health():
    """Run the smallest possible query (SELECT 1) on the database.

    WHY: proves the DATABASE_URL in .env is right and PostgreSQL is running.
    If it fails we answer 503 (Service Unavailable) in our standard error shape.
    """
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        abort(503, "Database connection failed. Check DATABASE_URL in .env and that PostgreSQL is running.")
    return {"status": "ok", "database": "connected"}