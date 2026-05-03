"""End-to-end integration tests."""
import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture(scope="module")
def auth_token():
    """Get demo auth token."""
    response = client.post("/api/v1/auth/token")
    assert response.status_code == 200
    return response.json()["access_token"]

class TestEndToEnd:
    """End-to-end integration tests."""

    def test_health_check(self):
        """Test health endpoint returns valid status."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "degraded"]
        assert "components" in data
        assert "timestamp" in data

    def test_auth_token_generation(self):
        """Test demo auth token endpoint."""
        response = client.post("/api/v1/auth/token")
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_chat_sales_query(self, auth_token):
        """Test chat endpoint with sales query."""
        response = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "session_id": "test-session-sales",
                "message": "What were the top 5 selling products last month?"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "confidence" in data
        assert "sources" in data
        assert "suggested_followups" in data
        assert "latency_ms" in data
        print(f"\nSales Query Response: {data['answer'][:100]}...")

    def test_chat_inventory_query(self, auth_token):
        """Test chat endpoint with inventory query."""
        response = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "session_id": "test-session-inv",
                "message": "What is the stock level for SKU-4492?"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        print(f"\nInventory Query Response: {data['answer'][:100]}...")

    def test_chat_low_stock_query(self, auth_token):
        """Test chat endpoint with low stock query."""
        response = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "session_id": "test-session-low",
                "message": "Which items are below reorder point?"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        print(f"\nLow Stock Query Response: {data['answer'][:100]}...")

    def test_chat_task_query(self, auth_token):
        """Test chat endpoint with task query."""
        response = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "session_id": "test-session-task",
                "message": "What is the task completion rate?"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        print(f"\nTask Query Response: {data['answer'][:100]}...")

    def test_chat_commission_query(self, auth_token):
        """Test chat endpoint with commission query."""
        response = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "session_id": "test-session-comm",
                "message": "Detect commission anomalies"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        print(f"\nCommission Query Response: {data['answer'][:100]}...")

    def test_forecast_endpoint(self, auth_token):
        """Test forecast endpoint."""
        response = client.post(
            "/api/v1/forecast",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "skus": ["SKU-4492", "SKU-1102"],
                "horizon_days": 7,
                "include_intervals": True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert len(data["results"]) == 2

        for result in data["results"]:
            assert "sku" in result
            assert "forecast" in result
            assert len(result["forecast"]) == 7
            assert "model_used" in result
            assert "confidence_interval" in result
            print(f"\nForecast {result['sku']}: {result['forecast']}")

    def test_ingest_endpoint(self, auth_token):
        """Test schema ingestion endpoint."""
        response = client.post(
            "/api/v1/ingest/schema",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["documents_indexed"] > 0

    def test_feedback_endpoint(self, auth_token):
        """Test feedback submission endpoint."""
        response = client.post(
            "/api/v1/feedback",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "response_id": "test-response-id",
                "rating": "up",
                "comment": "Great response!"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "received"

    def test_conversation_memory(self, auth_token):
        """Test that conversation memory works across turns."""
        session_id = "test-memory-session"

        # First message
        r1 = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"session_id": session_id, "message": "Show top selling products"}
        )
        assert r1.status_code == 200

        # Follow-up referencing previous context
        r2 = client.post(
            "/api/v1/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"session_id": session_id, "message": "What about inventory for the top one?"}
        )
        assert r2.status_code == 200
        data = r2.json()
        assert "answer" in data
