from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes import (
    analytics,
    auth,
    chatbot,
    detection,
    map as map_routes,
    pdf,
    reports,
    system,
)
from backend.app.core.config import get_settings
from backend.app.core.logging_config import logger
from database.init_db import init_database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s backend...", settings.APP_NAME)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    (settings.upload_path / "raw").mkdir(parents=True, exist_ok=True)
    (settings.upload_path / "annotated").mkdir(parents=True, exist_ok=True)
    settings.reports_path.mkdir(parents=True, exist_ok=True)
    init_database(seed=True)
    yield
    logger.info("Shutting down %s backend...", settings.APP_NAME)


app = FastAPI(
    title="SARTHI AI - Road Damage Intelligence & Community Reporting API",
    description=(
        "Full-stack AI road damage detection (YOLO), citizen reporting, municipal workflow management, "
        "geospatial mapping, Pandas/PySpark analytics, RAG chatbot, and ReportLab PDF generation."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception at %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error occurred."},
    )


# Mount static directories for uploaded/annotated images and generated PDFs
settings.upload_path.mkdir(parents=True, exist_ok=True)
settings.reports_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")
app.mount("/reports", StaticFiles(directory=str(settings.reports_path.parent)), name="reports")

# Register routes
app.include_router(system.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(detection.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(map_routes.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(chatbot.router, prefix="/api/v1")
app.include_router(pdf.router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "docs": "/docs",
        "health": "/health",
        "api_prefix": "/api/v1",
    }

