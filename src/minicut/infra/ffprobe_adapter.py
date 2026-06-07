from __future__ import annotations

import json
import subprocess
from pathlib import Path

from minicut.domain.models import VideoMetadata


class FfprobeProbeService:
    def probe(self, path: Path) -> VideoMetadata:
        command = [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(path),
        ]
        run = subprocess.run(command, capture_output=True, text=True, check=False)
        if run.returncode != 0:
            raise ValueError(run.stderr.strip() or "ffprobe failed")

        payload = json.loads(run.stdout)
        streams = payload.get("streams", [])
        format_info = payload.get("format", {})

        video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        if video_stream is None:
            raise ValueError("No video stream found")

        duration_text = format_info.get("duration")
        duration = float(duration_text) if duration_text else 0.0

        return VideoMetadata(
            duration_seconds=duration,
            width=int(video_stream.get("width", 0)),
            height=int(video_stream.get("height", 0)),
            codec_name=video_stream.get("codec_name"),
            format_name=format_info.get("format_name"),
            frame_rate=_parse_frame_rate(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate")),
        )


def _parse_frame_rate(value: str | None) -> float | None:
    if not value:
        return None
    if "/" in value:
        left, right = value.split("/", 1)
        try:
            numerator = float(left)
            denominator = float(right)
        except ValueError:
            return None
        if denominator == 0:
            return None
        return numerator / denominator

    try:
        return float(value)
    except ValueError:
        return None
