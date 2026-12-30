"""RailOpt AI - Modular CRUD Operations for Railway Topology, Rolling Stock,
Conflicts, Optimization, Predictions, Simulations, and Auditing.
"""
import uuid
from datetime import UTC, datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.crud.base import CRUDBase
from app.database.models import (
    Station,
    BlockSection,
    Platform,
    Junction,
    Train,
    TrainMovement,
    Conflict,
    CandidateAction,
    Prediction,
    SimulationRun,
    Recommendation,
    ControllerDecision,
    Disruption,
)
from app.schemas.schemas import (
    StationCreate, StationUpdate,
    BlockSectionCreate, BlockSectionUpdate,
    PlatformCreate, PlatformUpdate,
    JunctionCreate, JunctionUpdate,
    TrainCreate, TrainUpdate,
    TrainMovementCreate, TrainMovementUpdate, TrainMovementBase,
    ConflictCreate, ConflictUpdate,
    CandidateActionCreate, CandidateActionUpdate, CandidateActionBase,
    PredictionCreate, PredictionUpdate, PredictionBase,
    SimulationRunCreate, SimulationRunUpdate, SimulationRunBase,
    RecommendationCreate, RecommendationUpdate,
    ControllerDecisionCreate, ControllerDecisionUpdate, ControllerDecisionBase,
    DecisionRequest,
    DisruptionCreate, DisruptionUpdate,
)


# ==============================================================================
# 1. Station CRUD
# ==============================================================================
class CRUDStation(CRUDBase[Station, StationCreate, StationUpdate]):
    def get_by_division(self, db: Session, division_id: str) -> List[Station]:
        return db.query(self.model).filter(self.model.division_id == division_id).all()


# ==============================================================================
# 2. BlockSection CRUD
# ==============================================================================
class CRUDBlockSection(CRUDBase[BlockSection, BlockSectionCreate, BlockSectionUpdate]):
    def get_occupied(self, db: Session) -> List[BlockSection]:
        return db.query(self.model).filter(self.model.occupancy_status == "OCCUPIED").all()

    def get_between_stations(self, db: Session, start_id: str, end_id: str) -> List[BlockSection]:
        return (
            db.query(self.model)
            .filter(self.model.start_station == start_id, self.model.end_station == end_id)
            .all()
        )

    def update_occupancy(
        self, db: Session, block_id: str, status: str, occupied_by: Optional[str] = None
    ) -> Optional[BlockSection]:
        blk = self.get(db, block_id)
        if blk:
            blk.occupancy_status = status
            blk.occupied_by_train = occupied_by
            db.commit()
            db.refresh(blk)
        return blk


# ==============================================================================
# 3. Platform CRUD
# ==============================================================================
class CRUDPlatform(CRUDBase[Platform, PlatformCreate, PlatformUpdate]):
    def get_by_station(self, db: Session, station_id: str) -> List[Platform]:
        return db.query(self.model).filter(self.model.station_id == station_id).all()

    def get_available_loops(self, db: Session, station_id: str) -> List[Platform]:
        return (
            db.query(self.model)
            .filter(
                self.model.station_id == station_id,
                self.model.loop_line == True,
                self.model.availability == True,
            )
            .all()
        )

    def update_occupancy(
        self, db: Session, platform_id: str, availability: bool, train_id: Optional[str] = None
    ) -> Optional[Platform]:
        pf = self.get(db, platform_id)
        if pf:
            pf.availability = availability
            pf.occupied_by_train = train_id
            db.commit()
            db.refresh(pf)
        return pf


# ==============================================================================
# 4. Junction CRUD
# ==============================================================================
class CRUDJunction(CRUDBase[Junction, JunctionCreate, JunctionUpdate]):
    def update_occupancy(
        self, db: Session, junction_id: str, status: str, train_id: Optional[str] = None
    ) -> Optional[Junction]:
        jnc = self.get(db, junction_id)
        if jnc:
            jnc.occupancy_status = status
            jnc.occupied_by_train = train_id
            db.commit()
            db.refresh(jnc)
        return jnc


# ==============================================================================
# 5. Train CRUD
# ==============================================================================
class CRUDTrain(CRUDBase[Train, TrainCreate, TrainUpdate]):
    def get_by_class(self, db: Session, train_class: str) -> List[Train]:
        return db.query(self.model).filter(self.model.train_class == train_class).all()

    def get_active(self, db: Session) -> List[Train]:
        return db.query(self.model).filter(self.model.status != "COMPLETED").all()

    def update_location(
        self,
        db: Session,
        train_id: str,
        current_location: str,
        delay_minutes: float = 0.0,
        speed_kmph: float = 0.0,
        status: str = "ON-TIME",
    ) -> Optional[Train]:
        t = self.get(db, train_id)
        if t:
            t.current_location = current_location
            t.current_delay = delay_minutes
            t.status = status
            db.commit()
            db.refresh(t)
        return t


# ==============================================================================
# 6. TrainMovement / History CRUD
# ==============================================================================
class CRUDTrainMovement(CRUDBase[TrainMovement, TrainMovementCreate, TrainMovementUpdate]):
    def log_movement(
        self,
        db: Session,
        train_id: str,
        location_id: str,
        location_type: str = "block",
        speed_kmph: float = 0.0,
        delay_minutes: float = 0.0,
        event_type: str = "TELEMETRY_TICK",
        notes: Optional[str] = None,
        predicted_eta: Optional[datetime] = None,
        confidence_score: float = 1.0,
    ) -> TrainMovement:
        mv = TrainMovement(
            train_id=train_id,
            location_id=location_id,
            location_type=location_type,
            speed_kmph=speed_kmph,
            delay_minutes=delay_minutes,
            event_type=event_type,
            notes=notes,
            predicted_eta=predicted_eta,
            confidence_score=confidence_score,
            timestamp=datetime.now(UTC),
        )
        db.add(mv)
        db.commit()
        db.refresh(mv)
        return mv

    def get_recent_for_train(self, db: Session, train_id: str, limit: int = 50) -> List[TrainMovement]:
        return (
            db.query(self.model)
            .filter(self.model.train_id == train_id)
            .order_by(self.model.timestamp.desc())
            .limit(limit)
            .all()
        )


# ==============================================================================
# 7. Conflict CRUD
# ==============================================================================
class CRUDConflict(CRUDBase[Conflict, ConflictCreate, ConflictUpdate]):
    def get_open_conflicts(self, db: Session) -> List[Conflict]:
        return db.query(self.model).filter(self.model.status == "OPEN").all()

    def resolve_conflict(self, db: Session, conflict_id: str, new_status: str = "RESOLVED") -> Optional[Conflict]:
        c = self.get(db, conflict_id)
        if c:
            c.status = new_status
            db.commit()
            db.refresh(c)
        return c


# ==============================================================================
# 8. CandidateAction CRUD
# ==============================================================================
class CRUDCandidateAction(CRUDBase[CandidateAction, CandidateActionCreate, CandidateActionUpdate]):
    def get_by_conflict(self, db: Session, conflict_id: str) -> List[CandidateAction]:
        return db.query(self.model).filter(self.model.conflict_id == conflict_id).all()

    def get_feasible(self, db: Session, conflict_id: str) -> List[CandidateAction]:
        return (
            db.query(self.model)
            .filter(self.model.conflict_id == conflict_id, self.model.is_feasible == True)
            .all()
        )


# ==============================================================================
# 9. Prediction CRUD
# ==============================================================================
class CRUDPrediction(CRUDBase[Prediction, PredictionCreate, PredictionUpdate]):
    def get_latest_for_train(self, db: Session, train_id: str) -> Optional[Prediction]:
        return (
            db.query(self.model)
            .filter(self.model.train_id == train_id)
            .order_by(self.model.created_at.desc())
            .first()
        )

    def get_for_resource(self, db: Session, resource_id: str) -> List[Prediction]:
        return (
            db.query(self.model)
            .filter(self.model.target_resource_id == resource_id)
            .order_by(self.model.predicted_arrival.asc())
            .all()
        )


# ==============================================================================
# 10. SimulationRun CRUD
# ==============================================================================
class CRUDSimulationRun(CRUDBase[SimulationRun, SimulationRunCreate, SimulationRunUpdate]):
    def get_by_conflict(self, db: Session, conflict_id: str) -> List[SimulationRun]:
        return (
            db.query(self.model)
            .filter(self.model.conflict_id == conflict_id)
            .order_by(self.model.executed_at.desc())
            .all()
        )


# ==============================================================================
# 11. Recommendation CRUD
# ==============================================================================
class CRUDRecommendation(CRUDBase[Recommendation, RecommendationCreate, RecommendationUpdate]):
    def get_by_conflict(self, db: Session, conflict_id: str) -> List[Recommendation]:
        return (
            db.query(self.model)
            .filter(self.model.conflict_id == conflict_id)
            .order_by(self.model.ranking_score.asc())
            .all()
        )

    def update_status(self, db: Session, rec_id: str, status: str) -> Optional[Recommendation]:
        rec = self.get(db, rec_id)
        if rec:
            rec.controller_status = status
            db.commit()
            db.refresh(rec)
        return rec


# ==============================================================================
# 12. ControllerDecision CRUD
# ==============================================================================
class CRUDControllerDecision(CRUDBase[ControllerDecision, ControllerDecisionCreate, ControllerDecisionUpdate]):
    def record_decision(
        self,
        db: Session,
        rec_id: str,
        controller_id: str,
        decision_type: str,
        override_action: Optional[str] = None,
        modified_parameters: Optional[Dict[str, Any]] = None,
    ) -> ControllerDecision:
        decision_id = f"DEC_{uuid.uuid4().hex[:12].upper()}"
        d = ControllerDecision(
            decision_id=decision_id,
            recommendation_id=rec_id,
            controller_id=controller_id,
            decision_type=decision_type.upper(),
            override_action=override_action,
            modified_parameters=modified_parameters or {},
            timestamp=datetime.now(UTC),
        )
        db.add(d)
        db.commit()
        db.refresh(d)
        return d

    def get_history(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        controller_id: Optional[str] = None,
        decision_type: Optional[str] = None,
    ) -> List[ControllerDecision]:
        query = db.query(self.model)
        if controller_id:
            query = query.filter(self.model.controller_id == controller_id)
        if decision_type:
            query = query.filter(func.upper(self.model.decision_type) == decision_type.upper())
        return query.order_by(self.model.timestamp.desc()).offset(skip).limit(limit).all()


# ==============================================================================
# 13. Disruption CRUD
# ==============================================================================
class CRUDDisruption(CRUDBase[Disruption, DisruptionCreate, DisruptionUpdate]):
    def get_active(self, db: Session, at_time: Optional[datetime] = None) -> List[Disruption]:
        now = at_time or datetime.now(UTC)
        return (
            db.query(self.model)
            .filter(self.model.start_time <= now, self.model.end_time >= now)
            .all()
        )

    def get_for_resource(self, db: Session, resource_id: str) -> List[Disruption]:
        return (
            db.query(self.model)
            .filter(self.model.affected_resource_id == resource_id)
            .all()
        )


# Singleton instances
station_crud = CRUDStation(Station)
block_crud = CRUDBlockSection(BlockSection)
platform_crud = CRUDPlatform(Platform)
junction_crud = CRUDJunction(Junction)
train_crud = CRUDTrain(Train)
movement_crud = CRUDTrainMovement(TrainMovement)
conflict_crud = CRUDConflict(Conflict)
candidate_action_crud = CRUDCandidateAction(CandidateAction)
prediction_crud = CRUDPrediction(Prediction)
simulation_run_crud = CRUDSimulationRun(SimulationRun)
recommendation_crud = CRUDRecommendation(Recommendation)
decision_crud = CRUDControllerDecision(ControllerDecision)
disruption_crud = CRUDDisruption(Disruption)
