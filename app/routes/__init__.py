"""Route modüllerinin ortak kullandığı şablon ve yönlendirme yardımcılarını tanımlar."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.services import STATUS_LABELS

TURKEY_TIME = timezone(timedelta(hours=3))

templates = Jinja2Templates(directory=Path(__file__).parent.parent / "templates")
templates.env.globals["STATUS_LABELS"] = STATUS_LABELS


def local_time(value: datetime) -> str:
    """Zaman damgasını Türkiye saatine çevirip okunur biçimde yazar."""
    return value.astimezone(TURKEY_TIME).strftime("%d.%m.%Y %H:%M")


templates.env.filters["local_time"] = local_time


def flash(request: Request, message: str) -> None:
    """Bir sonraki sayfada gösterilecek mesajı oturuma yazar."""
    request.session["flash"] = message


def redirect(url: str) -> RedirectResponse:
    """Form gönderiminden sonra verilen adrese yönlendirir."""
    return RedirectResponse(url, status_code=303)
