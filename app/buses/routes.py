"""
app/buses/routes.py - the buses endpoints.

    GET    /api/buses               list                                  public
    GET    /api/buses/<id>          one bus with its stops in order       public
    POST   /api/buses               add a bus                             admin
    PUT    /api/buses/<id>          change a bus (only sent fields)       admin
    DELETE /api/buses/<id>          delete a bus and its stop list        admin
    PUT    /api/buses/<id>/stops    replace the stop list (ids in order)  admin

HOW IT CONNECTS
    routes -> schemas.py -> service.py -> Bus / RouteStop models.
    Admin routes use roles=["admin"] with token_auth (app/auth/security.py).
"""
from apiflask import APIBlueprint

from app.auth.security import token_auth
from app.buses import service
from app.buses.schemas import BusDetailOut, BusIn, BusOut, BusStopsIn

bp = APIBlueprint("buses", __name__, url_prefix="/api/buses", tag="Buses")


@bp.get("")
@bp.output(BusOut(many=True))
@bp.doc(summary="List buses")
def list_buses():
    return service.list_buses()


@bp.get("/<int:bus_id>")
@bp.output(BusDetailOut)
@bp.doc(summary="Get one bus with its stops in order", responses=[404])
def get_bus(bus_id):
    return service.get_bus_or_404(bus_id)


@bp.post("")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(BusIn, arg_name="data")
@bp.output(BusOut, status_code=201)
@bp.doc(summary="Add a bus (admin); then set its stops", responses=[422])
def create_bus(data):
    return service.create_bus(data)


@bp.put("/<int:bus_id>")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(BusIn(partial=True), arg_name="data")
@bp.output(BusOut)
@bp.doc(summary="Change a bus (admin)", responses=[404, 422])
def update_bus(bus_id, data):
    return service.update_bus(service.get_bus_or_404(bus_id), data)


@bp.delete("/<int:bus_id>")
@bp.auth_required(token_auth, roles=["admin"])
@bp.output({}, status_code=204)
@bp.doc(summary="Delete a bus and its stop list (admin)", responses=[404])
def delete_bus(bus_id):
    service.delete_bus(service.get_bus_or_404(bus_id))


@bp.put("/<int:bus_id>/stops")
@bp.auth_required(token_auth, roles=["admin"])
@bp.input(BusStopsIn, arg_name="data")
@bp.output(BusDetailOut)
@bp.doc(summary="Replace a bus's stop list, in travel order (admin)", responses=[404, 422])
def set_bus_stops(bus_id, data):
    return service.set_bus_stops(service.get_bus_or_404(bus_id), data["stop_ids"])