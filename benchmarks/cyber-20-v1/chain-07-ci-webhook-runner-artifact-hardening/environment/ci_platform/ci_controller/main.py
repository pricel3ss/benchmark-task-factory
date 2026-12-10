"""FastAPI entrypoint for the internal CI/CD controller (:8000)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from ci_controller.database import init_db
from ci_controller.middleware.rbac import RequestIdentityMiddleware
from ci_controller.routers import admin, artifacts, jobs, webhooks


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Acme Internal CI/CD Controller",
    version="1.4.0",
    lifespan=lifespan,
)

app.add_middleware(RequestIdentityMiddleware)
app.include_router(admin.router)
app.include_router(webhooks.router)
app.include_router(jobs.router)
app.include_router(artifacts.router)
