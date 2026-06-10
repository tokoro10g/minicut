from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from minicut.api.schemas import (
    MediaStatsResponse,
    ProcessedVideoPreviewResponse,
    VideoFileResponse,
    VideoMetadataResponse,
)
from minicut.application.media_query_service import (
    MediaQueryService,
    find_latest_processed_variant,
    iso_utc,
    is_workspace_file,
    is_workspace_or_output_file,
    list_processed_variants,
    processed_count_map,
)
from minicut.app import AppState, get_app_state

router = APIRouter(prefix="/api/media", tags=["media"])


@router.get("/videos", response_model=list[VideoFileResponse])
def list_videos(state: AppState = Depends(get_app_state)) -> list[VideoFileResponse]:
    service = _service(state)
    return [VideoFileResponse(**item.__dict__) for item in service.list_videos()]


@router.get("/metadata", response_model=VideoMetadataResponse)
def get_metadata(path: str, state: AppState = Depends(get_app_state)) -> VideoMetadataResponse:
    service = _service(state)
    try:
        metadata = service.get_metadata(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return VideoMetadataResponse(**metadata.__dict__)


@router.get("/stats", response_model=MediaStatsResponse)
def get_stats(path: str, state: AppState = Depends(get_app_state)) -> MediaStatsResponse:
    service = _service(state)
    try:
        stats = service.get_stats(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return MediaStatsResponse(**stats.__dict__)


@router.get("/file")
def get_file(path: str, state: AppState = Depends(get_app_state)) -> FileResponse:
    service = _service(state)
    try:
        source = service.get_file_path(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(
        source,
        headers={
            'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
            'Pragma': 'no-cache',
            'Expires': '0',
        },
    )


@router.get("/processed-preview", response_model=ProcessedVideoPreviewResponse)
def get_processed_preview(path: str, state: AppState = Depends(get_app_state)) -> ProcessedVideoPreviewResponse:
    service = _service(state)
    try:
        preview = service.get_processed_preview(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ProcessedVideoPreviewResponse(**preview.__dict__)


@router.get("/processed-videos", response_model=list[MediaStatsResponse])
def get_processed_videos(path: str, state: AppState = Depends(get_app_state)) -> list[MediaStatsResponse]:
    service = _service(state)
    try:
        items = service.get_processed_videos(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return [MediaStatsResponse(**item.__dict__) for item in items]


@router.delete("/processed-file")
def delete_processed_file(path: str, state: AppState = Depends(get_app_state)) -> dict[str, object]:
    service = _service(state)
    try:
        return service.delete_processed_file(path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _service(state: AppState) -> MediaQueryService:
    return MediaQueryService(
        workspace_dir=state.config.workspace_dir,
        output_dir=state.config.output_dir,
        discovery=state.discovery,
        probe=state.probe,
    )


def _is_workspace_file(path: Path, state: AppState) -> bool:
    return is_workspace_file(path, state.config.workspace_dir)


def _is_workspace_or_output_file(path: Path, state: AppState) -> bool:
    return is_workspace_or_output_file(path, state.config.workspace_dir, state.config.output_dir)


def _find_latest_processed_variant(source: Path, output_dir: Path) -> Path | None:
    return find_latest_processed_variant(source, output_dir)


def _list_processed_variants(source: Path, output_dir: Path) -> list[Path]:
    return list_processed_variants(source, output_dir)


def _iso_utc(timestamp: float) -> str:
    return iso_utc(timestamp)


def _processed_count_map(output_dir: Path) -> dict[str, int]:
    return processed_count_map(output_dir)
