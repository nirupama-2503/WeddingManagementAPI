
from models import UserDB
from security import hash_password
from routers.auth import create_access_token


def create_test_user(
    db_session,
    username="testuser",
    email="test@example.com",
    role="user",
    is_active=True
):
    user = UserDB(
        username=username,
        email=email,
        hashed_password=hash_password("TestPassword123"),
        role=role,
        is_active=is_active
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def get_auth_headers(user):
    token = create_access_token(
        {"sub": str(user.id)}
    )

    return {
        "Authorization": f"Bearer {token}"
    }


# JWT authentication and authorization tests


def test_access_profile_without_token(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_access_profile_with_invalid_token(client):
    response = client.get(
        "/users/me",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


def test_access_profile_with_valid_token(client, db_session):
    user = create_test_user(db_session)

    response = client.get(
        "/users/me",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200

    data = response.json()

    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
    assert data["role"] == "user"
    assert data["is_active"] is True


def test_regular_user_cannot_access_admin_endpoint(
    client,
    db_session
):
    user = create_test_user(db_session)

    response = client.get(
        "/users/",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin access required"


def test_admin_can_access_admin_endpoint(client, db_session):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    response = client.get(
        "/users/",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["username"] == "adminuser"
    assert data[0]["role"] == "admin"


def test_inactive_user_cannot_access_profile(client, db_session):
    user = create_test_user(
        db_session,
        username="inactiveuser",
        email="inactive@example.com",
        is_active=False
    )

    response = client.get(
        "/users/me",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"


def test_admin_endpoint_without_token(client):
    response = client.get("/users/")

    assert response.status_code == 401


# User role management tests


def test_admin_can_update_user_role(client, db_session):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    user = create_test_user(
        db_session,
        username="regularuser",
        email="regular@example.com"
    )

    response = client.patch(
        f"/users/{user.id}/role",
        json={"role": "admin"},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_regular_user_cannot_update_user_role(client, db_session):
    user = create_test_user(
        db_session,
        username="regularuser",
        email="regular@example.com"
    )

    target_user = create_test_user(
        db_session,
        username="targetuser",
        email="target@example.com"
    )

    response = client.patch(
        f"/users/{target_user.id}/role",
        json={"role": "admin"},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_admin_cannot_remove_own_admin_role(client, db_session):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    response = client.patch(
        f"/users/{admin.id}/role",
        json={"role": "user"},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "You cannot remove your own admin role"
    )


def test_admin_cannot_update_nonexistent_user_role(
    client,
    db_session
):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    response = client.patch(
        "/users/9999/role",
        json={"role": "admin"},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


# User account status management tests


def test_admin_can_deactivate_user(client, db_session):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    user = create_test_user(
        db_session,
        username="regularuser",
        email="regular@example.com"
    )

    response = client.patch(
        f"/users/{user.id}/status",
        json={"is_active": False},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_regular_user_cannot_update_user_status(
    client,
    db_session
):
    user = create_test_user(
        db_session,
        username="regularuser",
        email="regular@example.com"
    )

    target_user = create_test_user(
        db_session,
        username="targetuser",
        email="target@example.com"
    )

    response = client.patch(
        f"/users/{target_user.id}/status",
        json={"is_active": False},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_admin_cannot_deactivate_own_account(client, db_session):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    response = client.patch(
        f"/users/{admin.id}/status",
        json={"is_active": False},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "You cannot deactivate your own account"
    )


def test_admin_can_activate_user(client, db_session):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    user = create_test_user(
        db_session,
        username="inactiveuser",
        email="inactive@example.com",
        is_active=False
    )

    response = client.patch(
        f"/users/{user.id}/status",
        json={"is_active": True},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is True


def test_admin_cannot_update_nonexistent_user_status(
    client,
    db_session
):
    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    response = client.patch(
        "/users/9999/status",
        json={"is_active": False},
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
