"""
app/favorites/service.py - the rules for favorites.

PURPOSE
    - a favorite stores only the stop pair; opening it re-runs the search,
      so results are always current
    - same stop twice -> 400, unknown stop -> 404, already saved -> 409
    - a user only ever sees or deletes THEIR OWN favorites

HOW IT CONNECTS
    Called by app/favorites/routes.py with the logged-in user (token_auth).
    Reads and writes the favorites table; checks stops.
"""
from apiflask import abort
from sqlalchemy import select

from app.extensions import db
from app.models import Favorite, Stop, User


def list_favorites(user: User) -> list[Favorite]:
    return list(db.session.scalars(select(Favorite).where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())))


def add_favorite(user: User, from_stop_id: int, to_stop_id: int) -> Favorite:
    if from_stop_id == to_stop_id:
        abort(400, "Choose two different stops.")
    for stop_id in (from_stop_id, to_stop_id):
        if db.session.get(Stop, stop_id) is None:
            abort(404, f"Stop {stop_id} not found.")
    exists = db.session.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id, Favorite.from_stop_id == from_stop_id, Favorite.to_stop_id == to_stop_id
        )
    )
    if exists:
        abort(409, "This trip is already in your favorites.")
    favorite = Favorite(user_id=user.id, from_stop_id=from_stop_id, to_stop_id=to_stop_id)
    db.session.add(favorite)
    db.session.commit()
    return favorite


def delete_favorite(user: User, favorite_id: int) -> None:
    """Someone else's favorite answers 404 (not 403), so ids of other users' data are not revealed."""
    favorite = db.session.get(Favorite, favorite_id)
    if favorite is None or favorite.user_id != user.id:
        abort(404, "Favorite not found.")
    db.session.delete(favorite)
    db.session.commit()