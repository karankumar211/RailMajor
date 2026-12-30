"""RailOpt AI - Centralized API Router
Aggregates and mounts all subsystem routers under a unified routing hub:
- Authentication & RBAC
- Infrastructure & Digital Twin Telemetry
- Interval-Overlap Conflict Detection
- Recommendations & Decision Ingestion
- What-If Simulation Sandbox
- Regulatory Audit Ledger
- Deterministic Scenario Management
- System Health Diagnostics
"""
from datetime import UTC, datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.database.db import get_db, check_db_connection
from app.schemas.schemas import HealthResponse

from app.routes import twin_routes, canonical_conflicts, validation, dispatch, optimization
from app.routes.auth_routes import router as auth_router
from app.routes.section_routes import router as section_router
from app.routes.conflict_routes import router as conflict_router
from app.routes.recommendation_routes import router as recommendation_router
from app.routes.scenario_routes import router as scenario_router
from app.routes.audit_routes import router as audit_router
from app.routes.simulation_routes import router as simulation_router

# Root API Router
api_router = APIRouter()

# -----------------------------------------------------------------------------
# Diagnostics & Health Check Route
# Available at /api/health and /api/v1/health
# -----------------------------------------------------------------------------
@api_router.get("/health", response_model=HealthResponse, tags=["Health & Diagnostics"])
def api_health_check(db: Session = Depends(get_db)):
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
# Sub-router Registrations
# -----------------------------------------------------------------------------
async def legacy_only(request: Request):
    # Refuse explicit selection rather than falling back to an unrelated legacy record.
    selectors = request.query_params.getlist("scenario_id") + request.headers.getlist("x-scenario-id")
    if request.method == "POST" and await request.body():
        try:
            body = await request.json()
        except ValueError as exc:
            raise HTTPException(422, "Expected JSON") from exc
        if isinstance(body, dict):
            pending = [body]
            while pending:
                item = pending.pop()
                if isinstance(item, dict):
                    if {"validation_status", "validation_id", "snapshot_fingerprint", "selected_route", "plan"} & item.keys():
                        raise HTTPException(422, "Canonical plans require scenario validation")
                    pending.extend(item.values())
                elif isinstance(item, list):
                    pending.extend(item)
            actions = body.get("actions", [])
            for item in [body] + (actions if isinstance(actions, list) else []):
                if isinstance(item, dict) and "scenario_id" in item:
                    selectors.append(item["scenario_id"])
    if any(key not in ("legacy", "default") for key in selectors):
        raise HTTPException(404, "This endpoint only supports the legacy dataset")


api_router.include_router(auth_router)
api_router.include_router(scenario_router)
api_router.include_router(twin_routes.router)
api_router.include_router(canonical_conflicts.router)
api_router.include_router(validation.router)
api_router.include_router(dispatch.router)
api_router.include_router(optimization.router)
api_router.include_router(twin_routes.sockets)
for legacy_router in (section_router, conflict_router, recommendation_router, audit_router, simulation_router):
    api_router.include_router(legacy_router, dependencies=[Depends(legacy_only)])
