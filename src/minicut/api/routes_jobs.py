from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from minicut.api.schemas import JobResponse, ProcessVideoRequest
from minicut.application.process_video_service import ProcessVideoService, normalize_trim, validate_request
from minicut.app import AppState, get_app_state
from minicut.domain.models import TrimRange

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/process", response_model=JobResponse)
def process_video(
    payload: ProcessVideoRequest,
    state: AppState = Depends(get_app_state),
) -> JobResponse:
    service = ProcessVideoService(
        workspace_dir=state.config.workspace_dir,
        probe=state.probe,
        jobs=state.jobs,
    )
    try:
        job = service.submit(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return JobResponse(
        id=job.id,
        state=job.state,
        message=job.message,
        result_path=str(job.result_path) if job.result_path else None,
    )


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str, state: AppState = Depends(get_app_state)) -> JobResponse:
    job = state.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResponse(
        id=job.id,
        state=job.state,
        message=job.message,
        result_path=str(job.result_path) if job.result_path else None,
    )


def _normalize_trim(payload: ProcessVideoRequest) -> TrimRange:
    return normalize_trim(payload)


def _validate_request(trim: TrimRange, payload: ProcessVideoRequest, width: int, height: int, duration: float) -> None:
    validate_request(trim, payload, width, height, duration)
