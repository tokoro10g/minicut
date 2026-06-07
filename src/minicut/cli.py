from __future__ import annotations

import argparse
import webbrowser

import uvicorn

from minicut.app import create_app
from minicut.config import resolve_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Minicut local web app")
    parser.add_argument("--workspace", default=None, help="Workspace directory to scan")
    parser.add_argument(
        "--output-folder",
        default="processed",
        help="Output folder name created under workspace",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind")
    parser.add_argument(
        "--no-open-browser",
        action="store_true",
        help="Do not open browser on startup",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = resolve_config(
        workspace=args.workspace,
        output_folder_name=args.output_folder,
        host=args.host,
        port=args.port,
    )

    app = create_app(config)
    if not args.no_open_browser:
        webbrowser.open(f"http://{config.host}:{config.port}")

    uvicorn.run(app, host=config.host, port=config.port, log_level="info")


if __name__ == "__main__":
    main()
