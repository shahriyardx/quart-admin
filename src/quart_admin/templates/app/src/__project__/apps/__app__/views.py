from quart import Blueprint, render_template

bp = Blueprint("__app__", __name__, url_prefix="/__app__", template_folder="templates")


@bp.get("/")
async def index() -> str:
    return await render_template("__app__/index.html")
