from fastapi.testclient import TestClient

import main


def run() -> None:
    client = TestClient(main.app)
    print("HEALTH", client.get("/health").status_code, client.get("/health").json())

    clarify_payload = {
        "messages": [
            {
                "role": "user",
                "content": "Need assessments for a developer",
            }
        ]
    }
    clarify_response = client.post("/chat", json=clarify_payload)
    print("CLARIFY", clarify_response.status_code, clarify_response.json())

    recommend_payload = {
        "messages": [
            {
                "role": "user",
                "content": "Hiring a Java developer who works with stakeholders",
            },
            {
                "role": "assistant",
                "content": "Sure. What is seniority level?",
            },
            {
                "role": "user",
                "content": "Mid-level, around 4 years",
            },
        ]
    }
    recommend_response = client.post("/chat", json=recommend_payload)
    print("RECOMMEND", recommend_response.status_code, recommend_response.json())


if __name__ == "__main__":
    run()
