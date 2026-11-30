"""FastAPI uygulamasını, oturum ara katmanını ve route'ları bir araya getirir."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import SECRET_KEY
from app.database import Base, engine
from app.routes import admin_routes, auth_routes, equipment_routes, loan_routes


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Uygulama açılırken eksik tabloları oluşturur."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(auth_routes.router)
app.include_router(equipment_routes.router)
app.include_router(loan_routes.router)
app.include_router(admin_routes.router)


@app.get("/")
def index() -> RedirectResponse:
    """Ana sayfayı ekipman listesine yönlendirir."""
    return RedirectResponse("/equipment")
