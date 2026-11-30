"""Kullanıcı, ekipman ve ödünç tablolarının modellerini tanımlar."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class EquipmentStatus(StrEnum):
    """Bir ekipmanın alabileceği dört durumu listeler."""

    AVAILABLE = "AVAILABLE"
    ON_LOAN = "ON_LOAN"
    OVERDUE = "OVERDUE"
    MAINTENANCE = "MAINTENANCE"


class User(Base):
    """Sisteme giriş yapan öğrenci veya admin kullanıcısıdır."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(190), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(60))
    role: Mapped[str] = mapped_column(String(20))


class Equipment(Base):
    """Laboratuvarda ödünç verilebilen bir ekipmandır."""

    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    serial_no: Mapped[str] = mapped_column(String(60), unique=True)
    lab_name: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default=EquipmentStatus.AVAILABLE)


class Loan(Base):
    """Bir ekipmanın bir kullanıcıya ödünç verilme kaydıdır."""

    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), index=True)
    borrowed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship()
    equipment: Mapped[Equipment] = relationship()
