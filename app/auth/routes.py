"""
app/auth/routes.py - the auth endpoints (URLs).

    POST /api/auth/register         create a passenger account          (public)
    POST /api/auth/login            email + password -> access token    (public)
    GET  /api/auth/me               who am I? (tests the token)         (logged in)
    POST /api/auth/forgot-password  email a reset link                  (public)
    POST /api/auth/reset-password   reset token + new password          (public)

HOW IT CONNECTS
    routes (this file) -> schemas.py (validate) -> service.py (logic) -> User model (database)
    The blueprint is registered in create_app(). token_auth comes from security.py.
    forgot-password sends the email through app/email.py (Flask-Mail); the link
    opens the React page FRONTEND_URL/reset-password?token=...
"""
from apiflask import APIBlueprint, abort
from flask import current_app

from app.auth import service
from app.auth.schemas import (
    ForgotPasswordIn,
    LoginIn,
    MessageOut,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    UserOut,
)
from app.auth.security import token_auth
from app.email import send_email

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


@bp.post("/forgot-password")
@bp.input(ForgotPasswordIn, arg_name="data")
@bp.output(MessageOut)
@bp.doc(summary="Email a password-reset link", responses=[422])
def forgot_password(data):
    """Always gives the same answer, whether the email exists or not.

    Otherwise anyone could use this endpoint to find out who has an account.
    """
    user = service.get_user_by_email(data["email"])
    if user is not None:
        token = service.create_reset_token(user)
        link = f"{current_app.config['FRONTEND_URL']}/reset-password?token={token}"
        send_email(
            user.email,
            "Reset your password",
            "reset_password",
            user=user,
            link=link,
            minutes=current_app.config["RESET_TOKEN_MINUTES"],
        )
    return {"message": "If this email is registered, a reset link has been sent."}


@bp.post("/reset-password")
@bp.input(ResetPasswordIn, arg_name="data")
@bp.output(MessageOut)
@bp.doc(summary="Set a new password with the token from the email", responses=[400, 422])
def reset_password(data):
    user = service.user_from_reset_token(data["token"])
    if user is None:
        abort(400, "This reset link is invalid, expired or already used. Please ask for a new one.")
    service.set_password(user, data["new_password"])
    return {"message": "Password changed. You can now log in with the new password."}