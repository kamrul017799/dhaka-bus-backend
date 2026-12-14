"""
app/favorites/routes.py - the favorites endpoints (logged-in users only).

    GET    /api/favorites        my saved trips
    POST   /api/favorites        save a trip {from_stop_id, to_stop_id}
    DELETE /api/favorites/<id>   remove one of my saved trips

HOW IT CONNECTS
    @bp.auth_required(token_auth) -> token_auth.current_user is passed to the service.
"""
from apiflask import APIBlueprint

from app.auth.security import token_auth
from app.favorites import service
from app.favorites.schemas import FavoriteIn, FavoriteOut

bp = APIBlueprint("favorites", __name__, url_prefix="/api/favorites", tag="Favorites")


@bp.get("")
@bp.auth_required(token_auth)
@bp.output(FavoriteOut(many=True))
@bp.doc(summary="My saved trips")
def list_favorites():
    return service.list_favorites(token_auth.current_user)


@bp.post("")
@bp.auth_required(token_auth)
@bp.input(FavoriteIn, arg_name="data")
@bp.output(FavoriteOut, status_code=201)
@bp.doc(summary="Save a trip", responses=[400, 404, 409])
def add_favorite(data):
    return service.add_favorite(token_auth.current_user, data["from_stop_id"], data["to_stop_id"])


@bp.delete("/<int:favorite_id>")
@bp.auth_required(token_auth)
@bp.output({}, status_code=204)
@bp.doc(summary="Remove a saved trip", responses=[404])
def delete_favorite(favorite_id):
    service.delete_favorite(token_auth.current_user, favorite_id)

