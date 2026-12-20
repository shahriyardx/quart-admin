"""CSRF protection for HTML forms.

Every POST, PUT, PATCH or DELETE request must send the session's token in a
`csrf_token` form field. JSON requests skip the check, because a browser can't send
JSON to another site without a CORS preflight. Add this to every form:

    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
"""

import secrets

from quart import Quart, abort, request, session

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


def csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


async def check_csrf() -> None:
    if request.method in SAFE_METHODS or request.is_json:
        return
    sent = (await request.form).get("csrf_token", "")
    expected = session.get("csrf_token", "")
    if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
        abort(400, "This form has expired. Reload the page and try again.")


def init_app(app: Quart) -> None:
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.before_request(check_csrf)
