
from models import ExpenseDB, EventDB, UserDB
from security import hash_password
from routers.auth import create_access_token


# -------------------------
# Helper functions
# -------------------------

def create_test_user(
    db_session,
    username="expenseuser",
    email="expenseuser@example.com",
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


def create_test_expense(
    db_session,
    event_id,
    purpose="Wedding Decoration",
    amount=15000.0,
    category="Decoration",
    date="2027-01-10",
    status="paid"
):
    expense = ExpenseDB(
        purpose=purpose,
        amount=amount,
        category=category,
        date=date,
        status=status,
        event_id=event_id
    )
    db_session.add(expense)
    db_session.commit()
    db_session.refresh(expense)
    return expense


# -------------------------
# Create Expense Tests
# -------------------------

def test_create_expense_success(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/expenses/",
        json={
            "purpose": "Wedding Decoration",
            "amount": 15000,
            "category": "Decoration",
            "date": "2027-01-10",
            "status": "paid",
            "event_id": event.id
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 201
    assert response.json()["purpose"] == "Wedding Decoration"
    assert response.json()["amount"] == 15000
    assert response.json()["event_id"] == event.id
    assert "id" in response.json()


def test_create_expense_without_token(client, db_session):
    event = create_test_event(db_session)

    response = client.post(
        "/expenses/",
        json={
            "purpose": "Wedding Decoration",
            "amount": 15000,
            "category": "Decoration",
            "date": "2027-01-10",
            "status": "paid",
            "event_id": event.id
        }
    )

    assert response.status_code == 401


def test_create_expense_event_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.post(
        "/expenses/",
        json={
            "purpose": "Wedding Decoration",
            "amount": 15000,
            "category": "Decoration",
            "date": "2027-01-10",
            "status": "paid",
            "event_id": 999
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_create_expense_with_zero_amount(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/expenses/",
        json={
            "purpose": "Wedding Decoration",
            "amount": 0,
            "category": "Decoration",
            "date": "2027-01-10",
            "status": "paid",
            "event_id": event.id
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 422


def test_create_expense_with_negative_amount(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        "/expenses/",
        json={
            "purpose": "Wedding Decoration",
            "amount": -100,
            "category": "Decoration",
            "date": "2027-01-10",
            "status": "paid",
            "event_id": event.id
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 422


def test_create_expense_with_invalid_event_id(client, db_session):
    user = create_test_user(db_session)

    response = client.post(
        "/expenses/",
        json={
            "purpose": "Wedding Decoration",
            "amount": 15000,
            "category": "Decoration",
            "date": "2027-01-10",
            "status": "paid",
            "event_id": 0
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 422


# -------------------------
# Get All Expenses Tests
# -------------------------

def test_get_all_expenses(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(db_session, event.id)
    create_test_expense(
        db_session,
        event.id,
        purpose="Photography",
        category="Photography"
    )

    response = client.get("/expenses/")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_expenses_filter_by_category(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        category="Decoration"
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Photography",
        category="Photography"
    )

    response = client.get("/expenses/?category=Decoration")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["category"] == "Decoration"


def test_get_expenses_filter_by_status(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        status="paid"
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Catering",
        status="pending"
    )

    response = client.get("/expenses/?status=pending")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "pending"


def test_get_expenses_sort_by_amount_ascending(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        purpose="Expensive",
        amount=30000
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Cheap",
        amount=5000
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Moderate",
        amount=15000
    )

    response = client.get(
        "/expenses/?sort_by=amount&sort_order=asc"
    )

    assert response.status_code == 200
    amounts = [item["amount"] for item in response.json()]
    assert amounts == [5000, 15000, 30000]


def test_get_expenses_sort_by_amount_descending(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        amount=5000
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Expensive",
        amount=30000
    )

    response = client.get(
        "/expenses/?sort_by=amount&sort_order=desc"
    )

    assert response.status_code == 200
    amounts = [item["amount"] for item in response.json()]
    assert amounts == [30000, 5000]


def test_get_expenses_sort_by_date_descending(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        purpose="Earlier",
        date="2027-01-01"
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Later",
        date="2027-01-20"
    )

    response = client.get(
        "/expenses/?sort_by=date&sort_order=desc"
    )

    assert response.status_code == 200
    purposes = [item["purpose"] for item in response.json()]
    assert purposes == ["Later", "Earlier"]


def test_get_expenses_pagination(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        purpose="Expense One"
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Expense Two"
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Expense Three"
    )

    response = client.get(
        "/expenses/?skip=1&limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["purpose"] == "Expense Two"


def test_get_expenses_invalid_sort_by(client):
    response = client.get("/expenses/?sort_by=invalid")

    assert response.status_code == 422


def test_get_expenses_invalid_sort_order(client):
    response = client.get("/expenses/?sort_order=invalid")

    assert response.status_code == 422


def test_get_expenses_invalid_skip(client):
    response = client.get("/expenses/?skip=-1")

    assert response.status_code == 422


def test_get_expenses_invalid_limit(client):
    response = client.get("/expenses/?limit=0")

    assert response.status_code == 422


# -------------------------
# Get Total Expenses Tests
# -------------------------

def test_get_total_expenses(client, db_session):
    event = create_test_event(db_session)

    create_test_expense(
        db_session,
        event.id,
        amount=10000
    )
    create_test_expense(
        db_session,
        event.id,
        purpose="Photography",
        amount=15000
    )

    response = client.get("/expenses/total")

    assert response.status_code == 200
    assert response.json()["total_expenses"] == 25000


def test_get_total_expenses_with_no_expenses(client):
    response = client.get("/expenses/total")

    assert response.status_code == 200
    assert response.json()["total_expenses"] == 0.0


# -------------------------
# Get Single Expense Tests
# -------------------------

def test_get_single_expense_success(client, db_session):
    event = create_test_event(db_session)
    expense = create_test_expense(db_session, event.id)

    response = client.get(f"/expenses/{expense.id}")

    assert response.status_code == 200
    assert response.json()["id"] == expense.id
    assert response.json()["purpose"] == "Wedding Decoration"


def test_get_single_expense_not_found(client):
    response = client.get("/expenses/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Expense not found"


# -------------------------
# Update Expense Tests
# -------------------------

def test_update_expense_success(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)
    expense = create_test_expense(db_session, event.id)

    response = client.put(
        f"/expenses/{expense.id}",
        json={
            "purpose": "Updated Decoration",
            "amount": 20000,
            "category": "Decoration",
            "date": "2027-01-12",
            "status": "paid",
            "event_id": event.id
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["purpose"] == "Updated Decoration"
    assert response.json()["amount"] == 20000
    assert response.json()["date"] == "2027-01-12"


def test_update_expense_not_found(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.put(
        "/expenses/999",
        json={
            "purpose": "Updated Decoration",
            "amount": 20000,
            "category": "Decoration",
            "date": "2027-01-12",
            "status": "paid",
            "event_id": event.id
        },
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Expense not found"


def test_update_expense_without_token(client, db_session):
    event = create_test_event(db_session)
    expense = create_test_expense(db_session, event.id)

    response = client.put(
        f"/expenses/{expense.id}",
        json={
            "purpose": "Updated Decoration",
            "amount": 20000,
            "category": "Decoration",
            "date": "2027-01-12",
            "status": "paid",
            "event_id": event.id
        }
    )

    assert response.status_code == 401


# -------------------------
# Delete Expense Tests
# -------------------------

def test_delete_expense_as_admin(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )
    event = create_test_event(db_session)
    expense = create_test_expense(db_session, event.id)

    response = client.delete(
        f"/expenses/{expense.id}",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 204

    deleted_expense = db_session.query(ExpenseDB).filter(
        ExpenseDB.id == expense.id
    ).first()

    assert deleted_expense is None


def test_delete_expense_as_regular_user(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)
    expense = create_test_expense(db_session, event.id)

    response = client.delete(
        f"/expenses/{expense.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 403


def test_delete_expense_without_token(client, db_session):
    event = create_test_event(db_session)
    expense = create_test_expense(db_session, event.id)

    response = client.delete(f"/expenses/{expense.id}")

    assert response.status_code == 401


def test_delete_expense_not_found(client, db_session):
    admin = create_test_user(
        db_session,
        username="admin",
        email="admin@example.com",
        role="admin"
    )

    response = client.delete(
        "/expenses/999",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Expense not found"
