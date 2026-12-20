from quart import Blueprint, [% if sqlalchemy %]current_app, [% endif %]render_template[% if api %], request[% endif +%]
from quart.typing import ResponseReturnValue
[% if sqlalchemy %]
from sqlalchemy import text
[% endif %]
from werkzeug.exceptions import HTTPException
[% if db %]

from . import db
[% endif %]

bp = Blueprint("main", __name__)


@bp.get("/")
async def index() -> str:
    return await render_template("index.html")


@bp.get("/health")
async def health() -> ResponseReturnValue:
    """For load balancers and uptime checks."""
[% if mizzle %]
    if not await db.database().ping():
        return {"status": "error", "database": "down"}, 503
    return {"status": "ok", "database": "ok"}
[% elif sqlalchemy %]
    try:
        async with db.session() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        current_app.logger.exception("Health check: the database is not reachable")
        return {"status": "error", "database": "down"}, 503
    return {"status": "ok", "database": "ok"}
[% else %]
    return {"status": "ok"}
[% endif %]


@bp.app_errorhandler(HTTPException)
async def http_error(error: HTTPException) -> ResponseReturnValue:
    code = error.code or 500
[% if api %]
    if request.path.startswith("/api/"):
        return {"error": error.name, "detail": error.description}, code
[% endif %]
    return await render_template("error.html", error=error), code
