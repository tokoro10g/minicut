from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

JobState = Literal["queued", "running", "succeeded", "failed"]


@dataclass(frozen=True)
class VideoFile:
    path: Path


@dataclass(frozen=True)
class VideoMetadata:
    duration_seconds: float
    width: int
    height: int
    codec_name: str | None
    format_name: str | None
    frame_rate: float | None = None


@dataclass(frozen=True)
class TrimRange:
    start_seconds: float
    end_seconds: float


@dataclass(frozen=True)
class CropRect:
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class ProcessRequest:
    source_path: Path
    trim: TrimRange
    crop: CropRect
    output_fps: float = 24.0


@dataclass(frozen=True)
class ProcessResult:
    output_path: Path


@dataclass(frozen=True)
class JobInfo:
    id: str
    state: JobState
    message: str
    result_path: Path | None = None
