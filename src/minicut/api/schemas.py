from __future__ import annotations

from pydantic import BaseModel, Field


class VideoFileResponse(BaseModel):
    name: str
    path: str
    processed_count: int = 0


class VideoMetadataResponse(BaseModel):
    duration_seconds: float
    width: int
    height: int
    codec_name: str | None
    format_name: str | None
    frame_rate: float | None = None


class MediaStatsResponse(BaseModel):
    path: str
    name: str
    duration_seconds: float
    width: int
    height: int
    codec_name: str | None
    format_name: str | None
    frame_rate: float | None = None
    size_bytes: int
    created_at: str
    modified_at: str


class ProcessedVideoPreviewResponse(BaseModel):
    exists: bool
    path: str | None = None
    name: str | None = None


class CropRectRequest(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class TrimRequest(BaseModel):
    start_seconds: float = Field(ge=0)
    duration_seconds: float = Field(gt=0)


class TrimFramesRequest(BaseModel):
    start_seconds: float = Field(ge=0)
    duration_frames: int = Field(gt=0)


class ProcessVideoRequest(BaseModel):
    source_path: str
    trim: TrimRequest | None = None
    trim_frames: TrimFramesRequest | None = None
    crop: CropRectRequest
    output_fps: float = Field(default=24.0, gt=0)


class JobResponse(BaseModel):
    id: str
    state: str
    message: str
    result_path: str | None = None


class ErrorResponse(BaseModel):
    detail: str
