
from models import GuestDB, EventDB, UserDB
from security import hash_password
from routers.auth import create_access_token


# -------------------------
# Helper functions
# -------------------------

def create_test_user(
    db_session,
    username="guestuser",
    email="guestuser@example.com",
    role="user"
):
    user = UserDB(
        username=username,
        email=email,
        hashed_password=hash_password("TestPassword123"),
        role=role,
        is_active=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def get_auth_headers(user):
    token = create_access_token({"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


def create_test_guest(
    db_session,
    name="Test Guest",
    age=25,
    rsvp="confirmed"
):
    guest = GuestDB(
        name=name,
        age=age,
        rsvp=rsvp
    )
    db_session.add(guest)
    db_session.commit()
    db_session.refresh(guest)
    return guest


def create_test_event(
    db_session,
    event_name="Wedding Reception"
):
    event = EventDB(
        event_name=event_name,
        date="2027-01-15",
        time="18:00",
        venue="Chennai",
        description="Wedding event",
        status="planned"
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


# -------------------------
# Get All Guests Tests
# -------------------------

def test_get_all_guests(client, db_session):
    create_test_guest(db_session, name="Guest One")
    create_test_guest(db_session, name="Guest Two")

    response = client.get("/guest/")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_guests_pagination(client, db_session):
    create_test_guest(db_session, name="Guest One")
    create_test_guest(db_session, name="Guest Two")
    create_test_guest(db_session, name="Guest Three")

    response = client.get("/guest/?skip=1&limit=1")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Guest Two"


# -------------------------
# Create Guest Tests
# -------------------------

def test_create_guest_success(client, db_session):
    user = create_test_user(db_session)

    response = client.post(
        "/guest/",
        json={
            "name": "New Guest",
            "age": 28,
            "rsvp": "confirmed"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 201
    assert response.json()["name"] == "New Guest"
    assert response.json()["age"] == 28
    assert "id" in response.json()


def test_create_guest_without_token(client):
    response = client.post(
        "/guest/",
        json={
            "name": "New Guest",
            "age": 28,
            "rsvp": "confirmed"
        }
    )

    assert response.status_code == 401


# -------------------------
# Add Guest to Event Tests
# -------------------------

def test_add_guest_to_event_success(client, db_session):
    user = create_test_user(db_session)
    guest = create_test_guest(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/guest/{guest.id}/events/{event.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Guest added to event successfully"
    )

    assert event in guest.events


def test_add_nonexistent_guest_to_event(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/guest/999/events/{event.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Guest not found"


def test_add_guest_to_nonexistent_event(client, db_session):
    user = create_test_user(db_session)
    guest = create_test_guest(db_session)

    response = client.post(
        f"/guest/{guest.id}/events/999",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_add_guest_to_same_event_twice(client, db_session):
    user = create_test_user(db_session)
    guest = create_test_guest(db_session)
    event = create_test_event(db_session)

    headers = get_auth_headers(user)

    first_response = client.post(
        f"/guest/{guest.id}/events/{event.id}",
        headers=headers
    )

    second_response = client.post(
        f"/guest/{guest.id}/events/{event.id}",
        headers=headers
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == (
        "Guest is already registered for this event"
    )


def test_add_guest_to_event_without_token(client, db_session):
    guest = create_test_guest(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/guest/{guest.id}/events/{event.id}"
    )

    assert response.status_code == 401


# -------------------------
# Get Single Guest Tests
# -------------------------

def test_get_single_guest_success(client, db_session):
    guest = create_test_guest(db_session)

    response = client.get(f"/guest/{guest.id}")

    assert response.status_code == 200
    assert response.json()["id"] == guest.id
    assert response.json()["name"] == "Test Guest"


def test_get_single_guest_not_found(client):
    response = client.get("/guest/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Guest not found"


# -------------------------
# Get Guest Events Tests
# -------------------------

def test_get_guest_events(client, db_session):
    guest = create_test_guest(db_session)
    event = create_test_event(db_session)

    guest.events.append(event)
    db_session.commit()

    response = client.get(f"/guest/{guest.id}/events")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_name"] == "Wedding Reception"


def test_get_guest_events_pagination(client, db_session):
    guest = create_test_guest(db_session)

    first_event = create_test_event(
        db_session,
        event_name="Engagement"
    )
    second_event = create_test_event(
        db_session,
        event_name="Wedding"
    )

    guest.events.extend([first_event, second_event])
    db_session.commit()

    response = client.get(
        f"/guest/{guest.id}/events?skip=1&limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_name"] == "Wedding"


def test_get_events_for_nonexistent_guest(client):
    response = client.get("/guest/999/events")

    assert response.status_code == 404
    assert response.json()["detail"] == "Guest not found"


# -------------------------
# Update Guest Tests
# -------------------------

def test_update_guest_success(client, db_session):
    user = create_test_user(db_session)
    guest = create_test_guest(db_session)

    response = client.put(
        f"/guest/{guest.id}",
        json={
            "name": "Updated Guest",
            "age": 30,
            "rsvp": "declined"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Guest"
    assert response.json()["age"] == 30
    assert response.json()["rsvp"] == "declined"


def test_update_guest_without_token(client, db_session):
    guest = create_test_guest(db_session)

    response = client.put(
        f"/guest/{guest.id}",
        json={
            "name": "Updated Guest",
            "age": 30,
            "rsvp": "declined"
        }
    )

    assert response.status_code == 401


def test_update_guest_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.put(
        "/guest/999",
        json={
            "name": "Updated Guest",
            "age": 30,
            "rsvp": "declined"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404


# -------------------------
# Delete Guest Tests
# -------------------------

def test_delete_guest_as_admin(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )
    guest = create_test_guest(db_session)

    response = client.delete(
        f"/guest/{guest.id}",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 204

    deleted_guest = db_session.query(GuestDB).filter(
        GuestDB.id == guest.id
    ).first()

    assert deleted_guest is None


def test_delete_guest_as_regular_user(client, db_session):
    user = create_test_user(db_session)
    guest = create_test_guest(db_session)

    response = client.delete(
        f"/guest/{guest.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_delete_guest_without_token(client, db_session):
    guest = create_test_guest(db_session)

    response = client.delete(f"/guest/{guest.id}")

    assert response.status_code == 401


def test_delete_guest_not_found(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )

    response = client.delete(
        "/guest/999",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404
