from quart import Blueprint, render_template

bp = Blueprint("[[ app ]]", __name__, url_prefix="/[[ app ]]", template_folder="templates")


@bp.get("/")
async def index() -> str:
    return await render_template("[[ app ]]/index.html")
