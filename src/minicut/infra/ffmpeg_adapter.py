from __future__ import annotations

import subprocess
from pathlib import Path

from minicut.domain.models import ProcessRequest, ProcessResult


class FfmpegProcessExecutor:
    def process(self, request: ProcessRequest, output_path: Path) -> ProcessResult:
        trim = request.trim
        crop = request.crop
        filter_chain = f"crop={crop.width}:{crop.height}:{crop.x}:{crop.y},fps={request.output_fps:.6f}"

        command = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{trim.start_seconds:.3f}",
            "-to",
            f"{trim.end_seconds:.3f}",
            "-i",
            str(request.source_path),
            "-vf",
            filter_chain,
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(output_path),
        ]

        run = subprocess.run(command, capture_output=True, text=True, check=False)
        if run.returncode != 0:
            raise ValueError(run.stderr.strip() or "ffmpeg failed")

        return ProcessResult(output_path=output_path)
