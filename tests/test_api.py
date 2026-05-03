"""Integration tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert "components" in data

def test_chat_endpoint_unauthorized():
    response = client.post("/api/v1/chat", json={
        "session_id": "test-session",
        "message": "What are top selling products?"
    })
    assert response.status_code == 403  # No auth token

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert "ERP Intelligence Layer" in response.json()["name"]
