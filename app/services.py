"""Ödünç alma, iade, bakım ve gecikme kontrolü işlemlerini yürütür."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Equipment, EquipmentStatus, Loan

ALLOWED_LOAN_DAYS = (3, 7, 14)
UPCOMING_DAYS = 3

ALLOWED_TRANSITIONS = {
    EquipmentStatus.AVAILABLE: {EquipmentStatus.ON_LOAN, EquipmentStatus.MAINTENANCE},
    EquipmentStatus.ON_LOAN: {EquipmentStatus.OVERDUE, EquipmentStatus.AVAILABLE},
    EquipmentStatus.OVERDUE: {EquipmentStatus.AVAILABLE},
    EquipmentStatus.MAINTENANCE: {EquipmentStatus.AVAILABLE},
}

STATUS_LABELS = {
    EquipmentStatus.AVAILABLE: "Müsait",
    EquipmentStatus.ON_LOAN: "Ödünçte",
    EquipmentStatus.OVERDUE: "Gecikmiş",
    EquipmentStatus.MAINTENANCE: "Bakımda",
}


def change_status(equipment: Equipment, new_status: EquipmentStatus) -> None:
    """Ekipmanın durumunu yalnızca izin verilen bir geçişse değiştirir."""
    current = EquipmentStatus(equipment.status)
    if new_status not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(f"Ekipman şu anda {STATUS_LABELS[current].lower()} olduğu için bu işlem yapılamaz.")
    equipment.status = new_status


def get_locked_equipment(db: Session, equipment_id: int) -> Equipment:
    """Ekipmanı başka isteklerin aynı anda değiştirmemesi için kilitleyerek getirir."""
    equipment = db.get(Equipment, equipment_id, with_for_update=True)
    if equipment is None:
        raise ValueError("Ekipman bulunamadı.")
    return equipment


def borrow_equipment(db: Session, user_id: int, equipment_id: int, days: int) -> Loan:
    """Müsait bir ekipmanı seçilen gün sayısı kadar öğrenciye ödünç verir."""
    if days not in ALLOWED_LOAN_DAYS:
        raise ValueError("Ödünç süresi 3, 7 veya 14 gün olmalıdır.")
    equipment = get_locked_equipment(db, equipment_id)
    change_status(equipment, EquipmentStatus.ON_LOAN)
    now = datetime.now(timezone.utc)
    loan = Loan(
        user_id=user_id,
        equipment_id=equipment_id,
        borrowed_at=now,
        due_date=now + timedelta(days=days),
    )
    db.add(loan)
    db.commit()
    return loan


def return_loan(db: Session, user_id: int, loan_id: int) -> None:
    """Kullanıcının kendi aktif ödüncünü iade eder ve ekipmanı müsait yapar."""
    loan = db.get(Loan, loan_id, with_for_update=True)
    if loan is None or loan.user_id != user_id:
        raise ValueError("Ödünç kaydı bulunamadı.")
    if loan.returned_at is not None:
        raise ValueError("Bu ödünç zaten iade edilmiş.")
    change_status(loan.equipment, EquipmentStatus.AVAILABLE)
    loan.returned_at = datetime.now(timezone.utc)
    db.commit()


def start_maintenance(db: Session, equipment_id: int) -> None:
    """Müsait bir ekipmanı bakıma alır."""
    change_status(get_locked_equipment(db, equipment_id), EquipmentStatus.MAINTENANCE)
    db.commit()


def end_maintenance(db: Session, equipment_id: int) -> None:
    """Bakımdaki bir ekipmanı tekrar müsait yapar."""
    change_status(get_locked_equipment(db, equipment_id), EquipmentStatus.AVAILABLE)
    db.commit()


def refresh_overdue_statuses(db: Session) -> int:
    """Son tarihi geçmiş ödünçleri bulup ekipmanlarını gecikmiş durumuna geçirir."""
    overdue_equipment_ids = select(Loan.equipment_id).where(
        Loan.returned_at.is_(None),
        Loan.due_date < datetime.now(timezone.utc),
    )
    result = db.execute(
        update(Equipment)
        .where(
            Equipment.status == EquipmentStatus.ON_LOAN,
            Equipment.id.in_(overdue_equipment_ids),
        )
        .values(status=EquipmentStatus.OVERDUE)
    )
    db.commit()
    return result.rowcount


def get_loan_summary(db: Session, user_id: int) -> dict[str, int]:
    """Kullanıcının bu ay aldığı, aktif, yaklaşan ve geciken ödünç sayılarını verir."""
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    loans = db.scalars(select(Loan).where(Loan.user_id == user_id)).all()
    active = [loan for loan in loans if loan.returned_at is None]
    return {
        "this_month": sum(loan.borrowed_at >= month_start for loan in loans),
        "active": len(active),
        "upcoming": sum(now <= loan.due_date <= now + timedelta(days=UPCOMING_DAYS) for loan in active),
        "overdue": sum(loan.due_date < now for loan in active),
    }
