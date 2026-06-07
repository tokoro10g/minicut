# Minicut Design Document

## 1. Purpose

Minicut is a local-first browser application for dataset preprocessing. It provides trim and crop operations for videos while preserving originals and writing processed outputs into a dedicated output folder.

This document captures the current implementation so future work can extend the system without introducing monolithic coupling.

## 2. Product Scope (Current)

Implemented capabilities:

- Discover source videos from a workspace directory.
- Show processed-count badge for each source video.
- Preview original video and configure trim/crop settings.
- Trim by:
  - begin second + duration in seconds, or
  - begin second + duration in frames (based on output FPS).
- Force output FPS conversion (default 24 FPS).
- Run processing jobs via ffmpeg (crop + fps + re-encode).
- Display all processed outputs for the selected source.
- Preview processed output in-app.
- Delete processed output from output directory.
- Show detailed stats (original and processed) including fps, duration, resolution, codec, format, size, created/modified timestamps.

## 3. Non-Goals (Current)

Not currently implemented:

- Recursive workspace scanning.
- Distributed/background queue backend.
- Multi-user or remote deployment.
- Authentication/authorization.
- GPU encoder selection UI.
- Batch operations across multiple source videos in one submission.

## 4. Architecture Overview

### 4.1 Runtime topology

- Python FastAPI server (local process).
- Static frontend served by backend.
- ffprobe for media inspection.
- ffmpeg for processing.

### 4.2 Layering

- CLI/bootstrap layer: startup config and app launch.
- API layer: HTTP transport, validation boundaries.
- Domain layer: core models and service contracts.
- Infrastructure adapters: filesystem discovery, ffprobe parsing, ffmpeg execution, output naming.
- Job coordination: in-process asynchronous worker model.
- Frontend feature modules: workspace list, editor, jobs, shared API client.

### 4.3 Key design principles

- Keep adapters isolated so external dependencies (ffmpeg/ffprobe/fs) do not leak into API/business flow.
- Keep frontend behavior feature-centric and composable.
- Keep server local-first and path-restricted for safety.

## 5. Project Structure

- [pyproject.toml](pyproject.toml): package metadata, scripts, dependencies.
- [README.md](README.md): user setup/run instructions.
- [src/minicut/cli.py](src/minicut/cli.py): CLI argument parsing and server startup.
- [src/minicut/app.py](src/minicut/app.py): FastAPI app factory and dependency wiring.
- [src/minicut/config.py](src/minicut/config.py): runtime configuration model and resolution.
- [src/minicut/diagnostics.py](src/minicut/diagnostics.py): startup checks.
- [src/minicut/domain/models.py](src/minicut/domain/models.py): domain dataclasses.
- [src/minicut/domain/services.py](src/minicut/domain/services.py): service interfaces.
- [src/minicut/infra/fs_discovery.py](src/minicut/infra/fs_discovery.py): source video discovery.
- [src/minicut/infra/ffprobe_adapter.py](src/minicut/infra/ffprobe_adapter.py): metadata inspection.
- [src/minicut/infra/ffmpeg_adapter.py](src/minicut/infra/ffmpeg_adapter.py): processing execution.
- [src/minicut/infra/output_naming_fs.py](src/minicut/infra/output_naming_fs.py): output naming policy.
- [src/minicut/jobs/inproc_queue.py](src/minicut/jobs/inproc_queue.py): in-memory job coordinator.
- [src/minicut/api/routes_media.py](src/minicut/api/routes_media.py): media endpoints.
- [src/minicut/api/routes_jobs.py](src/minicut/api/routes_jobs.py): process job endpoints.
- [src/minicut/api/schemas.py](src/minicut/api/schemas.py): API request/response schemas.
- [src/minicut/static/index.html](src/minicut/static/index.html): page structure.
- [src/minicut/static/css/app.css](src/minicut/static/css/app.css): styling.
- [src/minicut/static/js/shared/api.js](src/minicut/static/js/shared/api.js): browser API client.
- [src/minicut/static/js/features/workspace/list.js](src/minicut/static/js/features/workspace/list.js): workspace list UI.
- [src/minicut/static/js/features/editor/editor.js](src/minicut/static/js/features/editor/editor.js): editor composition/orchestration layer.
- [src/minicut/static/js/features/editor/cropStage.js](src/minicut/static/js/features/editor/cropStage.js): crop overlay interactions and custom playback controls.
- [src/minicut/static/js/features/editor/processedVideos.js](src/minicut/static/js/features/editor/processedVideos.js): processed list rendering, preview selection, and delete workflow.
- [src/minicut/static/js/features/editor/stats.js](src/minicut/static/js/features/editor/stats.js): reusable stats table rendering.
- [src/minicut/static/js/features/editor/utils.js](src/minicut/static/js/features/editor/utils.js): lightweight formatting and numeric helpers.
- [src/minicut/static/js/features/jobs/jobs.js](src/minicut/static/js/features/jobs/jobs.js): process submission and polling.
- [src/minicut/static/js/main.js](src/minicut/static/js/main.js): module composition.

## 6. Data and Domain Model

Primary domain entities:

- VideoMetadata:
  - duration_seconds
  - width/height
  - codec_name
  - format_name
  - frame_rate
- TrimRange:
  - start_seconds
  - end_seconds (internal normalized form)
- CropRect:
  - x, y, width, height
- ProcessRequest:
  - source_path
  - trim
  - crop
  - output_fps
- JobInfo:
  - id, state, message, result_path

Trim inputs are normalized in API layer from transport forms to a single internal TrimRange.

## 7. Processing Pipeline

1. Client submits process payload with source path, trim mode, crop rect, output fps.
2. Server validates source path and trim/crop bounds against probed metadata.
3. Server normalizes trim to start/end seconds.
4. Job coordinator enqueues async worker.
5. Worker allocates output path from naming adapter.
6. ffmpeg adapter runs processing command.
7. Job state transitions to succeeded/failed.
8. Client polls job endpoint for completion.

Current ffmpeg strategy:

- Input seek/time window via -ss and -to.
- Video filter chain includes crop and fps conversion.
- Re-encode with libx264 + aac.

## 8. API Surface (Current)

Media endpoints:

- GET /api/media/videos
  - returns source videos + processed_count per item.
- GET /api/media/metadata
  - source metadata for workspace file.
- GET /api/media/stats
  - stats for workspace or output file.
- GET /api/media/file
  - stream file from workspace/output directories.
- GET /api/media/processed-preview
  - latest processed variant for source.
- GET /api/media/processed-videos
  - all processed variants for source with stats.
- DELETE /api/media/processed-file
  - remove processed file (output directory only).

Job endpoints:

- POST /api/jobs/process
  - submit processing job.
- GET /api/jobs/{job_id}
  - query job status/result.

## 9. Naming and Matching Rules

Output naming baseline:

- source_stem_processed.mp4
- source_stem_processed_1.mp4
- source_stem_processed_2.mp4
- ...

Processed variant matching is extension-agnostic for preview/list/count logic:

- source_stem_processed.<ext>
- source_stem_processed_N.<ext>

Selection ordering for "latest" processed preview:

- highest numeric suffix first, then latest modified time.

## 10. UI Design (Current)

### 10.1 Workspace column

- Source video list with processed count next to each filename.
- Source filename shown in red when processed count is 0.

### 10.2 Editor column

- Original video preview.
- Original stats table adjacent to original preview.
- Trim/crop controls and trim-mode toggling.
- Interactive crop overlay on original video:
  - draw new rectangle
  - move rectangle
  - edge/corner resize
  - dim unselected video area
- Custom playback controls for original preview (play/pause + scrub + time readout).
- Trim preview actions:
  - preview selected range
  - seek begin
  - seek end
- Processed videos table:
  - Name, FPS, Duration, Size, Modified, Actions
  - row actions: Preview, Open, Delete
- Processed preview panel under processed videos list:
  - processed video player
  - processed stats table

### 10.4 Frontend Editor Module Split

- `editor.js` coordinates state transitions and delegates behavior to focused modules.
- `cropStage.js` owns crop geometry, pointer interactions, overlay rendering, and playback UI sync.
- `processedVideos.js` owns processed-row table actions and preview panel state.
- `stats.js` renders structured stats tables used by both original and processed panels.
- `utils.js` contains shared helpers (`clamp`, byte/date formatting).

This split keeps feature behavior equivalent while reducing change risk by isolating concerns.

### 10.3 Process column

- Process action button.
- Payload preview.
- Job status updates.

## 11. Security and Safety Constraints

Current protections:

- File read endpoint restricted to workspace/output directories.
- Metadata/stats endpoints restricted to workspace/output directories as appropriate.
- Process submit path restricted to workspace directory.
- Delete endpoint restricted to output directory.

Rationale:

- Prevent arbitrary filesystem access/deletion through API query parameters.

## 12. Diagnostics and Validation

Startup diagnostics:

- ffmpeg and ffprobe presence.
- workspace validity.
- output directory writable.

Automated tests currently cover:

- output naming behavior.
- processed preview lookup and variant ordering.
- processed count mapping.
- trim/crop request validation and trim normalization.
- ffprobe frame-rate parsing.

See [tests](tests) for current test files.

## 13. Extension Points

Backend extension candidates:

- Replace in-process queue with external queue adapter.
- Support configurable encoding profiles and codec targets.
- Add recursive discovery mode.
- Add batch process endpoint (multi-source submission).

Frontend extension candidates:

- Sortable processed-videos table headers.
- Side-by-side original vs processed compare metrics.
- Keyboard shortcuts for trim preview and seeking.
- Live timeline overlay for trim window.

## 14. Known Limitations

- Processing currently re-encodes to H.264/AAC path in ffmpeg adapter.
- Large processed lists may require pagination in future.
- File timestamps use platform stat values (ctime semantics vary by OS).
- No persistent job store across restarts.

## 15. Operational Notes

Run locally:

1. uv sync
2. uv run minicut --workspace /path/to/videos

Default behavior:

- Output folder is a sibling subfolder under workspace (default processed).
- Original files are preserved.

---

This document should be updated whenever API contracts, naming rules, or UI information architecture are changed.
