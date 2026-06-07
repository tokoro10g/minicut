from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from minicut.config import AppConfig


@dataclass(frozen=True)
class DiagnosticsResult:
    ok: bool
    messages: list[str]


def run_startup_diagnostics(config: AppConfig) -> DiagnosticsResult:
    messages: list[str] = []

    for binary in ("ffmpeg", "ffprobe"):
        if shutil.which(binary) is None:
            messages.append(f"Missing required executable: {binary}")

    if not config.workspace_dir.exists():
        messages.append(f"Workspace does not exist: {config.workspace_dir}")
    elif not config.workspace_dir.is_dir():
        messages.append(f"Workspace is not a directory: {config.workspace_dir}")

    try:
        config.output_dir.mkdir(parents=True, exist_ok=True)
        probe = config.output_dir / ".minicut_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except OSError as exc:
        messages.append(f"Output folder is not writable: {config.output_dir} ({exc})")

    return DiagnosticsResult(ok=not messages, messages=messages)
