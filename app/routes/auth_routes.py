"""Giriş ve çıkış sayfalarını sunar."""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import verify_password
from app.database import get_db
from app.models import User
from app.routes import flash, redirect, templates

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request) -> HTMLResponse:
    """Giriş formunu gösterir."""
    return templates.TemplateResponse(request, "login.html", {"user": None})


@router.post("/login")
def login(
    request: Request,
    email: str = Form(),
    password: str = Form(),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """E-posta ve şifreyi doğrulayıp kullanıcıyı oturuma alır."""
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not verify_password(password, user.password_hash):
        flash(request, "E-posta veya şifre hatalı.")
        return redirect("/login")
    request.session["user_id"] = user.id
    return redirect("/equipment")


@router.post("/logout")
def logout(request: Request) -> RedirectResponse:
    """Oturumu kapatıp giriş sayfasına döner."""
    request.session.clear()
    return redirect("/login")
