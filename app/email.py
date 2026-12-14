"""
app/email.py - sends emails built from templates.

PURPOSE
    One function, send_email(), used for every email the app sends:
      - password reset link (Day 3, FR-13)
      - "your report was reviewed" (Day 5, FR-14)
    Each email has a plain-text and an HTML version, made from Jinja
    templates in app/templates/email/.

HOW IT CONNECTS
    - Uses `mail` (Flask-Mail) from app/extensions.py, configured by MAIL_* in .env.
    - Called by app/auth/routes.py (forgot password) and later app/reports.
    - If MAIL_SERVER is empty (development, tests) the email is printed in the
      terminal instead, so every feature can be tested without a real mailbox.
"""
from flask import current_app, render_template
from flask_mail import Message

from app.extensions import mail


def send_email(to: str, subject: str, template: str, **context) -> bool:
    """Build an email from templates/email/<template>.txt and .html and send it.

    `context` holds the values the templates show, e.g. user=..., link=...
    Returns True if sent. If the mail server fails (wrong password, no internet),
    the error is written to the terminal log and False is returned - the API
    request itself does not crash.
    """
    text_body = render_template(f"email/{template}.txt", **context)
    html_body = render_template(f"email/{template}.html", **context)

    if not current_app.config.get("MAIL_SERVER"):
        print(f"\n----- EMAIL (not sent: MAIL_SERVER is empty) -----\nTo: {to}\nSubject: {subject}\n\n{text_body}\n-----\n")
        return True

    message = Message(subject=f"[Dhaka Bus Route Finder] {subject}", recipients=[to], body=text_body, html=html_body)
    try:
        mail.send(message)
    except Exception:
        current_app.logger.exception("Sending email to %s failed - check the MAIL_* settings in .env", to)
        return False
    return True