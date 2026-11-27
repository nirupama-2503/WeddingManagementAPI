
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from exceptions import EventNotFoundException
from models import EventDB, UserDB, ExpenseDB, GuestDB
from schemas import Event, EventResponse, EventStatusUpdate, ExpenseResponse
from routers.auth import get_current_user, require_admin
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/events",
    tags=["Events"]
)


@router.post("/", status_code=201, response_model=EventResponse)
def create_event(
    event: Event,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    event_db = EventDB(
        event_name=event.event_name,
        date=event.date,
        time=event.time,
        venue=event.venue,
        description=event.description,
        status=event.status
    )

    db.add(event_db)
    db.commit()
    db.refresh(event_db)

    logger.info(
        "Event created successfully: event_id=%s, user_id=%s",
        event_db.id,
        current_user.id
    )

    return event_db


@router.get("/", status_code=200, response_model=list[EventResponse])
def get_events(
    status: str | None = None,
    sort_order: Literal["asc", "desc"] = Query("asc"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(EventDB)

    # Filtering
    if status:
        query = query.filter(EventDB.status == status)

    # Sorting
    if sort_order == "desc":
        query = query.order_by(
            EventDB.date.desc(),
            EventDB.id.asc()
        )
    else:
        query = query.order_by(
            EventDB.date.asc(),
            EventDB.id.asc()
        )

    # Pagination
    return (
        query
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{event_id}", status_code=200, response_model=EventResponse)
def get_single_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if event is None:
        logger.warning("Event not found: event_id=%s", event_id)
        raise EventNotFoundException("Event not found")

    logger.info("Event retrieved successfully: event_id=%s", event_id)

    return event


@router.get("/{event_id}/expenses", status_code=200, response_model=list[ExpenseResponse])
def get_event_expenses(
    event_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    event = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return (
        db.query(ExpenseDB)
        .filter(ExpenseDB.event_id == event_id)
        .order_by(ExpenseDB.id)
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{event_id}/guests")
def get_event_guests(
    event_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    event = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return (
        db.query(GuestDB)
        .filter(GuestDB.events.any(EventDB.id == event_id))
        .order_by(GuestDB.id)
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.put("/{event_id}", status_code=200, response_model=EventResponse)
def update_event(
    event_id: int,
    event: Event,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event_db = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if event_db is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    event_db.event_name = event.event_name
    event_db.date = event.date
    event_db.time = event.time
    event_db.venue = event.venue
    event_db.description = event.description
    event_db.status = event.status

    db.commit()
    db.refresh(event_db)

    return event_db


@router.delete("/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    current_user: UserDB = Depends(require_admin),
    db: Session = Depends(get_db)
):
    event_db = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if event_db is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    db.delete(event_db)
    db.commit()


@router.patch("/{event_id}", status_code=200, response_model=EventResponse)
def update_event_status(
    event_id: int,
    status_update: EventStatusUpdate,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event_db = db.query(EventDB).filter(
        EventDB.id == event_id
    ).first()

    if event_db is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    event_db.status = status_update.status

    db.commit()
    db.refresh(event_db)

    return event_db
