"""Ortam değişkenlerini okuyan tek yerdir."""

import os

from dotenv import load_dotenv

load_dotenv()


def read_required(name: str) -> str:
    """Zorunlu bir ortam değişkenini okur, yoksa uygulamayı durdurur."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} ortam değişkeni tanımlı değil.")
    return value


DATABASE_URL = read_required("DATABASE_URL")
SECRET_KEY = read_required("SECRET_KEY")
