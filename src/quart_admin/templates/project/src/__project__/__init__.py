import importlib
import pkgutil
from typing import Any

from quart import Quart

from . import apps
from .views import bp as main_bp


def create_app(config: dict[str, Any] | None = None) -> Quart:
    app = Quart(__name__)
    app.config.from_prefixed_env()  # QUART_SECRET_KEY -> SECRET_KEY, and so on
    app.config.update(config or {})

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not set. Set QUART_SECRET_KEY (see .env.example).")

    app.register_blueprint(main_bp)

    # Every package in apps/ is registered automatically. Each one must expose `bp`.
    for module in pkgutil.iter_modules(apps.__path__):
        app.register_blueprint(importlib.import_module(f"{apps.__name__}.{module.name}").bp)

    return app
