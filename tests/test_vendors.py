
from models import (
    VendorDB,
    VendorEventDB,
    EventDB,
    UserDB
)
from security import hash_password
from routers.auth import create_access_token


# -------------------------
# Helper functions
# -------------------------

def create_test_user(
    db_session,
    username="vendoruser",
    email="vendoruser@example.com",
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


def create_test_vendor(
    db_session,
    vendor_name="Test Caterer",
    service_type="Catering",
    contact_info="9876543210",
    cost=25000.0,
    status="active"
):
    vendor = VendorDB(
        vendor_name=vendor_name,
        service_type=service_type,
        contact_info=contact_info,
        cost=cost,
        status=status
    )
    db_session.add(vendor)
    db_session.commit()
    db_session.refresh(vendor)
    return vendor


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


def create_test_assignment(
    db_session,
    vendor,
    event,
    cost=20000.0
):
    assignment = VendorEventDB(
        vendor_id=vendor.id,
        event_id=event.id,
        cost=cost
    )
    db_session.add(assignment)
    db_session.commit()
    db_session.refresh(assignment)
    return assignment


# -------------------------
# Create Vendor Tests
# -------------------------

def test_create_vendor_success(client, db_session):
    user = create_test_user(db_session)

    response = client.post(
        "/vendors/",
        json={
            "vendor_name": "Royal Caterers",
            "service_type": "Catering",
            "contact_info": "9876543210",
            "cost": 30000,
            "status": "active"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 201
    assert response.json()["vendor_name"] == "Royal Caterers"
    assert response.json()["service_type"] == "Catering"
    assert response.json()["cost"] == 30000
    assert "id" in response.json()


def test_create_vendor_without_token(client):
    response = client.post(
        "/vendors/",
        json={
            "vendor_name": "Royal Caterers",
            "service_type": "Catering",
            "contact_info": "9876543210",
            "cost": 30000,
            "status": "active"
        }
    )

    assert response.status_code == 401


# -------------------------
# Get All Vendors Tests
# -------------------------

def test_get_all_vendors(client, db_session):
    create_test_vendor(db_session, vendor_name="Vendor One")
    create_test_vendor(
        db_session,
        vendor_name="Vendor Two",
    )

    response = client.get("/vendors/")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_vendors_filter_by_service_type(client, db_session):
    create_test_vendor(
        db_session,
        vendor_name="Caterer",
        service_type="Catering"
    )
    create_test_vendor(
        db_session,
        vendor_name="Photographer",
        service_type="Photography"
    )

    response = client.get("/vendors/?service_type=Catering")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["service_type"] == "Catering"


def test_get_vendors_filter_by_status(client, db_session):
    create_test_vendor(
        db_session,
        vendor_name="Active Vendor",
        status="active"
    )
    create_test_vendor(
        db_session,
        vendor_name="Inactive Vendor",
        status="inactive"
    )

    response = client.get("/vendors/?status=active")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "active"


def test_get_vendors_sort_by_name_descending(client, db_session):
    create_test_vendor(db_session, vendor_name="Alpha")
    create_test_vendor(db_session, vendor_name="Charlie")
    create_test_vendor(db_session, vendor_name="Bravo")

    response = client.get(
        "/vendors/?sort_by=vendor_name&sort_order=desc"
    )

    assert response.status_code == 200
    names = [vendor["vendor_name"] for vendor in response.json()]
    assert names == ["Charlie", "Bravo", "Alpha"]


def test_get_vendors_sort_by_cost_ascending(client, db_session):
    create_test_vendor(
        db_session,
        vendor_name="Expensive",
        cost=50000
    )
    create_test_vendor(
        db_session,
        vendor_name="Cheap",
        cost=10000
    )

    response = client.get(
        "/vendors/?sort_by=cost&sort_order=asc"
    )

    assert response.status_code == 200
    costs = [vendor["cost"] for vendor in response.json()]
    assert costs == [10000, 50000]


def test_get_vendors_pagination(client, db_session):
    create_test_vendor(db_session, vendor_name="Alpha")
    create_test_vendor(db_session, vendor_name="Bravo")
    create_test_vendor(db_session, vendor_name="Charlie")

    response = client.get(
        "/vendors/?skip=1&limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["vendor_name"] == "Bravo"


def test_get_vendors_invalid_sort_by(client):
    response = client.get("/vendors/?sort_by=invalid")

    assert response.status_code == 422


# -------------------------
# Get Single Vendor Tests
# -------------------------

def test_get_single_vendor_success(client, db_session):
    vendor = create_test_vendor(db_session)

    response = client.get(f"/vendors/{vendor.id}")

    assert response.status_code == 200
    assert response.json()["id"] == vendor.id
    assert response.json()["vendor_name"] == "Test Caterer"


def test_get_single_vendor_not_found(client):
    response = client.get("/vendors/999")

    assert response.status_code == 404


# -------------------------
# Assign Vendor to Event Tests
# -------------------------

def test_assign_vendor_to_event_success(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/vendors/assign-event",
        json={
            "vendor_id": vendor.id,
            "event_id": event.id,
            "cost": 20000
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Vendor assigned successfully"
    assert response.json()["vendor_id"] == vendor.id
    assert response.json()["event_id"] == event.id
    assert response.json()["cost"] == 20000


def test_assign_nonexistent_vendor(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/vendors/assign-event",
        json={
            "vendor_id": 999,
            "event_id": event.id,
            "cost": 20000
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Vendor not found"


def test_assign_vendor_to_nonexistent_event(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)

    response = client.post(
        "/vendors/assign-event",
        json={
            "vendor_id": vendor.id,
            "event_id": 999,
            "cost": 20000
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_assign_same_vendor_to_event_twice(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)

    headers = get_auth_headers(user)

    payload = {
        "vendor_id": vendor.id,
        "event_id": event.id,
        "cost": 20000
    }

    first_response = client.post(
        "/vendors/assign-event",
        json=payload,
        headers=headers
    )

    second_response = client.post(
        "/vendors/assign-event",
        json=payload,
        headers=headers
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == (
        "Vendor is already assigned to this event"
    )


def test_assign_vendor_without_token(client, db_session):
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/vendors/assign-event",
        json={
            "vendor_id": vendor.id,
            "event_id": event.id,
            "cost": 20000
        }
    )

    assert response.status_code == 401


def test_assign_vendor_with_negative_cost(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/vendors/assign-event",
        json={
            "vendor_id": vendor.id,
            "event_id": event.id,
            "cost": -100
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 422


# -------------------------
# Get Event Vendors Tests
# -------------------------

def test_get_event_vendors(client, db_session):
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)

    create_test_assignment(
        db_session,
        vendor,
        event,
        cost=20000
    )

    response = client.get(
        f"/vendors/events/{event.id}/vendors"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["vendor_name"] == "Test Caterer"
    assert response.json()[0]["cost"] == 20000


def test_get_event_vendors_not_found(client):
    response = client.get("/vendors/events/999/vendors")

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_get_event_vendors_filter_by_service_type(client, db_session):
    event = create_test_event(db_session)

    caterer = create_test_vendor(
        db_session,
        vendor_name="Caterer",
        service_type="Catering"
    )
    photographer = create_test_vendor(
        db_session,
        vendor_name="Photographer",
        service_type="Photography"
    )

    create_test_assignment(db_session, caterer, event)
    create_test_assignment(db_session, photographer, event)

    response = client.get(
        f"/vendors/events/{event.id}/vendors?service_type=Catering"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["service_type"] == "Catering"


def test_get_event_vendors_sort_by_cost_descending(client, db_session):
    event = create_test_event(db_session)

    vendor_one = create_test_vendor(
        db_session,
        vendor_name="Vendor One"
    )
    vendor_two = create_test_vendor(
        db_session,
        vendor_name="Vendor Two"
    )

    create_test_assignment(
        db_session,
        vendor_one,
        event,
        cost=10000
    )
    create_test_assignment(
        db_session,
        vendor_two,
        event,
        cost=30000
    )

    response = client.get(
        f"/vendors/events/{event.id}/vendors"
        "?sort_by=cost&sort_order=desc"
    )

    assert response.status_code == 200
    costs = [item["cost"] for item in response.json()]
    assert costs == [30000, 10000]


def test_get_event_vendors_pagination(client, db_session):
    event = create_test_event(db_session)

    vendor_one = create_test_vendor(
        db_session,
        vendor_name="Alpha"
    )
    vendor_two = create_test_vendor(
        db_session,
        vendor_name="Bravo"
    )

    create_test_assignment(db_session, vendor_one, event)
    create_test_assignment(db_session, vendor_two, event)

    response = client.get(
        f"/vendors/events/{event.id}/vendors?skip=1&limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["vendor_name"] == "Bravo"


# -------------------------
# Update Vendor Assignment Cost Tests
# -------------------------

def test_update_vendor_cost_success(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)
    assignment = create_test_assignment(
        db_session,
        vendor,
        event
    )

    response = client.put(
        f"/vendors/assignments/{assignment.id}/cost",
        json={"cost": 35000},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Vendor cost updated successfully"
    assert response.json()["cost"] == 35000


def test_update_vendor_cost_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.put(
        "/vendors/assignments/999/cost",
        json={"cost": 35000},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Vendor assignment not found"


def test_update_vendor_cost_without_token(client, db_session):
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)
    assignment = create_test_assignment(
        db_session,
        vendor,
        event
    )

    response = client.put(
        f"/vendors/assignments/{assignment.id}/cost",
        json={"cost": 35000}
    )

    assert response.status_code == 401


def test_update_vendor_cost_negative_value(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)
    assignment = create_test_assignment(
        db_session,
        vendor,
        event
    )

    response = client.put(
        f"/vendors/assignments/{assignment.id}/cost",
        json={"cost": -100},
        headers=get_auth_headers(user)
    )

    assert response.status_code == 422


# -------------------------
# Update Vendor Tests
# -------------------------

def test_update_vendor_success(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)

    response = client.put(
        f"/vendors/{vendor.id}",
        json={
            "vendor_name": "Updated Caterer",
            "service_type": "Catering",
            "contact_info": "9999999999",
            "cost": 40000,
            "status": "active"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["vendor_name"] == "Updated Caterer"
    assert response.json()["contact_info"] == "9999999999"
    assert response.json()["cost"] == 40000


def test_update_vendor_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.put(
        "/vendors/999",
        json={
            "vendor_name": "Updated Caterer",
            "service_type": "Catering",
            "contact_info": "9999999999",
            "cost": 40000,
            "status": "active"
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Vendor not found"


def test_update_vendor_without_token(client, db_session):
    vendor = create_test_vendor(db_session)

    response = client.put(
        f"/vendors/{vendor.id}",
        json={
            "vendor_name": "Updated Caterer",
            "service_type": "Catering",
            "contact_info": "9999999999",
            "cost": 40000,
            "status": "active"
        }
    )

    assert response.status_code == 401


# -------------------------
# Delete Vendor Tests
# -------------------------

def test_delete_vendor_as_admin(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )
    vendor = create_test_vendor(db_session)

    response = client.delete(
        f"/vendors/{vendor.id}",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 204

    deleted_vendor = db_session.query(VendorDB).filter(
        VendorDB.id == vendor.id
    ).first()

    assert deleted_vendor is None


def test_delete_vendor_as_regular_user(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)

    response = client.delete(
        f"/vendors/{vendor.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_delete_vendor_without_token(client, db_session):
    vendor = create_test_vendor(db_session)

    response = client.delete(f"/vendors/{vendor.id}")

    assert response.status_code == 401


def test_delete_vendor_not_found(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )

    response = client.delete(
        "/vendors/999",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404


# -------------------------
# Delete Vendor Assignment Tests
# -------------------------

def test_delete_vendor_assignment_as_admin(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)
    assignment = create_test_assignment(
        db_session,
        vendor,
        event
    )

    response = client.delete(
        f"/vendors/assignments/{assignment.id}",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Vendor assignment deleted successfully"
    )

    deleted_assignment = db_session.query(VendorEventDB).filter(
        VendorEventDB.id == assignment.id
    ).first()

    assert deleted_assignment is None


def test_delete_vendor_assignment_as_regular_user(client, db_session):
    user = create_test_user(db_session)
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)
    assignment = create_test_assignment(
        db_session,
        vendor,
        event
    )

    response = client.delete(
        f"/vendors/assignments/{assignment.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_delete_vendor_assignment_without_token(client, db_session):
    vendor = create_test_vendor(db_session)
    event = create_test_event(db_session)
    assignment = create_test_assignment(
        db_session,
        vendor,
        event
    )

    response = client.delete(
        f"/vendors/assignments/{assignment.id}"
    )

    assert response.status_code == 401


def test_delete_vendor_assignment_not_found(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )

    response = client.delete(
        "/vendors/assignments/999",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404
