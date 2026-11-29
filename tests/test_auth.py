
from models import UserDB
from security import verify_password
from fastapi.testclient import TestClient
from main import app


def test_register_user_success(client, db_session):
    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["username"] == "testuser"
    assert data["email"] == "testuser@example.com"
    assert data["role"] == "user"
    assert data["is_active"] is True
    assert "hashed_password" not in data

    # Verify that the password is stored as a hash.
    user = db_session.query(UserDB).filter(
        UserDB.username == "testuser"
    ).first()

    assert user is not None
    assert user.hashed_password != "TestPassword123"
    assert verify_password(
        "TestPassword123",
        user.hashed_password
    )


def test_register_duplicate_username(client):
    user_data = {
        "username": "duplicateuser",
        "email": "first@example.com",
        "password": "TestPassword123"
    }

    first_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/auth/register",
        json={
            "username": "duplicateuser",
            "email": "second@example.com",
            "password": "AnotherPassword123"
        }
    )

    assert second_response.status_code == 409


def test_register_duplicate_email(client):
    first_response = client.post(
        "/auth/register",
        json={
            "username": "firstuser",
            "email": "duplicate@example.com",
            "password": "TestPassword123"
        }
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/auth/register",
        json={
            "username": "seconduser",
            "email": "duplicate@example.com",
            "password": "AnotherPassword123"
        }
    )

    assert second_response.status_code == 409


def test_login_success(client):
    client.post(
        "/auth/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "loginuser",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert len(data["access_token"]) > 0


def test_login_invalid_password(client):
    client.post(
        "/auth/register",
        json={
            "username": "invaliduser",
            "email": "invaliduser@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "invaliduser",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_login_unknown_username(client):
    response = client.post(
        "/auth/login",
        data={
            "username": "unknownuser",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"



def test_login_inactive_user(client, db_session):
    # Register a new user.
    client.post(
        "/auth/register",
        json={
            "username": "inactiveuser",
            "email": "inactive@example.com",
            "password": "TestPassword123"
        }
    )

    # Deactivate the registered user.
    user = db_session.query(UserDB).filter(
        UserDB.username == "inactiveuser"
    ).first()

    user.is_active = False
    db_session.commit()

    # Attempt login with valid credentials.
    response = client.post(
        "/auth/login",
        data={
            "username": "inactiveuser",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"


def test_login_rate_limit(client):
    # Use a separate IP to isolate this test from other login tests.
    with TestClient(
        app,
        client=("198.51.100.25", 12345)
    ) as rate_client:

        for attempt in range(6):
            response = rate_client.post(
                "/auth/login",
                data={
                    "username": "unknownuser",
                    "password": "WrongPassword123"
                }
            )

            if attempt < 5:
                assert response.status_code == 401
            else:
                assert response.status_code == 429
