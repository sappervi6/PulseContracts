# app/main.py
# Entrypoint. `uvicorn app.main:app --reload` and you're in business.

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app import models  # noqa: F401 - registers models on Base.metadata
from app.routers import projects, documents, findings, dashboard, assistant

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="PulseIQ Contract IQ",
    description="AV project delivery intelligence: contract/spec analysis with mandatory human review.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(findings.router)
app.include_router(dashboard.router)
app.include_router(assistant.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_provider": settings.LLM_PROVIDER}
