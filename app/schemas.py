from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class AudienceType(str, Enum):
    JUNIOR = "junior"
    SENIOR = "senior"
    FOUNDER = "founder"
    GENERAL = "general"


class WritingTone(str, Enum):
    ENGINEERING = "engineering"
    OPINIONATED = "opinionated"
    TUTORIAL = "tutorial"
    PUNCHY = "punchy"


class GeneratePayload(BaseModel):
    content: str = Field(..., min_length=15, description="Raw engineering notes, dump, or code snippet")
    topic_hint: Optional[str] = Field(None, description="Optional working title or context")
    audience: AudienceType = AudienceType.SENIOR
    tone: WritingTone = WritingTone.ENGINEERING
    preserve_code: bool = True


class FormattedContent(BaseModel):
    title: str
    blog_markdown: str
    linkedin_summary: str
    x_thread: List[str]
    bullet_summary: List[str]


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class TaskReceipt(BaseModel):
    task_id: str
    status: TaskStatus
    check_url: str


class TaskResult(BaseModel):
    task_id: str
    status: TaskStatus
    output: Optional[FormattedContent] = None
    error: Optional[str] = None


class HealthCheck(BaseModel):
    status: str
    environment: str
    model: str