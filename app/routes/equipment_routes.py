"""Ekipman listesini ve filtrelerini sunar."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Equipment, EquipmentStatus
from app.routes import redirect, templates
from app.services import ALLOWED_LOAN_DAYS, refresh_overdue_statuses

router = APIRouter()


@router.get("/equipment", response_class=HTMLResponse)
def equipment_list(
    request: Request,
    category: str = "",
    lab: str = "",
    status: str = "",
    db: Session = Depends(get_db),
) -> Response:
    """Ekipmanları kategori, laboratuvar ve duruma göre filtreleyerek listeler."""
    user = get_current_user(request, db)
    if user is None:
        return redirect("/login")
    refresh_overdue_statuses(db)

    query = select(Equipment).order_by(Equipment.lab_name, Equipment.name)
    if category:
        query = query.where(Equipment.category == category)
    if lab:
        query = query.where(Equipment.lab_name == lab)
    if status:
        query = query.where(Equipment.status == status)

    return templates.TemplateResponse(
        request,
        "equipment_list.html",
        {
            "user": user,
            "equipment": db.scalars(query).all(),
            "categories": db.scalars(select(Equipment.category).distinct().order_by(Equipment.category)).all(),
            "labs": db.scalars(select(Equipment.lab_name).distinct().order_by(Equipment.lab_name)).all(),
            "statuses": list(EquipmentStatus),
            "loan_days": ALLOWED_LOAN_DAYS,
            "selected": {"category": category, "lab": lab, "status": status},
        },
    )
