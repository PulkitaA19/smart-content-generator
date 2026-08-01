from datetime import datetime
from typing import Dict, Optional
from app.schemas import TaskStatus, TaskResult, FormattedContent

class JobTracker:
    def __init__(self):
        self._jobs: Dict[str, dict] = {}

    def register(self, task_id: str) -> None:
        self._jobs[task_id] = {
            "status": TaskStatus.QUEUED,
            "output": None,
            "error": None,
            "created_at": datetime.utcnow()
        }

    def start(self, task_id: str) -> None:
        if task_id in self._jobs:
            self._jobs[task_id]["status"] = TaskStatus.RUNNING

    def complete(self, task_id: str, output: FormattedContent) -> None:
        if task_id in self._jobs:
            self._jobs[task_id]["status"] = TaskStatus.SUCCESS
            self._jobs[task_id]["output"] = output

    def fail(self, task_id: str, err: str) -> None:
        if task_id in self._jobs:
            self._jobs[task_id]["status"] = TaskStatus.FAILED
            self._jobs[task_id]["error"] = err

    def fetch(self, task_id: str) -> Optional[TaskResult]:
        job = self._jobs.get(task_id)
        if not job:
            return None
        return TaskResult(
            task_id=task_id,
            status=job["status"],
            output=job["output"],
            error=job["error"]
        )

jobs = JobTracker()