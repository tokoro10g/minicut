from __future__ import annotations

from pathlib import Path

import pytest

from minicut.application.media_query_service import MediaQueryService
from minicut.domain.models import VideoFile, VideoMetadata


class StubDiscovery:
    def __init__(self, paths: list[Path]) -> None:
        self._paths = paths

    def list_videos(self) -> list[VideoFile]:
        return [VideoFile(path=p) for p in self._paths]


class StubProbe:
    def __init__(self, metadata: VideoMetadata) -> None:
        self._metadata = metadata

    def probe(self, path: Path) -> VideoMetadata:
        return self._metadata


def test_list_videos_includes_processed_count(tmp_path: Path) -> None:
    workspace = tmp_path / 'workspace'
    output = workspace / 'processed'
    workspace.mkdir()
    output.mkdir()

    clip = workspace / 'clip.mp4'
    other = workspace / 'other.mov'
    clip.write_text('a', encoding='utf-8')
    other.write_text('b', encoding='utf-8')

    (output / 'clip_processed.mp4').write_text('x', encoding='utf-8')
    (output / 'clip_processed_1.webm').write_text('y', encoding='utf-8')
    (output / 'other_processed.mp4').write_text('z', encoding='utf-8')

    service = MediaQueryService(
        workspace_dir=workspace,
        output_dir=output,
        discovery=StubDiscovery([clip, other]),
        probe=StubProbe(
            VideoMetadata(
                duration_seconds=1.0,
                width=100,
                height=100,
                codec_name='h264',
                format_name='mp4',
                frame_rate=24.0,
            )
        ),
    )

    items = service.list_videos()
    by_name = {item.name: item.processed_count for item in items}
    assert by_name['clip.mp4'] == 2
    assert by_name['other.mov'] == 1


def test_delete_processed_file_enforces_output_dir(tmp_path: Path) -> None:
    workspace = tmp_path / 'workspace'
    output = workspace / 'processed'
    workspace.mkdir()
    output.mkdir()

    source = workspace / 'clip.mp4'
    source.write_text('a', encoding='utf-8')

    service = MediaQueryService(
        workspace_dir=workspace,
        output_dir=output,
        discovery=StubDiscovery([source]),
        probe=StubProbe(
            VideoMetadata(
                duration_seconds=1.0,
                width=100,
                height=100,
                codec_name='h264',
                format_name='mp4',
                frame_rate=24.0,
            )
        ),
    )

    with pytest.raises(ValueError, match='Path must be in output directory'):
        service.delete_processed_file(str(source))
