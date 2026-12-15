from fastapi import FastAPI
from sqlalchemy import text

from .routers import invoices
from .database import engine


app = FastAPI(
    title="Mizane - Traitement des factures",
    version="1.0.0",
)

app.include_router(invoices.router)


@app.get("/")
def home():
    return {
        "message": "API Traitement des factures",
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "connected",
        }

    except Exception:
        return {
            "status": "error",
            "database": "unavailable",
        }