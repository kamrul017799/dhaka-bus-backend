"""
app/auth/schemas.py - the shape of data going IN and OUT of the auth endpoints.

PURPOSE
    marshmallow schemas validate requests before our code runs (wrong or missing
    fields get an automatic 422 in our error format) and control what is sent
    back (UserOut never includes password_hash). Swagger shows them as examples.

HOW IT CONNECTS
    Used by app/auth/routes.py with @bp.input(...) and @bp.output(...).
"""
from apiflask import Schema
from apiflask.fields import DateTime, Email, Integer, Nested, String
from apiflask.validators import Length


class RegisterIn(Schema):
    name = String(required=True, validate=Length(min=2, max=100))
    email = Email(required=True)
    password = String(required=True, load_only=True, validate=Length(min=8, max=72))  # bcrypt reads max 72 bytes


class LoginIn(Schema):
    email = Email(required=True)
    password = String(required=True, load_only=True)


class UserOut(Schema):
    id = Integer()
    name = String()
    email = Email()
    role = String()
    created_at = DateTime()


class TokenOut(Schema):
    access_token = String()
    token_type = String()
    expires_in = Integer(metadata={"description": "Seconds until the token expires"})
    user = Nested(UserOut)


class ForgotPasswordIn(Schema):
    email = Email(required=True)


class ResetPasswordIn(Schema):
    token = String(required=True, metadata={"description": "The token from the link in the email"})
    new_password = String(required=True, load_only=True, validate=Length(min=8, max=72))


class MessageOut(Schema):
    message = String()