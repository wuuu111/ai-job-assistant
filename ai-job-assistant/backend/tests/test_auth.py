from fastapi.testclient import TestClient


def test_register_and_login(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "new@example.com", "password": "strongpassword", "full_name": "New User"},
    )
    assert response.status_code == 201
    assert response.json()["email"] == "new@example.com"

    login = client.post("/api/auth/login", json={"email": "new@example.com", "password": "strongpassword"})
    assert login.status_code == 200
    assert login.json()["access_token"]
