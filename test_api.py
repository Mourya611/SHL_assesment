from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_clarifies_when_context_is_missing() -> None:
    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "Need assessments for a developer"}]},
    )
    body = response.json()
    assert response.status_code == 200
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is False


def test_chat_recommends_with_enough_context() -> None:
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "Hiring a Java developer who works with stakeholders"},
                {"role": "assistant", "content": "Sure. What is seniority level?"},
                {"role": "user", "content": "Mid-level, around 4 years"},
            ]
        },
    )
    body = response.json()
    assert response.status_code == 200
    assert 1 <= len(body["recommendations"]) <= 10
    assert all(item["url"].startswith("https://www.shl.com/") for item in body["recommendations"])
