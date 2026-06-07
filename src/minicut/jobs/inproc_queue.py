from __future__ import annotations

import threading
import uuid
from dataclasses import replace
from pathlib import Path

from minicut.domain.models import JobInfo, ProcessRequest
from minicut.domain.services import JobCoordinator, OutputNamingService, ProcessExecutor


class InProcessJobCoordinator(JobCoordinator):
    def __init__(self, executor: ProcessExecutor, naming: OutputNamingService) -> None:
        self._executor = executor
        self._naming = naming
        self._jobs: dict[str, JobInfo] = {}
        self._lock = threading.Lock()

    def submit(self, request: ProcessRequest) -> JobInfo:
        job_id = str(uuid.uuid4())
        info = JobInfo(id=job_id, state="queued", message="Job queued")
        with self._lock:
            self._jobs[job_id] = info

        worker = threading.Thread(target=self._run_job, args=(job_id, request), daemon=True)
        worker.start()
        return info

    def get(self, job_id: str) -> JobInfo | None:
        with self._lock:
            return self._jobs.get(job_id)

    def _run_job(self, job_id: str, request: ProcessRequest) -> None:
        self._set_job(job_id, state="running", message="Processing video")
        try:
            output_path = self._naming.reserve_output_path(request.source_path)
            result = self._executor.process(request=request, output_path=output_path)
            self._set_job(
                job_id,
                state="succeeded",
                message="Processing complete",
                result_path=result.output_path,
            )
        except Exception as exc:  # noqa: BLE001
            self._set_job(job_id, state="failed", message=str(exc))

    def _set_job(
        self,
        job_id: str,
        state: str,
        message: str,
        result_path: Path | None = None,
    ) -> None:
        with self._lock:
            current = self._jobs[job_id]
            self._jobs[job_id] = replace(
                current,
                state=state,
                message=message,
                result_path=result_path,
            )
