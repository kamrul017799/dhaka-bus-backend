"""
app/errors.py - one JSON shape for EVERY error the API returns.

WHY THIS FILE EXISTS
    Errors happen: a stop does not exist (404), bad input (400/422),
    not logged in (401), not admin (403)... The React app must show a clear
    message for each. If every error has the SAME shape, React needs only one
    piece of code to read them all:

        {"error": "Not Found", "message": "Stop 42 does not exist", "detail": {}}

HOW IT CONNECTS
    - create_app() calls register_error_handlers(app).
    - Any route can call abort(404, "Stop 42 does not exist") (from apiflask);
      the function below turns it into the JSON above.
    - APIFlask's input validation (marshmallow) also ends up here, with the
      list of wrong fields inside "detail".

WHAT IF WE DON'T USE IT
    Flask would answer some errors with an HTML page, others with different
    JSON shapes - the frontend could not read them reliably.
"""
from http import HTTPStatus

from apiflask import APIFlask
from apiflask.exceptions import HTTPError


def register_error_handlers(app: APIFlask) -> None:
    """Attach our error format to the app (called once, in create_app())."""

    @app.error_processor
    def format_error(error: HTTPError):
        """Build the JSON body for any error.

        error.status_code  e.g. 404
        error.message      e.g. "Stop 42 does not exist" (or Flask's default text)
        error.detail       extra info, e.g. which input fields were wrong
        """
        return (
            {
                "error": HTTPStatus(error.status_code).phrase,  # 404 -> "Not Found"
                "message": error.message,
                "detail": error.detail,
            },
            error.status_code,
            error.headers,
        )