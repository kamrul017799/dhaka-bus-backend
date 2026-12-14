"""
app/auth/routes.py - the auth endpoints (URLs).

    POST /api/auth/register   create a passenger account       (public)
    POST /api/auth/login      email + password -> access token (public)
    GET  /api/auth/me         who am I? (tests the token)      (logged in)

HOW IT CONNECTS
    routes (this file) -> schemas.py (validate) -> service.py (logic) -> User model (database)
    The blueprint is registered in create_app(). token_auth comes from security.py.
"""
from apiflask import APIBlueprint, abort
from flask import current_app

from app.auth import service
from app.auth.schemas import LoginIn, RegisterIn, TokenOut, UserOut
from app.auth.security import token_auth

bp = APIBlueprint("auth", __name__, url_prefix="/api/auth", tag="Auth")


@bp.post("/register")
@bp.input(RegisterIn, arg_name="data")
@bp.output(UserOut, status_code=201)
@bp.doc(summary="Create a passenger account", responses=[409, 422])
def register(data):
    if service.get_user_by_email(data["email"]):
        abort(409, "This email is already registered.")
    return service.register_user(data["name"], data["email"], data["password"])


@bp.post("/login")
@bp.input(LoginIn, arg_name="data")
@bp.output(TokenOut)
@bp.doc(summary="Log in and get an access token", responses=[401, 422])
def login(data):
    user = service.authenticate_user(data["email"], data["password"])
    if user is None:
        abort(401, "Incorrect email or password.")  # same message for both cases, on purpose
    return {
        "access_token": service.create_access_token(user),
        "token_type": "Bearer",
        "expires_in": current_app.config["JWT_EXPIRES_MINUTES"] * 60,
        "user": user,
    }


@bp.get("/me")
@bp.auth_required(token_auth)
@bp.output(UserOut)
@bp.doc(summary="The logged-in user's profile")
def me():
    return token_auth.current_user