
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from models import EventDB, ExpenseDB, UserDB
from routers.auth import get_current_user, require_admin
from schemas import Expense, ExpenseResponse, ExpensetotalResponse

router = APIRouter(
    prefix="/expenses",
    tags=["Expenses"]
)


@router.post("/", status_code=201, response_model=ExpenseResponse)
def create_expense(
    expense: Expense,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    event = db.query(EventDB).filter(
        EventDB.id == expense.event_id
    ).first()

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    expense_db = ExpenseDB(
        purpose=expense.purpose,
        amount=expense.amount,
        category=expense.category,
        date=expense.date,
        status=expense.status,
        event_id=expense.event_id
    )

    db.add(expense_db)
    db.commit()
    db.refresh(expense_db)

    return expense_db


@router.get("/", status_code=200, response_model=list[ExpenseResponse])
def get_expenses(
    category: str | None = None,
    status: str | None = None,
    sort_by: Literal["date", "amount"] = Query("date"),
    sort_order: Literal["asc", "desc"] = Query("asc"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(ExpenseDB)

    # Filtering
    if category:
        query = query.filter(
            ExpenseDB.category == category
        )

    if status:
        query = query.filter(
            ExpenseDB.status == status
        )

    # Sorting
    sort_column = (
        ExpenseDB.date
        if sort_by == "date"
        else ExpenseDB.amount
    )

    if sort_order == "desc":
        query = query.order_by(
            sort_column.desc(),
            ExpenseDB.id.asc()
        )
    else:
        query = query.order_by(
            sort_column.asc(),
            ExpenseDB.id.asc()
        )

    # Pagination
    expenses = (
        query
        .offset(skip)
        .limit(limit)
        .all()
    )

    return expenses


@router.get("/total", status_code=200, response_model=ExpensetotalResponse)
def get_total_expenses(
    db: Session = Depends(get_db)
):
    total_expenses = db.query(
        func.sum(ExpenseDB.amount)
    ).scalar()

    return {
        "total_expenses": total_expenses
    }


@router.get("/{expense_id}", status_code=200, response_model=ExpenseResponse)
def get_single_expense(
    expense_id: int,
    db: Session = Depends(get_db)
):
    expense = db.query(ExpenseDB).filter(
        ExpenseDB.id == expense_id
    ).first()

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    return expense


@router.put("/{expense_id}", status_code=200, response_model=ExpenseResponse)
def update_expense(
    expense_id: int,
    expense: Expense,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    expense_db = db.query(ExpenseDB).filter(
        ExpenseDB.id == expense_id
    ).first()

    if expense_db is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    expense_db.purpose = expense.purpose
    expense_db.amount = expense.amount
    expense_db.category = expense.category
    expense_db.date = expense.date
    expense_db.status = expense.status

    db.commit()
    db.refresh(expense_db)

    return expense_db


@router.delete("/{expense_id}", status_code=204)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_admin)
):
    expense_db = db.query(ExpenseDB).filter(
        ExpenseDB.id == expense_id
    ).first()

    if expense_db is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    db.delete(expense_db)
    db.commit()
