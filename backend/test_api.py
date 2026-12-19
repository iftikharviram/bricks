"""HTTP-level smoke tests that do not require a running uvicorn server."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_health_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Brick Company ERP API is running"}


def test_openapi_is_available():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert data["info"]["title"] == "Brick Company ERP"
    assert "/api/parties/" in data["paths"]
