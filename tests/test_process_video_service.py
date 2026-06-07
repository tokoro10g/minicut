from __future__ import annotations

from pathlib import Path

import pytest

from minicut.api.schemas import CropRectRequest, ProcessVideoRequest, TrimRequest
from minicut.application.process_video_service import ProcessVideoService
from minicut.domain.models import JobInfo, ProcessRequest, VideoMetadata


class StubProbe:
    def __init__(self, metadata: VideoMetadata) -> None:
        self._metadata = metadata

    def probe(self, path: Path) -> VideoMetadata:
        return self._metadata


class StubJobs:
    def __init__(self) -> None:
        self.last_request: ProcessRequest | None = None

    def submit(self, request: ProcessRequest) -> JobInfo:
        self.last_request = request
        return JobInfo(id='job-1', state='queued', message='Job queued')

    def get(self, job_id: str) -> JobInfo | None:
        return None


def test_submit_builds_process_request_and_submits_job(tmp_path: Path) -> None:
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    source = workspace / 'clip.mp4'
    source.write_text('x', encoding='utf-8')

    probe = StubProbe(
        VideoMetadata(
            duration_seconds=10.0,
            width=1920,
            height=1080,
            codec_name='h264',
            format_name='mov,mp4,m4a,3gp,3g2,mj2',
            frame_rate=30.0,
        )
    )
    jobs = StubJobs()
    service = ProcessVideoService(workspace_dir=workspace, probe=probe, jobs=jobs)

    payload = ProcessVideoRequest(
        source_path=str(source),
        trim=TrimRequest(start_seconds=1.5, duration_seconds=2.0),
        crop=CropRectRequest(x=10, y=20, width=300, height=200),
        output_fps=24.0,
    )

    job = service.submit(payload)

    assert job.id == 'job-1'
    assert jobs.last_request is not None
    assert jobs.last_request.source_path == source.resolve()
    assert jobs.last_request.trim.start_seconds == pytest.approx(1.5)
    assert jobs.last_request.trim.end_seconds == pytest.approx(3.5)
    assert jobs.last_request.crop.x == 10
    assert jobs.last_request.crop.y == 20
    assert jobs.last_request.crop.width == 300
    assert jobs.last_request.crop.height == 200
    assert jobs.last_request.output_fps == pytest.approx(24.0)


def test_submit_rejects_source_outside_workspace(tmp_path: Path) -> None:
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    outside = tmp_path / 'outside.mp4'
    outside.write_text('x', encoding='utf-8')

    probe = StubProbe(
        VideoMetadata(
            duration_seconds=10.0,
            width=640,
            height=360,
            codec_name=None,
            format_name=None,
            frame_rate=None,
        )
    )
    jobs = StubJobs()
    service = ProcessVideoService(workspace_dir=workspace, probe=probe, jobs=jobs)

    payload = ProcessVideoRequest(
        source_path=str(outside),
        trim=TrimRequest(start_seconds=0.0, duration_seconds=1.0),
        crop=CropRectRequest(x=0, y=0, width=100, height=100),
    )

    with pytest.raises(ValueError, match='Path must be in workspace directory'):
        service.submit(payload)


def test_submit_rejects_invalid_crop_bounds(tmp_path: Path) -> None:
    workspace = tmp_path / 'workspace'
    workspace.mkdir()
    source = workspace / 'clip.mp4'
    source.write_text('x', encoding='utf-8')

    probe = StubProbe(
        VideoMetadata(
            duration_seconds=10.0,
            width=640,
            height=360,
            codec_name='h264',
            format_name='mp4',
            frame_rate=30.0,
        )
    )
    jobs = StubJobs()
    service = ProcessVideoService(workspace_dir=workspace, probe=probe, jobs=jobs)

    payload = ProcessVideoRequest(
        source_path=str(source),
        trim=TrimRequest(start_seconds=0.0, duration_seconds=1.0),
        crop=CropRectRequest(x=600, y=0, width=100, height=100),
    )

    with pytest.raises(ValueError, match='crop width exceeds video bounds'):
        service.submit(payload)
