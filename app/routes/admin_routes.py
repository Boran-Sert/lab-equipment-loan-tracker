"""Admin için ekipman yönetimi ve tüm ödünçlerin listesini sunar."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Equipment, EquipmentStatus, Loan
from app.routes import flash, redirect, templates
from app.services import end_maintenance, refresh_overdue_statuses, start_maintenance

router = APIRouter(prefix="/admin")

FORBIDDEN = "Bu işlem için yetkiniz yok."


@router.get("/equipment/new", response_class=HTMLResponse)
def new_equipment_form(request: Request, db: Session = Depends(get_db)) -> Response:
    """Boş ekipman formunu gösterir."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    return templates.TemplateResponse(
        request, "admin/equipment_form.html", {"user": user, "equipment": None}
    )


@router.post("/equipment/new")
def create_equipment(
    request: Request,
    name: str = Form(),
    category: str = Form(),
    serial_no: str = Form(),
    lab_name: str = Form(),
    db: Session = Depends(get_db),
) -> Response:
    """Formdaki bilgilerle yeni bir ekipman ekler."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    db.add(Equipment(name=name, category=category, serial_no=serial_no, lab_name=lab_name))
    try:
        db.commit()
    except IntegrityError:
        flash(request, "Bu seri numarası zaten kayıtlı.")
        return redirect("/admin/equipment/new")
    flash(request, "Ekipman eklendi.")
    return redirect("/equipment")


@router.get("/equipment/{equipment_id}/edit", response_class=HTMLResponse)
def edit_equipment_form(request: Request, equipment_id: int, db: Session = Depends(get_db)) -> Response:
    """Ekipmanın mevcut bilgileriyle dolu formu gösterir."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    equipment = db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=404, detail="Ekipman bulunamadı.")
    return templates.TemplateResponse(
        request, "admin/equipment_form.html", {"user": user, "equipment": equipment}
    )


@router.post("/equipment/{equipment_id}/edit")
def update_equipment(
    request: Request,
    equipment_id: int,
    name: str = Form(),
    category: str = Form(),
    serial_no: str = Form(),
    lab_name: str = Form(),
    db: Session = Depends(get_db),
) -> Response:
    """Ekipmanın bilgilerini formdaki değerlerle günceller."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    equipment = db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=404, detail="Ekipman bulunamadı.")
    equipment.name = name
    equipment.category = category
    equipment.serial_no = serial_no
    equipment.lab_name = lab_name
    try:
        db.commit()
    except IntegrityError:
        flash(request, "Bu seri numarası zaten kayıtlı.")
        return redirect(f"/admin/equipment/{equipment_id}/edit")
    flash(request, "Ekipman güncellendi.")
    return redirect("/equipment")


@router.post("/equipment/{equipment_id}/maintenance/start")
def start_equipment_maintenance(request: Request, equipment_id: int, db: Session = Depends(get_db)) -> Response:
    """Ekipmanı bakıma alır."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    try:
        start_maintenance(db, equipment_id)
        flash(request, "Ekipman bakıma alındı.")
    except ValueError as error:
        flash(request, str(error))
    return redirect("/equipment")


@router.post("/equipment/{equipment_id}/maintenance/end")
def end_equipment_maintenance(request: Request, equipment_id: int, db: Session = Depends(get_db)) -> Response:
    """Ekipmanı bakımdan çıkarır."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    try:
        end_maintenance(db, equipment_id)
        flash(request, "Ekipman bakımdan çıkarıldı.")
    except ValueError as error:
        flash(request, str(error))
    return redirect("/equipment")


@router.get("/loans", response_class=HTMLResponse)
def all_loans(request: Request, overdue: bool = False, db: Session = Depends(get_db)) -> Response:
    """Tüm ödünçleri veya yalnızca gecikenleri listeler."""
    user = get_current_user(request, db)
    if user is None or user.role != "admin":
        raise HTTPException(status_code=403, detail=FORBIDDEN)
    refresh_overdue_statuses(db)
    query = select(Loan).order_by(Loan.borrowed_at.desc())
    if overdue:
        query = query.join(Loan.equipment).where(
            Loan.returned_at.is_(None), Equipment.status == EquipmentStatus.OVERDUE
        )
    return templates.TemplateResponse(
        request,
        "admin/loans.html",
        {"user": user, "loans": db.scalars(query).all(), "overdue": overdue},
    )
