"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db.engine import init_db
from app.api.schedule import router as schedule_router
from app.api.recommendations import router as recommendations_router
from app.api.quantum import router as quantum_router
from app.web.router import router as web_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="Quantum Meeting Scheduler",
    description="Meeting optimization using Pasqal neutral atom quantum computing",
    version="0.1.0",
    lifespan=lifespan,
)

# Static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# API routes
app.include_router(schedule_router)
app.include_router(recommendations_router)
app.include_router(quantum_router)

# Web routes (HTML pages)
app.include_router(web_router)
