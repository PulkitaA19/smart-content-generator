import json
from fastapi import UploadFile, HTTPException
from openai import OpenAI
from pydantic import ValidationError

from app.config import settings
from app.logger import log
from app.prompts import SYSTEM_INSTRUCTIONS, make_user_prompt
from app.schemas import GeneratePayload, FormattedContent

ALLOWED_EXTENSIONS = {".txt", ".md", ".py", ".sh", ".json", ".log"}

class ContentPipeline:
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url=settings.GROQ_BASE_URL
        )
        self.model = settings.GROQ_MODEL

    def run_generation(self, payload: GeneratePayload) -> FormattedContent:
        user_prompt = make_user_prompt(
            text=payload.content,
            audience=payload.audience.value,
            tone=payload.tone.value,
            hint=payload.topic_hint,
            keep_code=payload.preserve_code
        )

        log.info(f"Calling Groq LLM [model={self.model}]")
        try:
            res = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_INSTRUCTIONS},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            raw = res.choices[0].message.content
            if not raw:
                raise ValueError("Empty body returned from Groq inference API")

            data = json.loads(raw)
            return FormattedContent(**data)

        except (ValidationError, json.JSONDecodeError) as parse_err:
            log.error(f"Failed to validate LLM response structure: {parse_err}")
            raise RuntimeError(f"Structured validation failed: {str(parse_err)}")
        except Exception as e:
            log.error(f"Inference pipeline execution error: {e}")
            raise e


async def parse_uploaded_file(file: UploadFile) -> str:
    name = file.filename or "unknown"
    ext = "." + name.split(".")[-1].lower() if "." in name else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{ext}'. Use one of: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file has 0 bytes.")

    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return raw_bytes.decode("latin-1")