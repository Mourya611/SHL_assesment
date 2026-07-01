# SHL Assessment Recommender

This project exposes the two endpoints required by the assignment:

- `GET /health`
- `POST /chat`

## Run

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Request

```json
{
  "messages": [
    {
      "role": "user",
      "content": "Hiring a Java developer who works with stakeholders"
    },
    {
      "role": "assistant",
      "content": "Sure. What is seniority level?"
    },
    {
      "role": "user",
      "content": "Mid-level, around 4 years"
    }
  ]
}
```

## Response

```json
{
  "reply": "Here is a grounded shortlist of 5 SHL assessments for mid-professional needs around java. I prioritized catalog items that best match the role, level, and stated constraints.",
  "recommendations": [
    {
      "name": "Java 8 (New)",
      "url": "https://www.shl.com/products/product-catalog/view/java-8-new/",
      "test_type": "K"
    }
  ],
  "end_of_conversation": false
}
```

## Notes

- The service is stateless. Each `/chat` call reads the full conversation history from `messages`.
- Recommendations are always limited to catalog URLs loaded from the provided SHL workbook XML.
- The app refuses off-topic legal or compensation requests and prompt-injection attempts.
