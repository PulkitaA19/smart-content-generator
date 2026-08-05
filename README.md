# Smart Technical Blog & Social Content Generator (DevContent Studio) ✍️

Turn rough developer notes, debug logs, and code files into a ready-to-publish **blog post**, **LinkedIn update**, and **X/Twitter thread** in one click. Built with FastAPI and Groq (Llama 3.3 70B).

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-e92063)
![Docker](https://img.shields.io/badge/Docker-multi--stage-2496ED)

---

## 📌 Why I Built This

Developers write notes, logs, and architecture decisions every day, but turning them into readable posts takes time. On top of that, LLM APIs can take 3–8 seconds to respond, which can cause HTTP timeouts if the server simply waits.

This project solves both problems:

1. **Content:** Converts messy notes or files (`.md`, `.py`, `.sh`, `.log`, `.txt`) into four formats at once, while keeping code snippets exactly as written.
2. **Backend:** Separates the HTTP request from the LLM call using background tasks, so the API replies in **under 50 ms** and the client polls for the result.

---

## ✨ Features

- Generates a **Markdown blog post**, **LinkedIn summary**, **X/Twitter thread**, and **key takeaways** in one request
- Paste text or upload a file (`.md`, `.py`, `.sh`, `.log`, `.txt`)
- Choose the **audience** (junior, senior, founder) and **tone**
- Preserves code syntax in the output
- Non-blocking API: returns `202 Accepted` immediately and runs generation in the background
- Strict JSON output validation with **Pydantic V2**
- Simple web UI with live polling, Markdown preview, tabs, and copy-to-clipboard
- Structured logging, `/health` endpoint, and offline tests
- Multi-stage Docker image running as a non-root user

---

## 🛠️ Tech Stack

| Area | Technology |
| --- | --- |
| Backend | Python 3.11, FastAPI, Uvicorn |
| LLM | Groq API (`llama-3.3-70b-versatile`) via the OpenAI Python SDK |
| Validation / Config | Pydantic V2, pydantic-settings |
| Frontend | Vanilla HTML, CSS, JavaScript, marked.js |
| Testing | pytest, `unittest.mock` |
| DevOps | Docker (multi-stage build), Docker HEALTHCHECK |

---

## 🔄 How It Works

```text
[Browser UI / API Client]
       │
       ├── 1. POST /api/v1/content/generate  (or /upload)
       ▼
[FastAPI] ──► creates UUID, saves job as "queued"
       │
       ├──► returns 202 Accepted + check_url  (< 50 ms)
       │
       └──► starts background worker
                  ├── 2. status → "running"
                  ├── 3. calls Groq API (JSON mode, temperature 0.2)
                  ├── 4. validates the response with Pydantic
                  └── 5. status → "success" or "failed"

[Client] ──► GET /api/v1/content/tasks/{task_id}  every 1s until done
```

1. The client sends text or a file. For uploads, the file extension is checked and the content is decoded (`utf-8`, with `latin-1` as a fallback).
2. The server creates a task ID, stores it as `queued`, and returns `202 Accepted` right away.
3. A background worker calls the Groq API with `temperature=0.2` and JSON output mode.
4. The response is parsed into a Pydantic model. If a field is missing or wrong, the job is marked `failed` with a clear error.
5. The frontend polls the task endpoint every second and renders the results once the status is `success`.

---

## 📁 Project Structure

```text
.
├── app/
│   ├── main.py        # Routes, CORS, static files
│   ├── config.py      # Environment settings (pydantic-settings)
│   ├── schemas.py     # Enums and Pydantic models
│   ├── prompts.py     # System prompt and dynamic user prompt
│   ├── services.py    # Groq client and file parsing
│   ├── tasks.py       # In-memory JobTracker
│   ├── logger.py      # Logging setup
│   └── static/
│       └── index.html # Web UI
├── tests/
│   └── test_api.py    # Offline API tests (mocked LLM)
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- A free [Groq API key](https://console.groq.com/)

### Run Locally

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env            # then add your GROQ_API_KEY

# 5. Start the server
uvicorn app.main:app --reload
```

Open **http://localhost:8000** in your browser.

### Run with Docker

```bash
docker build -t devcontent-studio .
docker run -p 8000:8000 --env-file .env devcontent-studio
```

---

## ⚙️ Environment Variables

| Variable | Description | Example |
| --- | --- | --- |
| `GROQ_API_KEY` | Your Groq API key | `gsk_xxxxx` |
| `GROQ_MODEL` | Model name | `llama-3.3-70b-versatile` |
| `GROQ_BASE_URL` | OpenAI-compatible endpoint | `https://api.groq.com/openai/v1` |
| `LOG_LEVEL` | Logging level | `INFO` |

> Never commit your `.env` file. Only `.env.example` should be in the repo.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/content/generate` | Submit raw text, returns `202` with a task ID |
| `POST` | `/api/v1/content/upload` | Upload a file (multipart), returns `202` with a task ID |
| `GET` | `/api/v1/content/tasks/{task_id}` | Get task status and result |

Task status values: `queued` → `running` → `success` / `failed`

### Example

```bash
curl -X POST http://localhost:8000/api/v1/content/generate \
  -H "Content-Type: application/json" \
  -d '{"text": "Fixed a Docker build error by pinning the base image...", "audience": "junior", "tone": "casual"}'
```

Response:

```json
{
  "task_id": "b3f1c2d4-...",
  "status": "queued",
  "check_url": "/api/v1/content/tasks/b3f1c2d4-..."
}
```

> Field names and enum values may differ slightly. Check `app/schemas.py` or the interactive docs at `/docs` for the exact request format.

---

## 🧠 Design Decisions

- **Groq through the OpenAI SDK:** Groq is OpenAI-compatible, so switching to OpenAI, Together, or a local Ollama server only needs a change in `GROQ_BASE_URL` and `GROQ_MODEL`. No code changes.
- **`temperature=0.2`:** Keeps code snippets and JSON structure stable while still allowing tone changes for different audiences.
- **Background tasks + polling:** Avoids HTTP timeouts during slow LLM calls and keeps the API responsive.
- **Pydantic validation:** Bad or incomplete LLM output is caught early instead of reaching the user.
- **Multi-stage, non-root Docker image:** Smaller final image and better security.

---

## ⚠️ Current Limitations & Future Improvements

- Jobs are stored **in memory**, so they are lost if the server restarts, and multiple Uvicorn workers do not share state.
- **Planned:** Replace `JobTracker` with **Redis** (with a 24-hour TTL) and move the worker to **Celery** or **ARQ**.
- **Planned:** Add user authentication, rate limiting, and more output formats.

---

## 🧪 Running Tests

```bash
pytest
```

Tests cover `/health`, 404 handling for unknown task IDs, and the async queue flow. The LLM call is mocked, so tests run offline and use no API credits.

---

## 👩‍💻 Pulkita Agrawal

[GitHub](https://github.com/PulkitaA19) |
[LinkedIn](www.linkedin.com/in/pulkitaagrawal319)

---
