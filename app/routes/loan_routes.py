"""Ödünç alma, iade ve kullanıcının kendi ödünçlerini gösteren sayfaları sunar."""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Loan
from app.routes import flash, redirect, templates
from app.services import borrow_equipment, get_loan_summary, refresh_overdue_statuses, return_loan

router = APIRouter()


@router.post("/equipment/{equipment_id}/borrow")
def borrow(
    request: Request,
    equipment_id: int,
    days: int = Form(),
    db: Session = Depends(get_db),
) -> Response:
    """Seçilen ekipmanı oturumdaki kullanıcıya ödünç verir."""
    user = get_current_user(request, db)
    if user is None:
        return redirect("/login")
    try:
        borrow_equipment(db, user.id, equipment_id, days)
    except ValueError as error:
        flash(request, str(error))
        return redirect("/equipment")
    flash(request, "Ekipman ödünç alındı.")
    return redirect("/loans/my")


@router.get("/loans/my", response_class=HTMLResponse)
def my_loans(request: Request, db: Session = Depends(get_db)) -> Response:
    """Oturumdaki kullanıcının ödünçlerini listeler."""
    user = get_current_user(request, db)
    if user is None:
        return redirect("/login")
    refresh_overdue_statuses(db)
    loans = db.scalars(
        select(Loan).where(Loan.user_id == user.id).order_by(Loan.borrowed_at.desc())
    ).all()
    return templates.TemplateResponse(request, "my_loans.html", {"user": user, "loans": loans})


@router.get("/profile", response_class=HTMLResponse)
def profile(request: Request, db: Session = Depends(get_db)) -> Response:
    """Kullanıcının bilgilerini, ödünç özetini ve ödünç geçmişini gösterir."""
    user = get_current_user(request, db)
    if user is None:
        return redirect("/login")
    refresh_overdue_statuses(db)
    loans = db.scalars(
        select(Loan).where(Loan.user_id == user.id).order_by(Loan.borrowed_at.desc())
    ).all()
    return templates.TemplateResponse(
        request,
        "profile.html",
        {
            "user": user,
            "summary": get_loan_summary(db, user.id),
            "active_loans": [loan for loan in loans if loan.returned_at is None],
            "past_loans": [loan for loan in loans if loan.returned_at is not None],
            "student_no": 231307000 + user.id,
        },
    )


@router.post("/loans/{loan_id}/return")
def return_equipment(request: Request, loan_id: int, db: Session = Depends(get_db)) -> Response:
    """Oturumdaki kullanıcının ödüncünü iade eder."""
    user = get_current_user(request, db)
    if user is None:
        return redirect("/login")
    try:
        return_loan(db, user.id, loan_id)
    except ValueError as error:
        flash(request, str(error))
        return redirect("/loans/my")
    flash(request, "Ekipman iade edildi.")
    return redirect("/loans/my")
