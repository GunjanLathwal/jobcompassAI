from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_removed_analysis_and_assistant_endpoints():
    paths = app.openapi()["paths"]
    assert not any(path.startswith("/api/analysis") for path in paths)
    assert not any(path.startswith("/api/assistant") for path in paths)
    assert "/api/jobs/match" in paths


def test_register_login_and_me():
    email = f"candidate-{uuid4().hex}@example.com"
    response = client.post("/api/auth/register", json={"name": "Candidate", "email": email, "password": "securepass123"})
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email
