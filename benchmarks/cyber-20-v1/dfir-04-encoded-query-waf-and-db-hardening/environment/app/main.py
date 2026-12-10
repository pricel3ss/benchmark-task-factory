"""FastAPI application entrypoint for MedSupply Clinical Portal."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from app.config import APP_NAME, APP_VERSION, DB_PATH
from app.db.schema import init_db
from app.middleware.logging_mw import RequestContextMiddleware
from app.routes import admin, auth, catalog, health, orders

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


def create_app() -> FastAPI:
    if not DB_PATH.exists():
        init_db(reset=False)

    app = FastAPI(title=APP_NAME, version=APP_VERSION)
    app.add_middleware(RequestContextMiddleware)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(catalog.router)
    app.include_router(orders.router)
    app.include_router(admin.router)
    return app


app = create_app()
