from fastapi import FastAPI

from .api import router
from .db import init_db

app = FastAPI(title="Personal Scheduler")
app.include_router(router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}
