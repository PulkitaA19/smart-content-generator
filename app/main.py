import os
import uuid
from fastapi import FastAPI, BackgroundTasks, UploadFile, File, Form, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import settings
from app.logger import log
from app.schemas import (
    GeneratePayload,
    TaskReceipt,
    TaskResult,
    TaskStatus,
    HealthCheck,
    AudienceType,
    WritingTone
)
from app.services import ContentPipeline, parse_uploaded_file
from app.tasks import jobs

app = FastAPI(
    title="Developer Content Engine",
    description="Asynchronous note-to-markdown & social generation service powered by Groq",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = ContentPipeline()

# Mount the static directory so assets and HTML are accessible
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


def _async_worker(task_id: str, payload: GeneratePayload):
    """Background task runner that updates the task tracker."""
    jobs.start(task_id)
    log.info(f"Worker started task [{task_id}]")
    try:
        result = pipeline.run_generation(payload)
        jobs.complete(task_id, result)
        log.info(f"Worker completed task [{task_id}] successfully")
    except Exception as err:
        log.error(f"Worker failed task [{task_id}]: {err}")
        jobs.fail(task_id, str(err))


@app.get("/", include_in_schema=False)
def serve_home():
    """Serves the interactive single-page application."""
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "DevContent Studio API running. Visit /docs for Swagger UI."}


@app.get("/health", response_model=HealthCheck, tags=["Monitoring"])
def health_endpoint():
    """DevOps health check endpoint for container probes and load balancers."""
    return HealthCheck(
        status="healthy",
        environment=settings.APP_ENV,
        model=settings.GROQ_MODEL
    )


@app.post(
    "/api/v1/content/generate",
    response_model=TaskReceipt,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Content Engine"]
)
def queue_content_generation(payload: GeneratePayload, bg: BackgroundTasks):
    """Submits raw text for generation and returns receipt in under 50ms."""
    task_id = str(uuid.uuid4())
    jobs.register(task_id)
    bg.add_task(_async_worker, task_id, payload)

    return TaskReceipt(
        task_id=task_id,
        status=TaskStatus.QUEUED,
        check_url=f"/api/v1/content/tasks/{task_id}"
    )


@app.post(
    "/api/v1/content/upload",
    response_model=TaskReceipt,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Content Engine"]
)
async def queue_file_generation(
        bg: BackgroundTasks,
        file: UploadFile = File(...),
        topic_hint: str = Form(None),
        audience: AudienceType = Form(AudienceType.SENIOR),
        tone: WritingTone = Form(WritingTone.ENGINEERING)
):
    """Parses uploaded file and triggers background generation."""
    extracted = await parse_uploaded_file(file)
    payload = GeneratePayload(
        content=extracted,
        topic_hint=topic_hint,
        audience=audience,
        tone=tone
    )
    task_id = str(uuid.uuid4())
    jobs.register(task_id)
    bg.add_task(_async_worker, task_id, payload)

    return TaskReceipt(
        task_id=task_id,
        status=TaskStatus.QUEUED,
        check_url=f"/api/v1/content/tasks/{task_id}"
    )


@app.get(
    "/api/v1/content/tasks/{task_id}",
    response_model=TaskResult,
    tags=["Content Engine"]
)
def get_task_status(task_id: str):
    """Fetches generation status or completed payload."""
    res = jobs.fetch(task_id)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task '{task_id}' not found."
        )
    return res