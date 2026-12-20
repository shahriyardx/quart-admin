import importlib
import pkgutil
from typing import Any

from quart import Quart
[% if auth %]
from quart_auth import QuartAuth
from quart_rate_limiter import RateLimiter
[% endif %]
[% if api %]
from quart_schema import QuartSchema
[% endif %]

from . import [% if api %]api, [% endif %]apps, [% if auth %]auth, [% endif %]csrf, [% if db %]db, [% endif %]views


def create_app(config: dict[str, Any] | None = None) -> Quart:
    """Build the app. Settings come from QUART_* env vars, then from `config`."""
    app = Quart(__name__)
    app.config.from_prefixed_env()  # QUART_SECRET_KEY -> SECRET_KEY, and so on
    app.config.update(config or {})

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is not set. Set QUART_SECRET_KEY (see .env.example).")

    app.logger.setLevel(app.config.get("LOG_LEVEL", "INFO"))
    csrf.init_app(app)
[% if db %]
    db.init_app(app)
[% endif %]
[% if auth %]
    QuartAuth(app, cookie_secure=not (app.debug or app.testing))
    RateLimiter(app)
    auth.init_app(app)
[% endif %]
[% if api %]
    QuartSchema(app, info={"title": "[[ project ]]", "version": "0.1.0"})
    # quart-cors reads this key. Set it with QUART_CORS_ORIGINS: "*" or a JSON list of origins.
    app.config["QUART_CORS_ALLOW_ORIGIN"] = app.config.get("CORS_ORIGINS", "*")
    app.register_blueprint(api.bp)
[% endif %]
    app.register_blueprint(views.bp)

    # Every package in apps/ is registered automatically. Each one must expose `bp`.
    for module in pkgutil.iter_modules(apps.__path__):
        app.register_blueprint(importlib.import_module(f"{apps.__name__}.{module.name}").bp)

    return app
