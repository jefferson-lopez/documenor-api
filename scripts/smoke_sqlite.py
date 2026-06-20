from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from main import app

embedding = [0.001] * 1536

with TestClient(app) as client:
    health = client.get("/health")
    assert health.status_code == 200, health.text

    ready = client.get("/ready")
    assert ready.status_code == 200, ready.text

    register = client.post(
        "/auth/register",
        json={"email": f"ci-{uuid4()}@example.com", "password": "password123", "full_name": "CI User"},
    )
    assert register.status_code == 201, register.text
    token = register.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    create_doc = client.post(
        "/documents",
        headers=headers,
        json={
            "title": "CI smoke document",
            "category": "Trabajo",
            "chunks": [
                {
                    "content": "CI smoke chunk",
                    "chunk_index": 0,
                    "page_number": 1,
                    "embedding": embedding,
                }
            ],
        },
    )
    assert create_doc.status_code == 201, create_doc.text

    vector = client.post("/search/vector", headers=headers, json={"embedding": embedding, "limit": 1})
    assert vector.status_code == 200, vector.text
    assert vector.json()["results"], vector.text

print("SQLITE_SMOKE_OK")
