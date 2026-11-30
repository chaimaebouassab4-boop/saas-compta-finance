
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from .routers import invoices

app = FastAPI(
    title="Mizane - Traitement des factures",
    version="1.0.0"
)

app.include_router(invoices.router)


@app.get("/")
def home():
    return {
        "message": "API Traitement des factures",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "ok"}
