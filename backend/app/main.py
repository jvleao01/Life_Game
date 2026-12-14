from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import attributes, auth, dashboard, history, me, tasks, today, uploads

app = FastAPI(title="Life Game API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(attributes.router)
app.include_router(tasks.router)
app.include_router(today.router)
app.include_router(dashboard.router)
app.include_router(history.router)
app.include_router(uploads.router)

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir, check_dir=False), name="uploads")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
