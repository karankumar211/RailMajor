"""Advisory-only prototype events. Notifications are best effort after commit."""
import asyncio
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.auth.dependencies import get_current_user, require_controller
from app.config import settings
from app.database.db import SessionLocal, get_db
from app.domain.events import Event, TransitionError
from app.services.twin import repository as repo

prefix = "/scenarios/{scenario_id}/twin"
router = APIRouter(prefix=prefix, dependencies=[Depends(require_controller)], tags=["Digital twin"])
sockets = APIRouter(prefix=prefix)
subscribers = defaultdict(set)


@sockets.websocket("/ws")
async def subscribe(websocket: WebSocket, scenario_id: str):
    scheme, _, token = websocket.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        await websocket.close(code=4401)
        return
    try:
        with SessionLocal() as db:
            credentials = HTTPAuthorizationCredentials(scheme=scheme, credentials=token)
            await require_controller(await get_current_user(credentials, db))
            repo.scenario_for(db, scenario_id)
    except (HTTPException, TransitionError):
        await websocket.close(code=4403)
        return
    await websocket.accept()
    group = subscribers[scenario_id]
    group.add(websocket)
    try:
        await websocket.send_json({"subscribed": scenario_id})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        group.discard(websocket)
        if not group and subscribers.get(scenario_id) is group:
            subscribers.pop(scenario_id, None)


def present(state):
    return {**state.model_dump(), "snapshot_fingerprint": state.snapshot_fingerprint}


async def submit(key, event, db):
    if settings.ENVIRONMENT not in {"development", "testing"}:
        raise TransitionError("PROTOTYPE_DISABLED", 403)
    receipt = await run_in_threadpool(repo.accept, db, key, event)
    state = receipt.state
    if not receipt.duplicate:
        notice = dict(scenario_id=key, state_version=state.state_version,
                      simulation_time=state.simulation_time, event_type=event.kind,
                      snapshot_fingerprint=state.snapshot_fingerprint)
        for socket in tuple(subscribers.get(key, ())):
            try:
                await asyncio.wait_for(socket.send_json(notice), timeout=1)
            except (TimeoutError, RuntimeError, WebSocketDisconnect, OSError):
                subscribers.get(key, set()).discard(socket)
    return {"duplicate": receipt.duplicate, "state": present(state)}


@router.post("/initialize")
async def initialize(scenario_id: str, event: Event, db: Session = Depends(get_db)):
    if event.kind != "initialize":
        raise TransitionError("EXPECTED_INITIALIZE")
    return await submit(scenario_id, event, db)


@router.post("/advance")
async def advance(scenario_id: str, event: Event, db: Session = Depends(get_db)):
    if event.kind != "advance":
        raise TransitionError("EXPECTED_ADVANCE")
    return await submit(scenario_id, event, db)


@router.post("/events")
async def ingest(scenario_id: str, event: Event, db: Session = Depends(get_db)):
    if event.kind == "initialize":
        raise TransitionError("USE_INITIALIZE")
    return await submit(scenario_id, event, db)


@router.get("/state")
def state(scenario_id: str, db: Session = Depends(get_db)):
    return present(repo.current(db, scenario_id))


@router.get("/state/{version}")
def versioned(scenario_id: str, version: int, db: Session = Depends(get_db)):
    return present(repo.historical(db, scenario_id, version))


@router.get("/trains")
def trains(scenario_id: str, db: Session = Depends(get_db)):
    return repo.current(db, scenario_id).positions


@router.get("/resources")
def resources(scenario_id: str, db: Session = Depends(get_db)):
    return repo.current(db, scenario_id).resources


@router.get("/disruptions")
def disruptions(scenario_id: str, db: Session = Depends(get_db)):
    return repo.current(db, scenario_id).active_disruptions


@router.get("/events")
def events(scenario_id: str, db: Session = Depends(get_db)):
    head = repo.current(db, scenario_id)
    return [{"version": row.version, "event": Event.model_validate_json(row.body),
             "snapshot_fingerprint": row.digest}
            for row in repo.journal(db, scenario_id, head.state_version)]
