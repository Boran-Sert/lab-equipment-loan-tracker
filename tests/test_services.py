"""Servis katmanındaki ödünç, iade, bakım ve gecikme kurallarını test eder."""

from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app import services
from app.database import Base, engine
from app.models import Equipment, EquipmentStatus, Loan, User


@pytest.fixture
def db() -> Iterator[Session]:
    """Her testi sonunda geri alınan bir transaction içinde çalıştırır."""
    Base.metadata.create_all(engine)
    with engine.connect() as connection:
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        yield session
        session.close()
        transaction.rollback()


@pytest.fixture
def student(db: Session) -> User:
    """Testlerde kullanılan bir öğrenci oluşturur."""
    user = User(full_name="Test Öğrenci", email="test@test.local", password_hash="x", role="student")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def equipment(db: Session) -> Equipment:
    """Testlerde kullanılan müsait bir ekipman oluşturur."""
    item = Equipment(name="Osiloskop", category="Ölçüm", serial_no="TEST-001", lab_name="Lab-T")
    db.add(item)
    db.flush()
    return item


def test_borrow_sets_on_loan_and_due_date(db: Session, student: User, equipment: Equipment) -> None:
    """Ödünç alınan ekipman ödünçte olur ve son tarih seçilen güne göre ayarlanır."""
    loan = services.borrow_equipment(db, student.id, equipment.id, 7)
    assert equipment.status == EquipmentStatus.ON_LOAN
    assert loan.due_date - loan.borrowed_at == timedelta(days=7)


def test_borrow_rejects_invalid_days(db: Session, student: User, equipment: Equipment) -> None:
    """3, 7 veya 14 dışındaki gün sayısı reddedilir."""
    with pytest.raises(ValueError):
        services.borrow_equipment(db, student.id, equipment.id, 5)


@pytest.mark.parametrize(
    "status", [EquipmentStatus.ON_LOAN, EquipmentStatus.OVERDUE, EquipmentStatus.MAINTENANCE]
)
def test_borrow_rejects_unavailable(
    db: Session, student: User, equipment: Equipment, status: EquipmentStatus
) -> None:
    """Müsait olmayan ekipman ödünç alınamaz."""
    equipment.status = status
    with pytest.raises(ValueError):
        services.borrow_equipment(db, student.id, equipment.id, 3)


def test_return_makes_equipment_available(db: Session, student: User, equipment: Equipment) -> None:
    """İade edilen ekipman müsait olur ve ödünç kapanır."""
    loan = services.borrow_equipment(db, student.id, equipment.id, 3)
    services.return_loan(db, student.id, loan.id)
    assert equipment.status == EquipmentStatus.AVAILABLE
    assert loan.returned_at is not None


def test_return_twice_is_rejected(db: Session, student: User, equipment: Equipment) -> None:
    """Aynı ödünç ikinci kez iade edilemez."""
    loan = services.borrow_equipment(db, student.id, equipment.id, 3)
    services.return_loan(db, student.id, loan.id)
    with pytest.raises(ValueError):
        services.return_loan(db, student.id, loan.id)


def test_other_user_cannot_return(db: Session, student: User, equipment: Equipment) -> None:
    """Başka bir kullanıcı ödüncü iade edemez."""
    loan = services.borrow_equipment(db, student.id, equipment.id, 3)
    with pytest.raises(ValueError):
        services.return_loan(db, student.id + 1, loan.id)


def test_overdue_then_late_return(db: Session, student: User, equipment: Equipment) -> None:
    """Son tarihi geçen ödünç gecikmiş olur ve gecikmeli iade ekipmanı müsait yapar."""
    loan = services.borrow_equipment(db, student.id, equipment.id, 3)
    loan.due_date = datetime.now(timezone.utc) - timedelta(days=1)
    db.commit()
    assert services.refresh_overdue_statuses(db) >= 1
    db.refresh(equipment)
    assert equipment.status == EquipmentStatus.OVERDUE
    services.return_loan(db, student.id, loan.id)
    assert equipment.status == EquipmentStatus.AVAILABLE


def test_maintenance_round_trip(db: Session, equipment: Equipment) -> None:
    """Müsait ekipman bakıma alınır ve bakımdan çıkarılır."""
    services.start_maintenance(db, equipment.id)
    assert equipment.status == EquipmentStatus.MAINTENANCE
    services.end_maintenance(db, equipment.id)
    assert equipment.status == EquipmentStatus.AVAILABLE


def test_on_loan_cannot_go_to_maintenance(db: Session, student: User, equipment: Equipment) -> None:
    """Ödünçteki ekipman bakıma alınamaz."""
    services.borrow_equipment(db, student.id, equipment.id, 3)
    with pytest.raises(ValueError):
        services.start_maintenance(db, equipment.id)


def test_loan_summary_counts(db: Session, student: User, equipment: Equipment) -> None:
    """Özet; bu ay alınan, aktif, yaklaşan ve geciken ödünç sayılarını doğru verir."""
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rows = [
        (now, now + timedelta(days=2), None),
        (now, now - timedelta(days=1), None),
        (now, now + timedelta(days=10), None),
        (month_start - timedelta(days=1), now - timedelta(days=20), now - timedelta(days=21)),
    ]
    for borrowed_at, due_date, returned_at in rows:
        db.add(Loan(user_id=student.id, equipment_id=equipment.id, borrowed_at=borrowed_at, due_date=due_date, returned_at=returned_at))
    db.flush()
    assert services.get_loan_summary(db, student.id) == {"this_month": 3, "active": 3, "upcoming": 1, "overdue": 1}
