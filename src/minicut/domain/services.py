from __future__ import annotations

from pathlib import Path
from typing import Protocol

from minicut.domain.models import JobInfo, ProcessRequest, ProcessResult, VideoFile, VideoMetadata


class DiscoveryService(Protocol):
    def list_videos(self) -> list[VideoFile]:
        raise NotImplementedError


class ProbeService(Protocol):
    def probe(self, path: Path) -> VideoMetadata:
        raise NotImplementedError


class OutputNamingService(Protocol):
    def reserve_output_path(self, source_path: Path) -> Path:
        raise NotImplementedError


class ProcessExecutor(Protocol):
    def process(self, request: ProcessRequest, output_path: Path) -> ProcessResult:
        raise NotImplementedError


class JobCoordinator(Protocol):
    def submit(self, request: ProcessRequest) -> JobInfo:
        raise NotImplementedError

    def get(self, job_id: str) -> JobInfo | None:
        raise NotImplementedError
