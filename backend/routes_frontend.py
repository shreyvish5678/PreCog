from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


def frontend_root() -> Path:
    return Path(__file__).resolve().parent.parent / "frontend"


def frontend_dist_dir() -> Path:
    return frontend_root() / "dist"


def frontend_index_path() -> Path:
    return frontend_dist_dir() / "index.html"


def legacy_ui_path() -> Path:
    return Path(__file__).resolve().parent / "ui" / "orchestrator.html"


def create_frontend_router() -> APIRouter:
    router = APIRouter(include_in_schema=False)

    def serve_index() -> FileResponse:
        if frontend_index_path().exists():
            return FileResponse(frontend_index_path())
        return FileResponse(legacy_ui_path())

    @router.get("/")
    def landing() -> FileResponse:
        return serve_index()

    @router.get("/demo")
    def demo() -> FileResponse:
        return serve_index()

    @router.get("/ui")
    def ui() -> FileResponse:
        return serve_index()

    @router.get("/assets/{asset_path:path}")
    def assets(asset_path: str) -> FileResponse:
        asset_file = frontend_dist_dir() / "assets" / asset_path
        if asset_file.exists():
            return FileResponse(asset_file)
        return serve_index()

    @router.get("/favicon.svg")
    def favicon() -> FileResponse:
        icon_file = frontend_dist_dir() / "favicon.svg"
        if icon_file.exists():
            return FileResponse(icon_file)
        return serve_index()

    return router
