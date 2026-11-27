
import logging
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from models import EventDB, UploadedFileDB, UserDB
from schemas import UploadedFileResponse
from routers.auth import get_current_user
from file_storage import UPLOAD_DIR, save_uploaded_file


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/files",
    tags=["File Uploads"]
)


@router.post(
    "/events/{event_id}",
    response_model=UploadedFileResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_event_file(
    event_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    event = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    try:
        file_data = await save_uploaded_file(file)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )

    uploaded_file = UploadedFileDB(
        original_filename=file_data["original_filename"],
        stored_filename=file_data["stored_filename"],
        content_type=file_data["content_type"],
        file_size=file_data["file_size"],
        file_path=file_data["file_path"],
        event_id=event_id,
        uploaded_by=current_user.id
    )

    try:
        db.add(uploaded_file)
        db.commit()
        db.refresh(uploaded_file)

    except Exception:
        db.rollback()

        stored_path = UPLOAD_DIR / file_data["stored_filename"]

        if stored_path.exists():
            stored_path.unlink()

        logger.exception("Failed to save uploaded file metadata")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save uploaded file"
        )

    logger.info(
        "File uploaded: file_id=%s, event_id=%s, user_id=%s",
        uploaded_file.id,
        event_id,
        current_user.id
    )

    return uploaded_file


@router.get(
    "/events/{event_id}",
    response_model=list[UploadedFileResponse]
)
def get_event_files(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    event = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found"
        )

    files = db.query(UploadedFileDB).filter(
        UploadedFileDB.event_id == event_id
    ).order_by(
        UploadedFileDB.uploaded_at.desc()
    ).all()

    return files


@router.get("/{file_id}/download")
def download_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    uploaded_file = db.query(UploadedFileDB).filter(
        UploadedFileDB.id == file_id
    ).first()

    if not uploaded_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    file_path = UPLOAD_DIR / uploaded_file.stored_filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File is missing from storage"
        )

    return FileResponse(
        path=file_path,
        media_type=uploaded_file.content_type,
        filename=uploaded_file.original_filename
    )


@router.delete("/{file_id}")
def delete_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    uploaded_file = db.query(UploadedFileDB).filter(
        UploadedFileDB.id == file_id
    ).first()

    if not uploaded_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    if (
        current_user.role != "admin"
        and uploaded_file.uploaded_by != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to delete this file"
        )

    file_path = UPLOAD_DIR / uploaded_file.stored_filename

    try:
        db.delete(uploaded_file)
        db.commit()

    except Exception:
        db.rollback()

        logger.exception(
            "Failed to delete file metadata: file_id=%s",
            file_id
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete file"
        )

    if file_path.is_file():
        file_path.unlink()

    logger.info(
        "File deleted: file_id=%s, user_id=%s",
        file_id,
        current_user.id
    )

    return {
        "message": "File deleted successfully"
    }
