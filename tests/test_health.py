import httpx

BASE_URL = "http://localhost:8002"


def test_health_endpoint():
    response = httpx.get(f"{BASE_URL}/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "app" in response.json()


def test_database_health_endpoint():
    response = httpx.get(f"{BASE_URL}/health/db")

    assert response.status_code == 200
    assert response.json()["database"] == "connected"
    assert response.json()["pgvector"] == "installed"


def test_register_rejects_empty_payload():
    response = httpx.post(
        f"{BASE_URL}/api/v1/auth/register",
        json={},
    )

    assert response.status_code == 422


def test_login_rejects_invalid_credentials():
    response = httpx.post(
        f"{BASE_URL}/api/v1/auth/login",
        data={
            "username": "nonexistent@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_product_list_endpoint():
    response = httpx.get(f"{BASE_URL}/api/v1/products")

    assert response.status_code == 200
    assert "items" in response.json()


def test_product_creation_requires_authentication():
    response = httpx.post(
        f"{BASE_URL}/api/v1/products",
        json={},
    )

    assert response.status_code == 401
