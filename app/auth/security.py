"""
app/auth/security.py - checks the login token on protected endpoints.

PURPOSE
    Defines token_auth, used on any route that needs a logged-in user:

        @bp.auth_required(token_auth)                    any logged-in user
        @bp.auth_required(token_auth, roles=["admin"])   admins only

    Inside such a route, token_auth.current_user is the logged-in User.

HOW IT CONNECTS
    - The React app sends the header:  Authorization: Bearer <token>
    - verify_token() decodes it (app/auth/service.py) and loads the User from the database.
    - get_user_roles() gives APIFlask the user's role for the roles=["admin"] check.
    - Errors become our standard JSON: 401 (no / bad / expired token), 403 (wrong role).
    - Swagger shows an "Authorize" button for every route that uses token_auth.
"""
from apiflask import HTTPTokenAuth

from app.auth.service import decode_access_token
from app.extensions import db
from app.models import User

token_auth = HTTPTokenAuth(scheme="Bearer", description="Paste the access_token from POST /api/auth/login")


@token_auth.verify_token
def verify_token(token: str) -> User | None:
    """Called automatically on protected routes. Returning None makes APIFlask answer 401."""
    payload = decode_access_token(token)
    if payload is None:
        return None
    return db.session.get(User, int(payload["sub"]))  # None if the user was deleted since login


@token_auth.get_user_roles
def get_user_roles(user: User) -> str:
    """Tells APIFlask the user's role, so roles=["admin"] can answer 403 for passengers."""
    return user.role