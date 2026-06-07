from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    workspace_dir: Path
    output_folder_name: str = "processed"
    host: str = "127.0.0.1"
    port: int = 8765

    @property
    def output_dir(self) -> Path:
        return self.workspace_dir / self.output_folder_name


def resolve_config(
    workspace: str | None,
    output_folder_name: str,
    host: str,
    port: int,
) -> AppConfig:
    workspace_dir = Path(workspace).resolve() if workspace else Path.cwd().resolve()
    return AppConfig(
        workspace_dir=workspace_dir,
        output_folder_name=output_folder_name,
        host=host,
        port=port,
    )
