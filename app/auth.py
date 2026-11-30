"""Şifre hashleme ve oturumdaki kullanıcıyı bulma işlerini yapar."""

import bcrypt
from fastapi import Request
from sqlalchemy.orm import Session

from app.models import User


def hash_password(password: str) -> str:
    """Düz şifreyi bcrypt ile hashler."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Düz şifrenin kayıtlı hash ile eşleşip eşleşmediğini söyler."""
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def get_current_user(request: Request, db: Session) -> User | None:
    """Oturumdaki kullanıcıyı veritabanından getirir."""
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    return db.get(User, user_id)
