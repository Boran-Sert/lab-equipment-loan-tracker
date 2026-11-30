"""Veritabanına örnek kullanıcı, ekipman ve gecikmiş ödünç kaydı yükler."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Equipment, EquipmentStatus, Loan, User
from app.services import refresh_overdue_statuses

USERS = [
    ("Admin Kullanıcı", "admin@labequ.local", "admin123", "admin"),
    ("Ayşe Yılmaz", "ayse@labequ.local", "ogrenci123", "student"),
    ("Mehmet Demir", "mehmet@labequ.local", "ogrenci123", "student"),
    ("Zeynep Kaya", "zeynep@labequ.local", "ogrenci123", "student"),
    ("Can Öztürk", "can@labequ.local", "ogrenci123", "student"),
    ("Elif Şahin", "elif@labequ.local", "ogrenci123", "student"),
]

EQUIPMENT_TYPES = [
    ("Osiloskop", "Ölçüm", "OSC"),
    ("Multimetre", "Ölçüm", "MUL"),
    ("Sinyal Jeneratörü", "Ölçüm", "SIG"),
    ("Dizüstü Bilgisayar", "Bilgisayar", "LAP"),
    ("Raspberry Pi 5", "Bilgisayar", "RPI"),
    ("Arduino Uno", "Bilgisayar", "ARD"),
    ("Ağ Anahtarı", "Ağ", "SWT"),
    ("Yönlendirici", "Ağ", "RTR"),
    ("Kablo Test Cihazı", "Ağ", "CBL"),
    ("Lehim İstasyonu", "Elektronik", "LHM"),
]

LABS = ["Lab-A", "Lab-B", "Lab-C"]


def seed_users(db: Session) -> None:
    """Listede olup veritabanında bulunmayan kullanıcıları ekler."""
    for full_name, email, password, role in USERS:
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(User(full_name=full_name, email=email, password_hash=hash_password(password), role=role))
    db.commit()


def seed_equipment(db: Session) -> None:
    """Her laboratuvar için her ekipman türünden bir tane ekler."""
    for name, category, code in EQUIPMENT_TYPES:
        for lab in LABS:
            serial_no = f"{code}-{lab[-1]}-001"
            if db.scalar(select(Equipment).where(Equipment.serial_no == serial_no)) is None:
                db.add(Equipment(name=name, category=category, serial_no=serial_no, lab_name=lab))
    db.commit()


def seed_overdue_loan(db: Session) -> None:
    """Gecikme ekranını göstermek için son tarihi geçmiş bir ödünç ekler."""
    equipment = db.scalar(select(Equipment).where(Equipment.serial_no == "OSC-A-001"))
    if db.scalar(select(Loan).where(Loan.equipment_id == equipment.id)) is not None:
        return
    student = db.scalar(select(User).where(User.email == "ayse@labequ.local"))
    borrowed_at = datetime.now(timezone.utc) - timedelta(days=10)
    db.add(
        Loan(
            user_id=student.id,
            equipment_id=equipment.id,
            borrowed_at=borrowed_at,
            due_date=borrowed_at + timedelta(days=7),
        )
    )
    equipment.status = EquipmentStatus.ON_LOAN
    db.commit()
    refresh_overdue_statuses(db)


def main() -> None:
    """Tabloları oluşturur ve örnek verileri yükler."""
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_users(db)
        seed_equipment(db)
        seed_overdue_loan(db)
    print("Örnek veriler yüklendi.")


if __name__ == "__main__":
    main()
