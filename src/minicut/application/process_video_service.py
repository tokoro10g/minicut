from __future__ import annotations

from pathlib import Path

from minicut.api.schemas import ProcessVideoRequest
from minicut.domain.models import CropRect, JobInfo, ProcessRequest, TrimRange
from minicut.domain.services import JobCoordinator, ProbeService


class ProcessVideoService:
    def __init__(self, workspace_dir: Path, probe: ProbeService, jobs: JobCoordinator) -> None:
        self._workspace_dir = workspace_dir
        self._probe = probe
        self._jobs = jobs

    def submit(self, payload: ProcessVideoRequest) -> JobInfo:
        source_path = Path(payload.source_path).resolve()
        if source_path.parent != self._workspace_dir:
            raise ValueError("Path must be in workspace directory")

        metadata = self._probe.probe(source_path)
        trim = normalize_trim(payload)
        validate_request(trim, payload, metadata.width, metadata.height, metadata.duration_seconds)

        request = ProcessRequest(
            source_path=source_path,
            trim=trim,
            crop=CropRect(
                x=payload.crop.x,
                y=payload.crop.y,
                width=payload.crop.width,
                height=payload.crop.height,
            ),
            output_fps=payload.output_fps,
        )
        return self._jobs.submit(request)


def normalize_trim(payload: ProcessVideoRequest) -> TrimRange:
    has_seconds = payload.trim is not None
    has_frames = payload.trim_frames is not None

    if has_seconds == has_frames:
        raise ValueError("Provide exactly one trim mode: trim or trim_frames")

    if payload.output_fps <= 0:
        raise ValueError("output_fps must be greater than 0")

    if has_seconds:
        assert payload.trim is not None
        return TrimRange(
            start_seconds=payload.trim.start_seconds,
            end_seconds=payload.trim.start_seconds + payload.trim.duration_seconds,
        )

    assert payload.trim_frames is not None
    duration_seconds = payload.trim_frames.duration_frames / payload.output_fps
    return TrimRange(
        start_seconds=payload.trim_frames.start_seconds,
        end_seconds=payload.trim_frames.start_seconds + duration_seconds,
    )


def validate_request(trim: TrimRange, payload: ProcessVideoRequest, width: int, height: int, duration: float) -> None:
    crop = payload.crop

    if trim.end_seconds <= trim.start_seconds:
        raise ValueError("trim end must be greater than trim start")
    if trim.end_seconds > duration:
        raise ValueError("trim end exceeds video duration")

    if crop.x + crop.width > width:
        raise ValueError("crop width exceeds video bounds")
    if crop.y + crop.height > height:
        raise ValueError("crop height exceeds video bounds")
