from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import router

app = FastAPI(title="Consolidador DECON-COMAER")
app.include_router(router, prefix="/api")

_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():  # execução local: serve o frontend já compilado
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
