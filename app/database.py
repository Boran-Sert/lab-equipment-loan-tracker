"""Veritabanı bağlantısını, oturum üreticisini ve model tabanını tanımlar."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_size=5, max_overflow=5)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Tüm modellerin ortak tabanıdır."""


def get_db() -> Iterator[Session]:
    """İstek boyunca kullanılacak bir veritabanı oturumu sağlar."""
    with SessionLocal() as db:
        yield db
