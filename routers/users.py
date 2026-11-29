
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from models import UserDB
from security import hash_password
from routers.auth import create_access_token

from database import get_db
from models import UserDB
from schemas import UserResponse, UserRoleUpdate, UserStatusUpdate
from routers.auth import get_current_user, require_admin

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: UserDB = Depends(get_current_user)
):
    return current_user


@router.get("/", response_model=list[UserResponse])
def get_all_users(
    role: str | None = None,
    is_active: bool | None = None,
    sort_by: Literal["id", "role"] = Query("id"),
    sort_order: Literal["asc", "desc"] = Query("asc"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_admin)
):
    query = db.query(UserDB)

    # Filtering
    if role:
        query = query.filter(
            UserDB.role == role
        )

    if is_active is not None:
        query = query.filter(
            UserDB.is_active == is_active
        )

    # Sorting
    sort_column = (
        UserDB.id
        if sort_by == "id"
        else UserDB.role
    )

    if sort_order == "desc":
        query = query.order_by(
            sort_column.desc(),
            UserDB.id.asc()
        )
    else:
        query = query.order_by(
            sort_column.asc(),
            UserDB.id.asc()
        )

    # Pagination
    users = (
        query
        .offset(skip)
        .limit(limit)
        .all()
    )

    return users


@router.patch("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: int,
    role_update: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_admin)
):
    user = db.query(UserDB).filter(
        UserDB.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if current_user.id == user_id and role_update.role != "admin":
        raise HTTPException(
            status_code=400,
            detail="You cannot remove your own admin role"
        )

    if (
        user.role == "admin"
        and user.is_active
        and role_update.role != "admin"
    ):
        active_admins = db.query(UserDB).filter(
            UserDB.role == "admin",
            UserDB.is_active == True
        ).count()

        if active_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot remove the role of the last active admin"
            )

    user.role = role_update.role

    db.commit()
    db.refresh(user)

    return user


@router.patch("/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: int,
    status_update: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_admin)
):
    user = db.query(UserDB).filter(
        UserDB.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if current_user.id == user_id and not status_update.is_active:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate your own account"
        )

    if (
        user.role == "admin"
        and user.is_active
        and not status_update.is_active
    ):
        active_admins = db.query(UserDB).filter(
            UserDB.role == "admin",
            UserDB.is_active == True
        ).count()

        if active_admins <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate the last active admin"
            )

    user.is_active = status_update.is_active

    db.commit()
    db.refresh(user)

    return user



