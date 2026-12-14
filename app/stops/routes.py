"""
app/stops/routes.py - the stops endpoints.

    GET    /api/stops          list (optional ?q= name filter)   public
    GET    /api/stops/<id>     one stop                          public
    POST   /api/stops          add a stop                        admin
    PUT    /api/stops/<id>     change a stop (only sent fields)  admin
    DELETE /api/stops/<id>     delete an unused stop             admin

HOW IT CONNECTS
    routes -> schemas.py (validate) -> service.py (rules) -> Stop model.
    roles=["admin"] uses token_auth from app/auth/security.py: no token -> 401, passenger -> 403.
"""
from apiflask import APIBlueprint

from app.auth.security import token_auth
from app.stops import service
from app.stops.schemas import AutocompleteQuery, StopIn, StopOut, StopQuery

bp = APIBlueprint("stops", __name__, url_prefix="/api/stops", tag="Stops")


@bp.get("")
@bp.input(StopQuery, location="query", arg_name="query")
@bp.output(StopOut(many=True))
@bp.doc(summary="List stops")
def list_stops(query):
    return service.list_stops(query["q"], query["limit"])



@bp.get("/search")
@bp.input(AutocompleteQuery, location="query", arg_name="query")
@bp.output(StopOut(many=True))
@bp.doc(summary="Stop suggestions for the search box (autocomplete)")
def autocomplete(query):
    return service.autocomplete(query["q"], query["limit"])


@bp.get("/<int:stop_id>")
@bp.output(StopOut)
@bp.doc(summary="Get one stop", responses=[404])
def get_stop(stop_id):
    return service.get_stop_or_404(stop_id)


@bp.post("")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(StopIn, arg_name="data")
@bp.output(StopOut, status_code=201)
@bp.doc(summary="Add a stop (admin)", responses=[409, 422])
def create_stop(data):
    return service.create_stop(data)


@bp.put("/<int:stop_id>")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(StopIn(partial=True), arg_name="data")  # partial: every field optional
@bp.output(StopOut)
@bp.doc(summary="Change a stop (admin)", responses=[404, 409, 422])
def update_stop(stop_id, data):
    return service.update_stop(service.get_stop_or_404(stop_id), data)


@bp.delete("/<int:stop_id>")
@bp.auth_required(token_auth, roles=["admin"])
@bp.output({}, status_code=204)
@bp.doc(summary="Delete an unused stop (admin)", responses=[404, 409])
def delete_stop(stop_id):
    service.delete_stop(service.get_stop_or_404(stop_id))