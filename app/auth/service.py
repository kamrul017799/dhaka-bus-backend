"""
app/auth/service.py - the business logic of accounts: passwords, tokens, register, login.

PURPOSE
    Keeps all security rules in one place:
      - passwords are stored only as bcrypt hashes
      - a login returns a signed JWT that expires
      - email addresses are compared in lower case

HOW IT CONNECTS
    - app/auth/routes.py calls register_user() and authenticate_user().
    - app/auth/security.py calls decode_access_token() on every protected request.
    - Reads and writes the users table (User model) through db.session.
    - Signs tokens with SECRET_KEY and JWT_EXPIRES_MINUTES from config.py / .env.
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from flask import current_app
from sqlalchemy import select

from app.extensions import db
from app.models import User


def hash_password(password: str) -> str:
    """Turn a password into a bcrypt hash. One-way: the hash cannot be turned back.

    bcrypt adds a random "salt", so two users with the same password get different hashes.
    """
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def check_password(password: str, password_hash: str) -> bool:
    """True if the password matches the stored hash (bcrypt re-hashes and compares)."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user: User) -> str:
    """Create a signed JWT holding the user's id, role and expiry time.

    The server does not store tokens. It trusts a token only because the
    signature matches SECRET_KEY, so nobody can change the id or role inside it.
    """
    expires = datetime.now(timezone.utc) + timedelta(minutes=current_app.config["JWT_EXPIRES_MINUTES"])
    payload = {"sub": str(user.id), "role": user.role, "type": "access", "exp": expires}
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def decode_access_token(token: str) -> dict | None:
    """Return the token's payload, or None if it is fake, changed, expired or not a login token."""
    try:
        payload = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
    return payload if payload.get("type") == "access" else None


def get_user_by_email(email: str) -> User | None:
    return db.session.scalar(select(User).where(User.email == email.strip().lower()))


def register_user(name: str, email: str, password: str) -> User:
    """Create a passenger account. Admins are never created through public sign-up."""
    user = User(name=name.strip(), email=email.strip().lower(), password_hash=hash_password(password), role="passenger")
    db.session.add(user)
    db.session.commit()
    return user


def authenticate_user(email: str, password: str) -> User | None:
    """Return the user if email AND password are right, otherwise None.

    The caller gives the same error for "no such email" and "wrong password",
    so attackers cannot find out which emails are registered.
    """
    user = get_user_by_email(email)
    if user is None or not check_password(password, user.password_hash):
        return None
    return user