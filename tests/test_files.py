
import pytest

from pathlib import Path

from models import UserDB, EventDB, UploadedFileDB
from security import hash_password
from routers.auth import create_access_token


def create_test_user(
    db_session,
    username="fileuser",
    email="fileuser@example.com",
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


def create_test_event(db_session):
    event = EventDB(
        event_name="Wedding Reception",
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


def create_test_file(
    db_session,
    user,
    event,
    file_path,
    stored_filename="testfile.pdf"
):
    uploaded_file = UploadedFileDB(
        original_filename="document.pdf",
        stored_filename=stored_filename,
        content_type="application/pdf",
        file_size=8,
        file_path=str(file_path),
        event_id=event.id,
        uploaded_by=user.id
    )
    db_session.add(uploaded_file)
    db_session.commit()
    db_session.refresh(uploaded_file)
    return uploaded_file


def configure_upload_directory(monkeypatch, tmp_path):
    import file_storage
    import routers.files

    monkeypatch.setattr(file_storage, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(routers.files, "UPLOAD_DIR", tmp_path)


# --------------------------------------------------
# UPLOAD FILE TESTS
# --------------------------------------------------

def test_upload_file_success(client, db_session, tmp_path, monkeypatch):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                b"%PDF-1.4 test document",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["original_filename"] == "document.pdf"
    assert response.json()["event_id"] == event.id
    assert response.json()["uploaded_by"] == user.id
    assert response.json()["file_size"] == len(b"%PDF-1.4 test document")

    stored_files = list(tmp_path.iterdir())
    assert len(stored_files) == 1
    assert stored_files[0].suffix == ".pdf"


def test_upload_file_unauthenticated(client, db_session):
    event = create_test_event(db_session)

    response = client.post(
        f"/files/events/{event.id}",
        files={
            "file": (
                "document.pdf",
                b"%PDF-1.4 test",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 401


def test_upload_file_event_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.post(
        "/files/events/9999",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                b"%PDF-1.4 test",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_upload_unsupported_extension(client, db_session, tmp_path, monkeypatch):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.txt",
                b"Some text",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert "Unsupported file extension" in response.json()["detail"]
    assert list(tmp_path.iterdir()) == []


def test_upload_content_type_mismatch(client, db_session, tmp_path, monkeypatch):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                b"%PDF-1.4 test",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert "content type" in response.json()["detail"]
    assert list(tmp_path.iterdir()) == []


def test_upload_empty_file(client, db_session, tmp_path, monkeypatch):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                b"",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty"
    assert list(tmp_path.iterdir()) == []


def test_upload_invalid_file_signature(client, db_session, tmp_path, monkeypatch):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                b"This is not a PDF",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "File content does not match its extension"
    assert list(tmp_path.iterdir()) == []


def test_upload_file_exceeding_size_limit(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    oversized_content = b"%PDF-" + (
        b"A" * (10 * 1024 * 1024)
    )

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                oversized_content,
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "File size exceeds the 10 MB limit"
    assert list(tmp_path.iterdir()) == []


def test_upload_metadata_failure_cleans_stored_file(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    def failing_commit():
        raise Exception("Database commit failed")

    monkeypatch.setattr(db_session, "commit", failing_commit)

    response = client.post(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user),
        files={
            "file": (
                "document.pdf",
                b"%PDF-1.4 test",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Could not save uploaded file"
    assert list(tmp_path.iterdir()) == []


# --------------------------------------------------
# LIST EVENT FILES TESTS
# --------------------------------------------------

def test_get_event_files_success(client, db_session, tmp_path):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    file_path = tmp_path / "testfile.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    create_test_file(
        db_session,
        user,
        event,
        file_path
    )

    response = client.get(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["original_filename"] == "document.pdf"


def test_get_event_files_empty(client, db_session):
    user = create_test_user(db_session)
    event = create_test_event(db_session)

    response = client.get(
        f"/files/events/{event.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json() == []


def test_get_event_files_event_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.get(
        "/files/events/9999",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_get_event_files_unauthenticated(client, db_session):
    event = create_test_event(db_session)

    response = client.get(f"/files/events/{event.id}")

    assert response.status_code == 401


# --------------------------------------------------
# DOWNLOAD FILE TESTS
# --------------------------------------------------

def test_download_file_success(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    file_path = tmp_path / "testfile.pdf"
    file_content = b"%PDF-1.4 test document"
    file_path.write_bytes(file_content)

    uploaded_file = create_test_file(
        db_session,
        user,
        event,
        file_path
    )

    response = client.get(
        f"/files/{uploaded_file.id}/download",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.content == file_content
    assert "document.pdf" in response.headers["content-disposition"]


def test_download_file_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.get(
        "/files/9999/download",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


def test_download_file_missing_from_storage(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    file_path = tmp_path / "missing.pdf"

    uploaded_file = create_test_file(
        db_session,
        user,
        event,
        file_path
    )

    response = client.get(
        f"/files/{uploaded_file.id}/download",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "File is missing from storage"


def test_download_file_unauthenticated(client, db_session):
    response = client.get("/files/1/download")

    assert response.status_code == 401


# --------------------------------------------------
# DELETE FILE TESTS
# --------------------------------------------------

def test_delete_file_by_owner(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    user = create_test_user(db_session)
    event = create_test_event(db_session)

    file_path = tmp_path / "testfile.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    uploaded_file = create_test_file(
        db_session,
        user,
        event,
        file_path
    )

    response = client.delete(
        f"/files/{uploaded_file.id}",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["message"] == "File deleted successfully"
    assert not file_path.exists()

    deleted_record = db_session.query(UploadedFileDB).filter(
        UploadedFileDB.id == uploaded_file.id
    ).first()

    assert deleted_record is None


def test_delete_file_by_admin(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    owner = create_test_user(
        db_session,
        username="owneruser",
        email="owner@example.com"
    )

    admin = create_test_user(
        db_session,
        username="adminuser",
        email="admin@example.com",
        role="admin"
    )

    event = create_test_event(db_session)

    file_path = tmp_path / "testfile.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    uploaded_file = create_test_file(
        db_session,
        owner,
        event,
        file_path
    )

    response = client.delete(
        f"/files/{uploaded_file.id}",
        headers=get_auth_headers(admin)
    )

    assert response.status_code == 200
    assert not file_path.exists()


def test_delete_file_by_another_user_forbidden(
    client,
    db_session,
    tmp_path,
    monkeypatch
):
    configure_upload_directory(monkeypatch, tmp_path)

    owner = create_test_user(
        db_session,
        username="owneruser",
        email="owner@example.com"
    )

    another_user = create_test_user(
        db_session,
        username="anotheruser",
        email="another@example.com"
    )

    event = create_test_event(db_session)

    file_path = tmp_path / "testfile.pdf"
    file_path.write_bytes(b"%PDF-1.4")

    uploaded_file = create_test_file(
        db_session,
        owner,
        event,
        file_path
    )

    response = client.delete(
        f"/files/{uploaded_file.id}",
        headers=get_auth_headers(another_user)
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You are not allowed to delete this file"
    assert file_path.exists()


def test_delete_file_not_found(client, db_session):
    user = create_test_user(db_session)

    response = client.delete(
        "/files/9999",
        headers=get_auth_headers(user)
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


def test_delete_file_unauthenticated(client):
    response = client.delete("/files/1")

    assert response.status_code == 401
