from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from minicut.domain.models import VideoMetadata
from minicut.domain.services import DiscoveryService, ProbeService


@dataclass(frozen=True)
class SourceVideoSummary:
    name: str
    path: str
    processed_count: int


@dataclass(frozen=True)
class ProcessedPreview:
    exists: bool
    path: str | None = None
    name: str | None = None


@dataclass(frozen=True)
class MediaStats:
    path: str
    name: str
    duration_seconds: float
    width: int
    height: int
    codec_name: str | None
    format_name: str | None
    frame_rate: float | None
    size_bytes: int
    created_at: str
    modified_at: str


class MediaQueryService:
    def __init__(
        self,
        workspace_dir: Path,
        output_dir: Path,
        discovery: DiscoveryService,
        probe: ProbeService,
    ) -> None:
        self._workspace_dir = workspace_dir
        self._output_dir = output_dir
        self._discovery = discovery
        self._probe = probe

    def list_videos(self) -> list[SourceVideoSummary]:
        videos = self._discovery.list_videos()
        count_map = processed_count_map(self._output_dir)
        return [
            SourceVideoSummary(
                name=v.path.name,
                path=str(v.path),
                processed_count=count_map.get(v.path.stem, 0),
            )
            for v in videos
        ]

    def get_metadata(self, path: str) -> VideoMetadata:
        source = Path(path).resolve()
        if not is_workspace_file(source, self._workspace_dir):
            raise ValueError("Path must be in workspace directory")
        return self._probe.probe(source)

    def get_stats(self, path: str) -> MediaStats:
        source = Path(path).resolve()
        if not is_workspace_or_output_file(source, self._workspace_dir, self._output_dir):
            raise ValueError("Path must be in workspace or output directory")
        if not source.exists() or not source.is_file():
            raise FileNotFoundError("File not found")

        metadata = self._probe.probe(source)
        stat = source.stat()
        return build_media_stats(source, metadata, stat.st_size, stat.st_ctime, stat.st_mtime)

    def get_file_path(self, path: str) -> Path:
        source = Path(path).resolve()
        if not is_workspace_or_output_file(source, self._workspace_dir, self._output_dir):
            raise ValueError("Path must be in workspace or output directory")
        if not source.exists() or not source.is_file():
            raise FileNotFoundError("File not found")
        return source

    def get_processed_preview(self, path: str) -> ProcessedPreview:
        source = Path(path).resolve()
        if not is_workspace_file(source, self._workspace_dir):
            raise ValueError("Path must be in workspace directory")

        candidate = find_latest_processed_variant(source, self._output_dir)
        if candidate is None:
            return ProcessedPreview(exists=False)
        return ProcessedPreview(exists=True, path=str(candidate), name=candidate.name)

    def get_processed_videos(self, path: str) -> list[MediaStats]:
        source = Path(path).resolve()
        if not is_workspace_file(source, self._workspace_dir):
            raise ValueError("Path must be in workspace directory")

        variants = list_processed_variants(source, self._output_dir)
        items: list[MediaStats] = []
        for variant in variants:
            try:
                metadata = self._probe.probe(variant)
            except ValueError:
                continue
            stat = variant.stat()
            items.append(build_media_stats(variant, metadata, stat.st_size, stat.st_ctime, stat.st_mtime))
        return items

    def delete_processed_file(self, path: str) -> dict[str, object]:
        target = Path(path).resolve()
        if target.parent != self._output_dir:
            raise ValueError("Path must be in output directory")
        if not target.exists() or not target.is_file():
            raise FileNotFoundError("File not found")

        target.unlink()
        return {"deleted": True, "path": str(target)}


def is_workspace_file(path: Path, workspace_dir: Path) -> bool:
    return path.parent == workspace_dir


def is_workspace_or_output_file(path: Path, workspace_dir: Path, output_dir: Path) -> bool:
    return path.parent in {workspace_dir, output_dir}


def find_latest_processed_variant(source: Path, output_dir: Path) -> Path | None:
    variants = list_processed_variants(source, output_dir)
    return variants[0] if variants else None


def list_processed_variants(source: Path, output_dir: Path) -> list[Path]:
    pattern = re.compile(rf"^{re.escape(source.stem)}_processed(?:_(\d+))?\.[^.]+$")
    matches: list[tuple[int, float, Path]] = []
    for candidate in output_dir.glob(f"{source.stem}_processed*.*"):
        if not candidate.is_file():
            continue
        match = pattern.match(candidate.name)
        if match is None:
            continue
        suffix_index = int(match.group(1)) if match.group(1) is not None else 0
        matches.append((suffix_index, candidate.stat().st_mtime, candidate))

    if not matches:
        return []

    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [item[2] for item in matches]


def iso_utc(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def processed_count_map(output_dir: Path) -> dict[str, int]:
    pattern = re.compile(r"^(?P<stem>.+)_processed(?:_(\d+))?\.[^.]+$")
    counts: dict[str, int] = {}
    if not output_dir.exists() or not output_dir.is_dir():
        return counts

    for candidate in output_dir.iterdir():
        if not candidate.is_file():
            continue
        match = pattern.match(candidate.name)
        if match is None:
            continue
        stem = match.group("stem")
        counts[stem] = counts.get(stem, 0) + 1

    return counts


def build_media_stats(path: Path, metadata: VideoMetadata, size_bytes: int, created_at: float, modified_at: float) -> MediaStats:
    return MediaStats(
        path=str(path),
        name=path.name,
        duration_seconds=metadata.duration_seconds,
        width=metadata.width,
        height=metadata.height,
        codec_name=metadata.codec_name,
        format_name=metadata.format_name,
        frame_rate=metadata.frame_rate,
        size_bytes=size_bytes,
        created_at=iso_utc(created_at),
        modified_at=iso_utc(modified_at),
    )
