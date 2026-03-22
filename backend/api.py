from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import AppConfig, DEFAULT_CONFIG
from backend.routes_api import create_api_router
from backend.routes_frontend import create_frontend_router
from backend.services import build_services


DEV_ORIGINS = [
    "http://127.0.0.1:8080",
    "http://localhost:8080",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
]


def create_app(config: AppConfig | None = None) -> FastAPI:
    resolved_config = config or DEFAULT_CONFIG
    services = build_services(resolved_config)
    app = FastAPI(title="Replica Agent System", version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=DEV_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_router = create_api_router(services)
    app.include_router(api_router)
    app.include_router(api_router, prefix="/api")
    app.include_router(create_frontend_router())
    return app


app = create_app()
