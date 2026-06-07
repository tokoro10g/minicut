import pytest

from minicut.api.routes_jobs import _normalize_trim, _validate_request
from minicut.api.schemas import CropRectRequest, ProcessVideoRequest, TrimRequest


def make_payload(start: float, duration: float, x: int, y: int, w: int, h: int) -> ProcessVideoRequest:
    return ProcessVideoRequest(
        source_path="/tmp/demo.mp4",
        trim=TrimRequest(start_seconds=start, duration_seconds=duration),
        crop=CropRectRequest(x=x, y=y, width=w, height=h),
    )


def test_validate_request_rejects_invalid_trim() -> None:
    payload = make_payload(9.5, 1.0, 0, 0, 100, 100)
    trim = _normalize_trim(payload)
    with pytest.raises(ValueError):
        _validate_request(trim, payload, width=1920, height=1080, duration=10.0)


def test_validate_request_rejects_invalid_crop() -> None:
    payload = make_payload(1.0, 3.0, 1900, 0, 50, 50)
    trim = _normalize_trim(payload)
    with pytest.raises(ValueError):
        _validate_request(trim, payload, width=1920, height=1080, duration=10.0)


def test_validate_request_accepts_in_bounds() -> None:
    payload = make_payload(1.0, 3.0, 10, 10, 100, 100)
    trim = _normalize_trim(payload)
    _validate_request(trim, payload, width=1920, height=1080, duration=10.0)


def test_normalize_trim_from_frames_uses_output_fps() -> None:
    payload = ProcessVideoRequest(
        source_path="/tmp/demo.mp4",
        trim_frames={"start_seconds": 1.0, "duration_frames": 48},
        crop=CropRectRequest(x=0, y=0, width=100, height=100),
        output_fps=24.0,
    )
    trim = _normalize_trim(payload)
    assert trim.start_seconds == pytest.approx(1.0)
    assert trim.end_seconds == pytest.approx(3.0)


def test_normalize_trim_requires_one_mode() -> None:
    payload = ProcessVideoRequest(
        source_path="/tmp/demo.mp4",
        crop=CropRectRequest(x=0, y=0, width=100, height=100),
    )
    with pytest.raises(ValueError):
        _normalize_trim(payload)


def test_process_request_defaults_output_fps_to_24() -> None:
    payload = ProcessVideoRequest(
        source_path="/tmp/demo.mp4",
        trim=TrimRequest(start_seconds=0.0, duration_seconds=1.0),
        crop=CropRectRequest(x=0, y=0, width=100, height=100),
    )
    assert payload.output_fps == pytest.approx(24.0)
