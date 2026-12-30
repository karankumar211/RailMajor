"""RailOpt AI - Comprehensive SQLAlchemy Domain Models
Defines all 13 core domain entities:
1. Station
2. BlockSection
3. Platform
4. Junction
5. Train
6. TrainMovement / TrainStateHistory (with TrainState alias)
7. Conflict
8. CandidateAction
9. Prediction
10. SimulationRun
11. Recommendation
12. ControllerDecision
13. Disruption (with DisruptionEvent alias)
Plus Schedule and User supporting entities.
"""
from datetime import UTC, datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import (
    UniqueConstraint, TypeDecorator,
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    Index,
)
from sqlalchemy.orm import relationship, synonym
from sqlalchemy.ext.hybrid import hybrid_property
from app.database.db import Base


# ==============================================================================
# 1. Station Model
# ==============================================================================

class MetadataTime(TypeDecorator):
    """Keep explicit offsets on new SQLite metadata. Legacy naive values stay naive."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def bind_processor(self, dialect):
        if dialect.name != "sqlite":
            return super().bind_processor(dialect)

        def encode(value):
            if value is None:
                return None
            if value.tzinfo is not None:
                value = value.astimezone(UTC)
            return value.isoformat(" ", timespec="microseconds")
        return encode


class Station(Base):
    """Railway Station / Terminal Node topology entity."""
    __tablename__ = "stations"

    station_id = Column(String(32), primary_key=True, index=True)  # e.g., "NDLS", "GZB"
    name = Column(String(128), nullable=False)
    division_id = Column(String(64), nullable=False, default="NCR-DLI")
    platform_count = Column(Integer, nullable=False, default=2)
    code = Column(String(16), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    # Relationships
    platforms = relationship("Platform", back_populates="station", cascade="all, delete-orphan")
    departing_blocks = relationship("BlockSection", foreign_keys="BlockSection.start_station", back_populates="start_station_rel")
    arriving_blocks = relationship("BlockSection", foreign_keys="BlockSection.end_station", back_populates="end_station_rel")

    def __repr__(self):
        return f"<Station(id='{self.station_id}', name='{self.name}', platforms={self.platform_count})>"


# ==============================================================================
# 2. BlockSection Model
# ==============================================================================

class BlockSection(Base):
    """Railway double/single track block section between two stations/nodes."""
    __tablename__ = "block_sections"
    __table_args__ = (
        Index("ix_blocks_start_end", "start_station", "end_station"),
        Index("ix_blocks_occupancy", "occupancy_status"),
    )

    block_id = Column(String(64), primary_key=True, index=True)  # e.g., "BLK_NDLS_GZB_DN"
    start_station = Column(String(32), ForeignKey("stations.station_id"), nullable=False, index=True)
    end_station = Column(String(32), ForeignKey("stations.station_id"), nullable=False, index=True)
    direction = Column(String(16), nullable=False, default="BOTH")  # UP, DOWN, BOTH
    occupancy_status = Column(String(32), nullable=False, default="CLEAR")  # CLEAR, OCCUPIED, MAINTENANCE
    occupied_by_train = Column(String(64), ForeignKey("trains.train_id", use_alter=True, name="fk_block_occupied_train"), nullable=True)
    capacity = Column(Integer, nullable=False, default=1)
    length_km = Column(Float, nullable=False)
    max_speed_kmph = Column(Float, nullable=False, default=110.0)

    # Unified Resource Identifiers
    resource_id = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(32), nullable=False, default="block")

    # Relationships
    start_station_rel = relationship("Station", foreign_keys=[start_station], back_populates="departing_blocks")
    end_station_rel = relationship("Station", foreign_keys=[end_station], back_populates="arriving_blocks")

    # Compatibility synonyms/properties
    @hybrid_property
    def from_node(self) -> str:
        return self.start_station

    @from_node.setter
    def from_node(self, value: str):
        self.start_station = value

    @hybrid_property
    def to_node(self) -> str:
        return self.end_station

    @to_node.setter
    def to_node(self, value: str):
        self.end_station = value

    @hybrid_property
    def track_direction(self) -> str:
        return self.direction

    @track_direction.setter
    def track_direction(self, value: str):
        self.direction = value

    def __init__(self, **kwargs):
        # Normalize legacy constructor kwargs
        if "from_node" in kwargs and "start_station" not in kwargs:
            kwargs["start_station"] = kwargs.pop("from_node")
        if "to_node" in kwargs and "end_station" not in kwargs:
            kwargs["end_station"] = kwargs.pop("to_node")
        if "track_direction" in kwargs and "direction" not in kwargs:
            kwargs["direction"] = kwargs.pop("track_direction")
        super().__init__(**kwargs)
        if not self.resource_id:
            self.resource_id = self.block_id
        self.resource_type = "block"

    def __repr__(self):
        return f"<BlockSection(id='{self.block_id}', {self.start_station}->{self.end_station}, status='{self.occupancy_status}')>"


# ==============================================================================
# 3. Platform Model
# ==============================================================================

class Platform(Base):
    """Station Platform & Loop Line track resource."""
    __tablename__ = "platforms"
    __table_args__ = (
        Index("ix_platforms_station_avail", "station_id", "availability"),
    )

    platform_id = Column(String(64), primary_key=True, index=True)  # e.g., "NDLS_PF_1"
    station_id = Column(String(32), ForeignKey("stations.station_id"), nullable=False, index=True)
    platform_number = Column(Integer, nullable=False, default=1)
    availability = Column(Boolean, nullable=False, default=True)  # True = Available/Clear, False = Occupied
    occupied_by_train = Column(String(64), ForeignKey("trains.train_id", use_alter=True, name="fk_pf_occupied_train"), nullable=True)
    length_m = Column(Float, nullable=False, default=650.0)
    loop_line = Column(Boolean, nullable=False, default=False)

    # Unified Resource Identifiers
    resource_id = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(32), nullable=False, default="platform")

    # Relationships
    station = relationship("Station", back_populates="platforms")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.resource_id:
            self.resource_id = self.platform_id
        self.resource_type = "platform"

    def __repr__(self):
        return f"<Platform(id='{self.platform_id}', station='{self.station_id}', loop={self.loop_line}, avail={self.availability})>"


# ==============================================================================
# 4. Junction Model
# ==============================================================================

class Junction(Base):
    """Interlocking Junction / Diamond Crossover resource."""
    __tablename__ = "junctions"

    junction_id = Column(String(64), primary_key=True, index=True)  # e.g., "JNC_GZB"
    name = Column(String(128), nullable=False)
    connected_blocks = Column(JSON, nullable=False, default=list)  # list of block_ids
    occupancy_status = Column(String(32), nullable=False, default="CLEAR")
    occupied_by_train = Column(String(64), ForeignKey("trains.train_id", use_alter=True, name="fk_jnc_occupied_train"), nullable=True)

    # Unified Resource Identifiers
    resource_id = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(32), nullable=False, default="junction")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.resource_id:
            self.resource_id = self.junction_id
        self.resource_type = "junction"

    def __repr__(self):
        return f"<Junction(id='{self.junction_id}', name='{self.name}', status='{self.occupancy_status}')>"


# ==============================================================================
# 5. Train Model
# ==============================================================================

class Train(Base):
    """Rolling stock active locomotive / rake entity."""
    __tablename__ = "trains"
    __table_args__ = (
        Index("ix_trains_class_dir", "train_class", "direction"),
        Index("ix_trains_location", "current_location"),
    )

    train_id = Column(String(64), primary_key=True, index=True)  # e.g., "TR_12423"
    train_name = Column(String(128), nullable=False)             # e.g., "Dibrugarh Rajdhani"
    train_class = Column(String(32), nullable=False)            # Rajdhani, Express, Passenger, Freight
    source = Column(String(64), nullable=False, default="NDLS")
    destination = Column(String(64), nullable=False, default="CNB")
    current_location = Column(String(64), nullable=False, default="DEPOT")
    direction = Column(String(16), nullable=False, default="DOWN")  # UP, DOWN
    scheduled_arrival = Column(DateTime, nullable=True)
    scheduled_departure = Column(DateTime, nullable=True)
    actual_arrival = Column(DateTime, nullable=True)
    actual_departure = Column(DateTime, nullable=True)
    current_delay = Column(Float, nullable=False, default=0.0)  # minutes
    status = Column(String(32), nullable=False, default="ON-TIME")  # ON-TIME, DELAYED, HELD, COMPLETED
    max_speed_kmph = Column(Float, nullable=False, default=110.0)

    # Compatibility synonyms / hybrid properties for frontend
    @hybrid_property
    def train_number(self) -> str:
        # Extract digits from train_id if formatted like TR_12423, or train_id
        if "_" in self.train_id:
            return self.train_id.split("_")[-1]
        return self.train_id

    @hybrid_property
    def name(self) -> str:
        return self.train_name

    @name.setter
    def name(self, val: str):
        self.train_name = val

    @hybrid_property
    def priority_class(self) -> str:
        return self.train_class

    @priority_class.setter
    def priority_class(self, val: str):
        self.train_class = val

    @hybrid_property
    def current_resource_id(self) -> str:
        return self.current_location

    @current_resource_id.setter
    def current_resource_id(self, val: str):
        self.current_location = val

    @hybrid_property
    def delay_minutes(self) -> float:
        return self.current_delay

    @delay_minutes.setter
    def delay_minutes(self, val: float):
        self.current_delay = val

    # Relationships
    schedules = relationship("Schedule", back_populates="train", cascade="all, delete-orphan", order_by="Schedule.sequence_order")
    movements = relationship("TrainMovement", back_populates="train", cascade="all, delete-orphan", order_by="TrainMovement.timestamp.desc()")
    states = relationship("TrainMovement", back_populates="train", cascade="all, delete-orphan", order_by="TrainMovement.timestamp.desc()", overlaps="movements")
    predictions = relationship("Prediction", back_populates="train", cascade="all, delete-orphan", order_by="Prediction.created_at.desc()")

    def __init__(self, **kwargs):
        # Support legacy constructor arguments
        if "name" in kwargs and "train_name" not in kwargs:
            kwargs["train_name"] = kwargs.pop("name")
        if "priority_class" in kwargs and "train_class" not in kwargs:
            kwargs["train_class"] = kwargs.pop("priority_class")
        if "current_resource_id" in kwargs and "current_location" not in kwargs:
            kwargs["current_location"] = kwargs.pop("current_resource_id")
        if "delay_minutes" in kwargs and "current_delay" not in kwargs:
            kwargs["current_delay"] = kwargs.pop("delay_minutes")
        kwargs.pop("train_number", None)
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Train(id='{self.train_id}', name='{self.train_name}', class='{self.train_class}', loc='{self.current_location}', delay=+{self.current_delay}m)>"


# ==============================================================================
# 6. TrainMovement / TrainStateHistory Model
# ==============================================================================

class TrainMovement(Base):
    """Historical telemetry log & state updates for train movements across resources."""
    __tablename__ = "train_movements"
    __table_args__ = (
        Index("ix_movements_train_time", "train_id", "timestamp"),
        Index("ix_movements_location", "location_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    train_id = Column(String(64), ForeignKey("trains.train_id"), nullable=False, index=True)
    timestamp = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))
    location_id = Column(String(64), nullable=False, index=True)  # BlockSection, Platform, or Junction ID
    location_type = Column(String(32), nullable=False, default="block")  # block, platform, junction
    speed_kmph = Column(Float, nullable=False, default=0.0)
    delay_minutes = Column(Float, nullable=False, default=0.0)
    event_type = Column(String(32), nullable=False, default="TELEMETRY_TICK")  # OCCUPIED, CLEARED, SPEED_CHANGE, HOLD_START
    notes = Column(Text, nullable=True)

    # Predictions attached to telemetry tick
    predicted_eta = Column(DateTime, nullable=True)
    confidence_score = Column(Float, nullable=True, default=1.0)

    # Relationships
    train = relationship("Train", back_populates="movements")

    # Compatibility properties with legacy TrainState
    @hybrid_property
    def current_resource_id(self) -> str:
        return self.location_id

    @current_resource_id.setter
    def current_resource_id(self, val: str):
        self.location_id = val

    @hybrid_property
    def current_resource_type(self) -> str:
        return self.location_type

    @current_resource_type.setter
    def current_resource_type(self, val: str):
        self.location_type = val

    @hybrid_property
    def current_speed_kmph(self) -> float:
        return self.speed_kmph

    @current_speed_kmph.setter
    def current_speed_kmph(self, val: float):
        self.speed_kmph = val

    def __init__(self, **kwargs):
        # Support legacy constructor kwargs
        if "current_resource_id" in kwargs and "location_id" not in kwargs:
            kwargs["location_id"] = kwargs.pop("current_resource_id")
        if "current_resource_type" in kwargs and "location_type" not in kwargs:
            kwargs["location_type"] = kwargs.pop("current_resource_type")
        if "current_speed_kmph" in kwargs and "speed_kmph" not in kwargs:
            kwargs["speed_kmph"] = kwargs.pop("current_speed_kmph")
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<TrainMovement(train='{self.train_id}', loc='{self.location_id}', delay=+{self.delay_minutes}m, event='{self.event_type}')>"


# TrainState is an alias for TrainMovement to preserve compatibility
TrainState = TrainMovement


# ==============================================================================
# 7. Conflict Model
# ==============================================================================

class Conflict(Base):
    """Resource contention conflict detected between two or more trains."""
    __tablename__ = "conflicts"
    __table_args__ = (
        Index("ix_conflicts_resource_status", "resource_id", "status"),
        Index("ix_conflicts_status_window", "status", "window_start"),
        Index("ix_conflicts_trains", "train_a_id", "train_b_id"),
    )

    conflict_id = Column(String(64), primary_key=True, index=True)
    resource_type = Column(String(32), nullable=False, default="block")  # block, platform, junction
    resource_id = Column(String(64), nullable=False, index=True)
    involved_trains = Column(JSON, nullable=False, default=list)  # List of train IDs: ["TR_A", "TR_B"]
    conflict_type = Column(String(32), nullable=False, default="same_direction")  # same_direction, head_on, platform_occupancy, junction_crossing
    severity = Column(String(32), nullable=False, default="HIGH")  # CRITICAL, HIGH, MEDIUM, LOW
    detected_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))
    status = Column(String(32), nullable=False, default="OPEN")  # OPEN, RESOLVED, OVERRIDDEN, MODIFIED

    # Overlapping time window
    window_start = Column(DateTime, nullable=False)
    window_end = Column(DateTime, nullable=False)

    # Exact train foreign references
    train_a_id = Column(String(64), ForeignKey("trains.train_id"), nullable=False)
    train_b_id = Column(String(64), ForeignKey("trains.train_id"), nullable=False)

    # Relationships
    candidate_actions = relationship("CandidateAction", back_populates="conflict", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="conflict", cascade="all, delete-orphan", order_by="Recommendation.ranking_score")
    simulations = relationship("SimulationRun", back_populates="conflict", cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        # Auto-populate involved_trains if train_a and train_b provided
        if "train_a_id" in kwargs and "train_b_id" in kwargs and "involved_trains" not in kwargs:
            kwargs["involved_trains"] = [kwargs["train_a_id"], kwargs["train_b_id"]]
        elif "involved_trains" in kwargs and kwargs["involved_trains"]:
            if "train_a_id" not in kwargs and len(kwargs["involved_trains"]) > 0:
                kwargs["train_a_id"] = kwargs["involved_trains"][0]
            if "train_b_id" not in kwargs and len(kwargs["involved_trains"]) > 1:
                kwargs["train_b_id"] = kwargs["involved_trains"][1]
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Conflict(id='{self.conflict_id}', res='{self.resource_id}', trains={self.involved_trains}, status='{self.status}')>"


# ==============================================================================
# 8. CandidateAction Model
# ==============================================================================

class CandidateAction(Base):
    """Potential dispatch resolution candidate computed by the optimization engine."""
    __tablename__ = "candidate_actions"
    __table_args__ = (
        Index("ix_candidate_conflict_type", "conflict_id", "action_type"),
    )

    action_id = Column(String(64), primary_key=True, index=True)
    conflict_id = Column(String(64), ForeignKey("conflicts.conflict_id"), nullable=False, index=True)
    action_type = Column(String(32), nullable=False)  # HOLD_AT_LOOP, HOLD_BEFORE_BLOCK, PROCEED, REROUTE
    target_train_id = Column(String(64), ForeignKey("trains.train_id"), nullable=False, index=True)
    hold_duration_minutes = Column(Integer, nullable=False, default=0)
    reroute_resource_id = Column(String(64), nullable=True)
    is_feasible = Column(Boolean, nullable=False, default=True)
    feasibility_reason = Column(Text, nullable=True)
    projected_delay_minutes = Column(Float, nullable=False, default=0.0)
    created_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    # Relationships
    conflict = relationship("Conflict", back_populates="candidate_actions")
    target_train = relationship("Train", foreign_keys=[target_train_id])

    def __repr__(self):
        return f"<CandidateAction(id='{self.action_id}', type='{self.action_type}', target='{self.target_train_id}', hold={self.hold_duration_minutes}m)>"


# ==============================================================================
# 9. Prediction Model
# ==============================================================================

class Prediction(Base):
    """Machine learning delay and station arrival ETA prediction record."""
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_train_target", "train_id", "target_resource_id"),
        Index("ix_predictions_created", "created_at"),
    )

    prediction_id = Column(String(64), primary_key=True, index=True)
    train_id = Column(String(64), ForeignKey("trains.train_id"), nullable=False, index=True)
    target_resource_id = Column(String(64), nullable=False, index=True)
    predicted_arrival = Column(DateTime, nullable=False)
    predicted_delay_minutes = Column(Float, nullable=False, default=0.0)
    confidence_interval_low = Column(Float, nullable=True)
    confidence_interval_high = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=False, default=0.95)
    model_version = Column(String(32), nullable=False, default="v1.0-gbdt")
    feature_factors = Column(JSON, nullable=True, default=dict)
    created_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    # Relationships
    train = relationship("Train", back_populates="predictions")

    def __repr__(self):
        return f"<Prediction(id='{self.prediction_id}', train='{self.train_id}', eta={self.predicted_arrival}, delay=+{self.predicted_delay_minutes}m)>"


# ==============================================================================
# 10. SimulationRun Model
# ==============================================================================

class SimulationRun(Base):
    """Execution audit of a What-If projection evaluating candidate dispatch impacts."""
    __tablename__ = "simulation_runs"
    __table_args__ = (
        Index("ix_simulation_conflict", "conflict_id"),
        Index("ix_simulation_executed", "executed_at"),
    )

    simulation_id = Column(String(64), primary_key=True, index=True)
    conflict_id = Column(String(64), ForeignKey("conflicts.conflict_id"), nullable=True, index=True)
    candidate_action_id = Column(String(64), nullable=True)
    action_type = Column(String(32), nullable=False)
    target_train_id = Column(String(64), nullable=False)
    hold_minutes = Column(Integer, nullable=False, default=0)
    original_conflict_resolved = Column(Boolean, nullable=False, default=True)
    projected_total_delay = Column(Float, nullable=False, default=0.0)
    new_conflicts_count = Column(Integer, nullable=False, default=0)
    cascading_conflicts = Column(JSON, nullable=True, default=list)
    simulation_payload = Column(JSON, nullable=True, default=dict)
    executed_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    # Relationships
    conflict = relationship("Conflict", back_populates="simulations")

    def __repr__(self):
        return f"<SimulationRun(id='{self.simulation_id}', action='{self.action_type}', resolved={self.original_conflict_resolved}, new_conflicts={self.new_conflicts_count})>"


# ==============================================================================
# 11. Recommendation Model
# ==============================================================================

class Recommendation(Base):
    """Advisory decision recommendations presented to the dispatch controller."""
    __tablename__ = "recommendations"
    __table_args__ = (
        Index("ix_recommendations_conflict_rank", "conflict_id", "ranking_score"),
    )

    recommendation_id = Column(String(64), primary_key=True, index=True)
    conflict_id = Column(String(64), ForeignKey("conflicts.conflict_id"), nullable=False, index=True)
    action_type = Column(String(32), nullable=False)  # HOLD_AT_LOOP, HOLD_BEFORE_BLOCK, PROCEED
    affected_trains = Column(JSON, nullable=False, default=list)  # List of train IDs affected
    proposed_action = Column(Text, nullable=False)
    predicted_delay = Column(Float, nullable=False, default=0.0)  # Total weighted delay added
    simulation_result = Column(JSON, nullable=True, default=dict)  # Projected schedule delta breakdown
    feasibility_status = Column(String(32), nullable=False, default="FEASIBLE")  # FEASIBLE, WARNING, INFEASIBLE
    explanation = Column(Text, nullable=False)  # Plain-language operational rationale
    ranking_score = Column(Integer, nullable=False, default=1)  # 1 = Top AI choice, 2 = Alternative
    controller_status = Column(String(32), nullable=False, default="PENDING")  # PENDING, ACCEPTED, OVERRIDDEN, MODIFIED
    generated_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    # Relationships
    conflict = relationship("Conflict", back_populates="recommendations")
    decisions = relationship("ControllerDecision", back_populates="recommendation", cascade="all, delete-orphan")

    # Compatibility synonyms / properties for frontend & existing services
    @hybrid_property
    def rec_id(self) -> str:
        return self.recommendation_id

    @rec_id.setter
    def rec_id(self, val: str):
        self.recommendation_id = val

    @hybrid_property
    def rationale(self) -> str:
        return self.explanation

    @rationale.setter
    def rationale(self, val: str):
        self.explanation = val

    @hybrid_property
    def rank(self) -> int:
        return self.ranking_score

    @rank.setter
    def rank(self, val: int):
        self.ranking_score = val

    @hybrid_property
    def target_train_id(self) -> Optional[str]:
        if self.affected_trains and len(self.affected_trains) > 0:
            return self.affected_trains[0]
        return None

    @target_train_id.setter
    def target_train_id(self, val: Optional[str]):
        if val:
            if not self.affected_trains:
                self.affected_trains = [val]
            else:
                self.affected_trains[0] = val

    @hybrid_property
    def hold_minutes(self) -> int:
        return int(round(self.predicted_delay))

    @hold_minutes.setter
    def hold_minutes(self, val: int):
        self.predicted_delay = float(val)

    @hybrid_property
    def projected_delay_delta(self) -> Dict[str, Any]:
        return self.simulation_result or {}

    @projected_delay_delta.setter
    def projected_delay_delta(self, val: Dict[str, Any]):
        self.simulation_result = val

    @hybrid_property
    def safety_status(self) -> str:
        return self.feasibility_status

    @safety_status.setter
    def safety_status(self, val: str):
        self.feasibility_status = val

    def __init__(self, **kwargs):
        # Support legacy kwargs
        if "rec_id" in kwargs and "recommendation_id" not in kwargs:
            kwargs["recommendation_id"] = kwargs.pop("rec_id")
        if "rationale" in kwargs and "explanation" not in kwargs:
            kwargs["explanation"] = kwargs.pop("rationale")
        if "rank" in kwargs and "ranking_score" not in kwargs:
            kwargs["ranking_score"] = kwargs.pop("rank")
        if "target_train_id" in kwargs and "affected_trains" not in kwargs:
            target = kwargs.pop("target_train_id")
            kwargs["affected_trains"] = [target] if target else []
        if "hold_minutes" in kwargs and "predicted_delay" not in kwargs:
            kwargs["predicted_delay"] = float(kwargs.pop("hold_minutes"))
        if "projected_delay_delta" in kwargs and "simulation_result" not in kwargs:
            kwargs["simulation_result"] = kwargs.pop("projected_delay_delta")
        if "safety_status" in kwargs and "feasibility_status" not in kwargs:
            kwargs["feasibility_status"] = kwargs.pop("safety_status")
        if "proposed_action" not in kwargs:
            action = kwargs.get("action_type", "HOLD")
            p_delay = kwargs.get("predicted_delay", 0)
            kwargs["proposed_action"] = f"Apply {action} with hold duration of {p_delay} mins"
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Recommendation(id='{self.recommendation_id}', type='{self.action_type}', rank={self.ranking_score}, status='{self.controller_status}')>"


# ==============================================================================
# 12. ControllerDecision Model
# ==============================================================================

class ControllerDecision(Base):
    """Immutable audit ledger record of human dispatcher decisions."""
    __tablename__ = "controller_decisions"
    __table_args__ = (
        Index("ix_decisions_controller_time", "controller_id", "timestamp"),
        Index("ix_decisions_type_time", "decision_type", "timestamp"),
    )

    decision_id = Column(String(64), primary_key=True, index=True)
    recommendation_id = Column(String(64), ForeignKey("recommendations.recommendation_id"), nullable=False, index=True)
    controller_id = Column(String(64), nullable=False)
    decision_type = Column(String(32), nullable=False)  # ACCEPT, OVERRIDE, MODIFY
    override_action = Column(Text, nullable=True)        # Justification or custom hold duration
    modified_parameters = Column(JSON, nullable=True, default=dict)
    timestamp = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))  # Immutable audit timestamp

    # Relationships
    recommendation = relationship("Recommendation", back_populates="decisions")

    @hybrid_property
    def rec_id(self) -> str:
        return self.recommendation_id

    @rec_id.setter
    def rec_id(self, val: str):
        self.recommendation_id = val

    def __init__(self, **kwargs):
        if "rec_id" in kwargs and "recommendation_id" not in kwargs:
            kwargs["recommendation_id"] = kwargs.pop("rec_id")
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<ControllerDecision(id='{self.decision_id}', type='{self.decision_type}', by='{self.controller_id}')>"


# ==============================================================================
# 13. Disruption Model
# ==============================================================================

class Disruption(Base):
    """Weather disruption, signal failures, or track speed restrictions."""
    __tablename__ = "disruptions"
    __table_args__ = (
        Index("ix_disruptions_resource", "affected_resource_id"),
        Index("ix_disruptions_window", "start_time", "end_time"),
    )

    disruption_id = Column(String(64), primary_key=True, index=True)
    disruption_type = Column(String(64), nullable=False)  # WEATHER_RAIN, HIGH_WIND_OHE, SPEED_RESTRICTION, SIGNAL_FAILURE
    affected_resource_id = Column(String(64), nullable=False, index=True)
    affected_resource_type = Column(String(32), nullable=False, default="block")  # block, platform, junction
    severity = Column(String(32), nullable=False, default="MODERATE")  # MINOR, MODERATE, SEVERE
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    speed_limit_kmph = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    # Legacy compatibility properties
    @hybrid_property
    def event_id(self) -> str:
        return self.disruption_id

    @event_id.setter
    def event_id(self, val: str):
        self.disruption_id = val

    @hybrid_property
    def type(self) -> str:
        return self.disruption_type

    @type.setter
    def type(self, val: str):
        self.disruption_type = val

    @hybrid_property
    def speed_restriction_kmph(self) -> Optional[float]:
        return self.speed_limit_kmph

    @speed_restriction_kmph.setter
    def speed_restriction_kmph(self, val: Optional[float]):
        self.speed_limit_kmph = val

    def __init__(self, **kwargs):
        if "event_id" in kwargs and "disruption_id" not in kwargs:
            kwargs["disruption_id"] = kwargs.pop("event_id")
        if "type" in kwargs and "disruption_type" not in kwargs:
            kwargs["disruption_type"] = kwargs.pop("type")
        if "speed_restriction_kmph" in kwargs and "speed_limit_kmph" not in kwargs:
            kwargs["speed_limit_kmph"] = kwargs.pop("speed_restriction_kmph")
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<Disruption(id='{self.disruption_id}', type='{self.disruption_type}', res='{self.affected_resource_id}', sev='{self.severity}')>"


# DisruptionEvent alias for backwards compatibility
DisruptionEvent = Disruption


# ==============================================================================
# Supporting Schedule & User Models
# ==============================================================================

class Schedule(Base):
    """Timetable planned sequence of resources for each train."""
    __tablename__ = "schedules"
    __table_args__ = (
        Index("ix_schedules_resource_arrival", "resource_id", "planned_arrival"),
        Index("ix_schedules_train_seq", "train_id", "sequence_order"),
    )

    schedule_id = Column(String(64), primary_key=True, index=True)
    train_id = Column(String(64), ForeignKey("trains.train_id"), nullable=False, index=True)
    resource_id = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(32), nullable=False)  # platform, block, junction
    sequence_order = Column(Integer, nullable=False, default=1)
    planned_arrival = Column(DateTime, nullable=False)
    planned_departure = Column(DateTime, nullable=False)

    # Relationships
    train = relationship("Train", back_populates="schedules")

    def __repr__(self):
        return f"<Schedule(train='{self.train_id}', res='{self.resource_id}', arr={self.planned_arrival}, dep={self.planned_departure})>"


class User(Base):
    """Operations dispatch controller user account."""
    __tablename__ = "users"

    user_id = Column(String(64), primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="controller")  # controller, admin
    created_at = Column(MetadataTime, nullable=False, default=lambda: datetime.now(UTC))

    def __repr__(self):
        return f"<User(id='{self.user_id}', username='{self.username}', role='{self.role}')>"


class ScenarioRecord(Base):
    """Immutable input aggregate. Legacy rows stay in their original namespace."""
    __tablename__ = "scenario_records"
    scenario_id = Column(String(100), primary_key=True)
    fingerprint = Column(String(64))
    canonical_json = Column(Text)
    legacy = Column(Boolean, nullable=False, default=False)


class ScenarioItem(Base):
    """Scoped train, timetable, movement and disruption projections."""
    __tablename__ = "scenario_items"
    scenario_id = Column(String(100), ForeignKey("scenario_records.scenario_id"), primary_key=True)
    category = Column(String(32), primary_key=True)
    item_id = Column(String(100), primary_key=True)
    payload = Column(JSON, nullable=False)


class TwinHead(Base):
    __tablename__ = "twin_heads"
    scenario_id = Column(String(100), ForeignKey("scenario_records.scenario_id"), primary_key=True)
    version = Column(Integer, nullable=False)
    snapshot = Column(Text, nullable=False)


class TwinEvent(Base):
    __tablename__ = "twin_events"
    __table_args__ = (UniqueConstraint("scenario_id", "version"),)
    scenario_id = Column(String(100), ForeignKey("twin_heads.scenario_id"), primary_key=True)
    event_id = Column(String(100), primary_key=True)
    version = Column(Integer, nullable=False)
    body = Column(Text, nullable=False)
    digest = Column(String(64), nullable=False)
