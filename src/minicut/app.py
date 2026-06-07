from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from minicut.config import AppConfig
from minicut.diagnostics import run_startup_diagnostics
from minicut.domain.services import DiscoveryService, JobCoordinator, ProbeService
from minicut.infra.ffmpeg_adapter import FfmpegProcessExecutor
from minicut.infra.ffprobe_adapter import FfprobeProbeService
from minicut.infra.fs_discovery import LocalFsDiscoveryService
from minicut.infra.output_naming_fs import FsOutputNamingService
from minicut.jobs.inproc_queue import InProcessJobCoordinator


@dataclass(frozen=True)
class AppState:
    config: AppConfig
    discovery: DiscoveryService
    probe: ProbeService
    jobs: JobCoordinator


def create_app(config: AppConfig) -> FastAPI:
    diagnostics = run_startup_diagnostics(config)
    if not diagnostics.ok:
        joined = "\n".join(diagnostics.messages)
        raise RuntimeError(f"Startup diagnostics failed:\n{joined}")

    discovery = LocalFsDiscoveryService(config.workspace_dir)
    probe = FfprobeProbeService()
    naming = FsOutputNamingService(config.output_dir)
    executor = FfmpegProcessExecutor()
    jobs = InProcessJobCoordinator(executor=executor, naming=naming)

    state = AppState(config=config, discovery=discovery, probe=probe, jobs=jobs)

    app = FastAPI(title="Minicut", version="0.1.0")
    app.state.minicut = state

    static_dir = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {
            "ok": True,
            "workspace": str(config.workspace_dir),
            "output_dir": str(config.output_dir),
        }

    from minicut.api.routes_jobs import router as jobs_router
    from minicut.api.routes_media import router as media_router

    app.include_router(media_router)
    app.include_router(jobs_router)
    return app


def get_app_state(request: Request) -> AppState:
    return request.app.state.minicut
