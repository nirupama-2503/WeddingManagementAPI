
from models import EventDB, ExpenseDB, GuestDB, UserDB
from security import hash_password
from routers.auth import create_access_token


# -------------------------
# Helper functions
# -------------------------

def create_test_user(
    db_session,
    username="eventuser",
    email="eventuser@example.com",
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


def create_test_event(
    db_session,
    event_name="Wedding Reception",
    date="2027-01-15",
    time="18:00",
    venue="Chennai",
    description="Wedding reception event",
    status="planned"
):
    event = EventDB(
        event_name=event_name,
        date=date,
        time=time,
        venue=venue,
        description=description,
        status=status
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


# -------------------------
# Create Event Tests
# -------------------------

def test_create_event_success(client, db_session):
    user = create_test_user(db_session)

    response = client.post(
        "/events/",
        json={
            "event_name": "Wedding Reception",
            "date": "2027-01-15",
            "time": "18:00",
            "venue": "Chennai",
            "description": "Wedding reception event",
            "status": "planned"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 201
    assert response.json()["event_name"] == "Wedding Reception"
    assert response.json()["venue"] == "Chennai"
    assert "id" in response.json()


def test_create_event_without_token(client):
    response = client.post(
        "/events/",
        json={
            "event_name": "Wedding Reception",
            "date": "2027-01-15",
            "time": "18:00",
            "venue": "Chennai",
            "description": "Wedding reception event",
            "status": "planned"
        }
    )

    assert response.status_code == 401


# -------------------------
# Get Events Tests
# -------------------------

def test_get_all_events(client, db_session):
    create_test_event(db_session, event_name="Engagement")
    create_test_event(db_session, event_name="Wedding")

    response = client.get("/events/")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_filter_events_by_status(client, db_session):
    create_test_event(
        db_session,
        event_name="Engagement",
        status="planned"
    )
    create_test_event(
        db_session,
        event_name="Wedding",
        status="completed"
    )

    response = client.get("/events/?status=planned")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "planned"


def test_get_events_descending_order(client, db_session):
    create_test_event(
        db_session,
        event_name="First Event",
        date="2027-01-10"
    )
    create_test_event(
        db_session,
        event_name="Second Event",
        date="2027-01-20"
    )

    response = client.get("/events/?sort_order=desc")

    assert response.status_code == 200
    assert response.json()[0]["event_name"] == "Second Event"


def test_get_events_pagination(client, db_session):
    create_test_event(db_session, event_name="Event 1")
    create_test_event(db_session, event_name="Event 2")
    create_test_event(db_session, event_name="Event 3")

    response = client.get("/events/?skip=1&limit=1")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["event_name"] == "Event 2"


# -------------------------
# Get Single Event Tests
# -------------------------

def test_get_single_event_success(client, db_session):
    event = create_test_event(db_session)

    response = client.get(f"/events/{event.id}")

    assert response.status_code == 200
    assert response.json()["id"] == event.id
    assert response.json()["event_name"] == "Wedding Reception"


def test_get_single_event_not_found(client):
    response = client.get("/events/999")

    assert response.status_code == 404


# -------------------------
# Event Expenses Tests
# -------------------------

def test_get_event_expenses(client, db_session):
    event = create_test_event(db_session)

    expense = ExpenseDB(
        purpose="Decoration",
        amount=15000,
        category="Decoration",
        date="2027-01-15",
        status="paid",
        event_id=event.id
    )
    db_session.add(expense)
    db_session.commit()

    response = client.get(f"/events/{event.id}/expenses")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["purpose"] == "Decoration"


def test_get_event_expenses_pagination(client, db_session):
    event = create_test_event(db_session)

    for purpose in ["Decoration", "Catering", "Photography"]:
        db_session.add(
            ExpenseDB(
                purpose=purpose,
                amount=1000,
                category="General",
                date="2027-01-15",
                status="paid",
                event_id=event.id
            )
        )

    db_session.commit()

    response = client.get(
        f"/events/{event.id}/expenses?skip=1&limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["purpose"] == "Catering"


def test_get_event_expenses_event_not_found(client):
    response = client.get("/events/999/expenses")

    assert response.status_code == 404


# -------------------------
# Event Guests Tests
# -------------------------

def test_get_event_guests(client, db_session):
    event = create_test_event(db_session)

    guest = GuestDB(
        name="Guest One",
        age=28,
        rsvp="confirmed"
    )

    event.guests.append(guest)
    db_session.commit()

    response = client.get(f"/events/{event.id}/guests")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Guest One"


def test_get_event_guests_pagination(client, db_session):
    event = create_test_event(db_session)

    for name in ["Guest One", "Guest Two", "Guest Three"]:
        event.guests.append(
            GuestDB(
                name=name,
                age=25,
                rsvp="confirmed"
            )
        )

    db_session.commit()

    response = client.get(
        f"/events/{event.id}/guests?skip=1&limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Guest Two"


def test_get_event_guests_event_not_found(client):
    response = client.get("/events/999/guests")

    assert response.status_code == 404


# -------------------------
# Update Event Tests
# -------------------------

def test_update_event_success(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.put(
        f"/events/{event.id}",
        json={
            "event_name": "Updated Wedding",
            "date": "2027-02-15",
            "time": "19:00",
            "venue": "Coimbatore",
            "description": "Updated wedding event",
            "status": "confirmed"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["event_name"] == "Updated Wedding"
    assert response.json()["venue"] == "Coimbatore"


def test_update_event_without_token(client, db_session):
    event = create_test_event(db_session)

    response = client.put(
        f"/events/{event.id}",
        json={
            "event_name": "Updated Wedding",
            "date": "2027-02-15",
            "time": "19:00",
            "venue": "Coimbatore",
            "description": "Updated wedding event",
            "status": "confirmed"
        }
    )

    assert response.status_code == 401


def test_update_event_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.put(
        "/events/999",
        json={
            "event_name": "Updated Wedding",
            "date": "2027-02-15",
            "time": "19:00",
            "venue": "Coimbatore",
            "description": "Updated wedding event",
            "status": "confirmed"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404


# -------------------------
# Delete Event Tests
# -------------------------

def test_delete_event_as_admin(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )
    event = create_test_event(db_session)

    response = client.delete(
        f"/events/{event.id}",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 204

    deleted_event = db_session.query(EventDB).filter(
        EventDB.id == event.id
    ).first()

    assert deleted_event is None


def test_delete_event_as_regular_user(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.delete(
        f"/events/{event.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_delete_event_without_token(client, db_session):
    event = create_test_event(db_session)

    response = client.delete(f"/events/{event.id}")

    assert response.status_code == 401


def test_delete_event_not_found(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )

    response = client.delete(
        "/events/999",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404


# -------------------------
# Update Event Status Tests
# -------------------------

def test_update_event_status_success(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.patch(
        f"/events/{event.id}",
        json={"status": "completed"},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_update_event_status_without_token(client, db_session):
    event = create_test_event(db_session)

    response = client.patch(
        f"/events/{event.id}",
        json={"status": "completed"}
    )

    assert response.status_code == 401


def test_update_event_status_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.patch(
        "/events/999",
        json={"status": "completed"},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
