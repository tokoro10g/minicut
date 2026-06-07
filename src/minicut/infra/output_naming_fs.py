from __future__ import annotations

from pathlib import Path


class FsOutputNamingService:
    def __init__(self, output_dir: Path) -> None:
        self._output_dir = output_dir
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def reserve_output_path(self, source_path: Path) -> Path:
        stem = source_path.stem
        candidate = self._output_dir / f"{stem}_processed.mp4"
        if not candidate.exists():
            return candidate

        index = 1
        while True:
            next_candidate = self._output_dir / f"{stem}_processed_{index}.mp4"
            if not next_candidate.exists():
                return next_candidate
            index += 1
