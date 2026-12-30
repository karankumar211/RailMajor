"""RailOpt AI - FastAPI Application Entrypoint
Wires centralized REST API routers under /api and /api/v1, native WebSocket at /ws,
CORS configuration for the React frontend, request logging middleware,
global exception handling, and database lifecycle management.
"""
from datetime import UTC, datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session

from fastapi.responses import JSONResponse
from app.domain.events import TransitionError
from app.config import settings
from app.middlewares.logging_middleware import logging_middleware
from app.middlewares.error_handler import global_exception_handler
from app.sockets.ws_manager import ws_manager

from app.database.db import SessionLocal, get_db, check_db_connection
from app.database.models import User
from app.auth.security import hash_password
from app.routes.api_router import api_router
from app.schemas.schemas import HealthResponse, RootInfoResponse


# -----------------------------------------------------------------------------
# Application Lifespan: Explicit development demo provisioning
# -----------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.database import db as storage
    storage.check_revision()
    # Alembic owns schema creation. Never provision accounts implicitly.
    if settings.ENABLE_DEMO:
        with SessionLocal() as db:
            if not db.query(User).filter_by(username="controller").first():
                db.add(User(user_id="USR_CONTROLLER_01", username="controller",
                            hashed_password=hash_password(settings.DEMO_PASSWORD.get_secret_value()),
                            role="controller"))
                db.commit()

    yield

    # 2. Shutdown: cleanly close open connections
    print("[INFO] Shutting down RailOpt AI backend services.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="RailOpt AI - Digital Twin-Driven Decision Support for Real-Time Railway Traffic Control",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# -----------------------------------------------------------------------------
# CORS Middleware Configuration (for Vite Frontend Development)
# -----------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware
@app.middleware("http")
async def request_logging_middleware(request, call_next):
    return await logging_middleware(request, call_next)

# Global unhandled exception handler
app.add_exception_handler(Exception, global_exception_handler)


@app.exception_handler(TransitionError)
async def transition_error(request, exc):
    return JSONResponse(status_code=exc.status, content={"detail": {"code": exc.code, **exc.details}})


# -----------------------------------------------------------------------------
# Centralized API Router Registration
# Mounts routers under /api and /api/v1
# -----------------------------------------------------------------------------
app.include_router(api_router, prefix="/api")
app.include_router(api_router, prefix=settings.API_V1_STR)


# -----------------------------------------------------------------------------
# Root & Direct Health Check Endpoints
# -----------------------------------------------------------------------------
@app.get("/", response_model=RootInfoResponse, tags=["System"])
def root_info():
    """System information root route."""
    return RootInfoResponse(
        app=settings.PROJECT_NAME,
        version=settings.VERSION,
        status="ONLINE",
        docs="/docs",
        health="/api/health",
        api_v1=settings.API_V1_STR,
    )


@app.get("/api/health", response_model=HealthResponse, tags=["Health & Diagnostics"])
@app.get("/health", response_model=HealthResponse, tags=["Health & Diagnostics"])
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint probing database connectivity and system status."""
    db_status = check_db_connection()
    is_healthy = "unhealthy" not in str(db_status.get("status", "")).lower()

    return HealthResponse(
        status="healthy" if is_healthy else "degraded",
        app=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        database=db_status,
        timestamp=datetime.now(UTC).isoformat(),
    )


# -----------------------------------------------------------------------------
# Native WebSocket Push Layer (/ws)
# Broadcasts: conflict.created, recommendation.ready, decision.recorded
# -----------------------------------------------------------------------------
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
