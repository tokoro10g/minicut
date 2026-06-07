from __future__ import annotations

from pathlib import Path

from minicut.domain.models import VideoFile

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}


class LocalFsDiscoveryService:
    def __init__(self, workspace_dir: Path) -> None:
        self._workspace_dir = workspace_dir

    def list_videos(self) -> list[VideoFile]:
        videos: list[VideoFile] = []
        for child in sorted(self._workspace_dir.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_file():
                continue
            if child.suffix.lower() not in VIDEO_EXTENSIONS:
                continue
            videos.append(VideoFile(path=child.resolve()))
        return videos
