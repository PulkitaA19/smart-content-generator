from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.schemas import FormattedContent

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "model" in data


def test_task_not_found():
    response = client.get("/api/v1/content/tasks/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_submit_async_task_flow():
    mock_output = FormattedContent(
        title="Mock Title",
        blog_markdown="## Heading\nTest content",
        linkedin_summary="Test summary #tech",
        x_thread=["1/2 Tweet 1", "2/2 Tweet 2"],
        bullet_summary=["Key takeaway 1", "Key takeaway 2"]
    )

    with patch("app.main.pipeline.run_generation", return_value=mock_output):
        payload = {
            "content": "Redis 7.2 engine switch with 16384 cluster hash slots. P99 latency dropped from 45ms to 8ms.",
            "topic_hint": "Redis Migration",
            "audience": "senior",
            "tone": "engineering"
        }
        response = client.post("/api/v1/content/generate", json=payload)
        assert response.status_code == 202
        res_data = response.json()
        assert "task_id" in res_data
        assert res_data["status"] == "queued"

        # Poll immediately to verify task receipt endpoint
        poll_res = client.get(res_data["check_url"])
        assert poll_res.status_code == 200
        assert poll_res.json()["status"] in ["queued", "running", "success"]