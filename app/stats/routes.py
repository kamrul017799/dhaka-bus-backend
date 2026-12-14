"""
app/stats/routes.py - the admin dashboard endpoint.

    GET /api/admin/stats    totals, top searches, searches per day    admin

HOW IT CONNECTS
    routes -> service.get_stats() -> COUNT queries on the database.
"""
from apiflask import APIBlueprint

from app.auth.security import token_auth
from app.stats import service
from app.stats.schemas import StatsOut

bp = APIBlueprint("stats", __name__, url_prefix="/api/admin", tag="Admin")


@bp.get("/stats")
@bp.auth_required(token_auth, roles=["admin"])
@bp.output(StatsOut)
@bp.doc(summary="Dashboard numbers (admin)")
def stats():
    return service.get_stats()
