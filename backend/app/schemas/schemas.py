"""RailOpt AI - Pydantic v2 Schemas for All 13 Domain Entities
Provides rigorous validation, typing, serialization, and deserialization
for CRUD operations and REST contracts.
"""
from datetime import UTC, datetime
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict


# ==============================================================================
# 1. Station Schemas
# ==============================================================================

class StationBase(BaseModel):
    station_id: str = Field(..., max_length=32, description="Unique station ID (e.g. NDLS)")
    name: str = Field(..., max_length=128, description="Station name")
    division_id: str = Field(default="NCR-DLI", description="Operating division")
    platform_count: int = Field(default=2, ge=1, description="Number of platforms")
    code: Optional[str] = Field(default=None, description="Station alphabetic code")
    latitude: Optional[float] = Field(default=None)
    longitude: Optional[float] = Field(default=None)


class StationCreate(StationBase):
    pass


class StationUpdate(BaseModel):
    name: Optional[str] = None
    division_id: Optional[str] = None
    platform_count: Optional[int] = None
    code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class StationResponse(StationBase):
    model_config = ConfigDict(from_attributes=True)
    created_at: Optional[datetime] = None


# ==============================================================================
# 2. BlockSection Schemas
# ==============================================================================

class BlockSectionBase(BaseModel):
    block_id: str = Field(..., max_length=64, description="Unique block section identifier")
    start_station: str = Field(..., max_length=32, description="Origin station/node ID")
    end_station: str = Field(..., max_length=32, description="Destination station/node ID")
    direction: str = Field(default="BOTH", description="Track direction: UP | DOWN | BOTH")
    occupancy_status: str = Field(default="CLEAR", description="CLEAR | OCCUPIED | MAINTENANCE")
    occupied_by_train: Optional[str] = Field(default=None, description="Occupying train ID")
    capacity: int = Field(default=1, ge=1, description="Max train capacity")
    length_km: float = Field(..., gt=0.0, description="Section length in kilometers")
    max_speed_kmph: float = Field(default=110.0, gt=0.0, description="Maximum permissible speed")


class BlockSectionCreate(BlockSectionBase):
    pass


class BlockSectionUpdate(BaseModel):
    occupancy_status: Optional[str] = None
    occupied_by_train: Optional[str] = None
    capacity: Optional[int] = None
    max_speed_kmph: Optional[float] = None


class BlockSectionResponse(BlockSectionBase):
    model_config = ConfigDict(from_attributes=True)
    resource_id: str
    resource_type: str = "block"


# ==============================================================================
# 3. Platform Schemas
# ==============================================================================

class PlatformBase(BaseModel):
    platform_id: str = Field(..., max_length=64, description="Platform identifier (e.g. NDLS_PF_1)")
    station_id: str = Field(..., max_length=32, description="Parent station ID")
    platform_number: int = Field(default=1, ge=1, description="Platform ordinal number")
    availability: bool = Field(default=True, description="True if platform is vacant")
    occupied_by_train: Optional[str] = Field(default=None, description="Occupying train ID")
    length_m: float = Field(default=650.0, gt=0.0, description="Usable platform length in meters")
    loop_line: bool = Field(default=False, description="True if platform is on loop/bypass line")


class PlatformCreate(PlatformBase):
    pass


class PlatformUpdate(BaseModel):
    availability: Optional[bool] = None
    occupied_by_train: Optional[str] = None
    loop_line: Optional[bool] = None
    length_m: Optional[float] = None


class PlatformResponse(PlatformBase):
    model_config = ConfigDict(from_attributes=True)
    resource_id: str
    resource_type: str = "platform"


# ==============================================================================
# 4. Junction Schemas
# ==============================================================================

class JunctionBase(BaseModel):
    junction_id: str = Field(..., max_length=64, description="Junction identifier (e.g. JNC_GZB)")
    name: str = Field(..., max_length=128, description="Junction descriptive name")
    connected_blocks: List[str] = Field(default_factory=list, description="List of connected Block IDs")
    occupancy_status: str = Field(default="CLEAR", description="CLEAR | OCCUPIED")
    occupied_by_train: Optional[str] = Field(default=None, description="Occupying train ID")


class JunctionCreate(JunctionBase):
    pass


class JunctionUpdate(BaseModel):
    name: Optional[str] = None
    connected_blocks: Optional[List[str]] = None
    occupancy_status: Optional[str] = None
    occupied_by_train: Optional[str] = None


class JunctionResponse(JunctionBase):
    model_config = ConfigDict(from_attributes=True)
    resource_id: str
    resource_type: str = "junction"


# ==============================================================================
# 5. Train Schemas
# ==============================================================================

class TrainBase(BaseModel):
    train_id: str = Field(..., max_length=64, description="Train system ID (e.g. TR_12423)")
    train_name: str = Field(..., max_length=128, description="Commercial train name")
    train_class: str = Field(..., description="Priority category: Rajdhani | Express | Passenger | Freight")
    source: str = Field(default="NDLS", description="Origin station")
    destination: str = Field(default="CNB", description="Destination station")
    current_location: str = Field(default="DEPOT", description="Current block or platform ID")
    direction: str = Field(default="DOWN", description="UP | DOWN")
    scheduled_arrival: Optional[datetime] = None
    scheduled_departure: Optional[datetime] = None
    actual_arrival: Optional[datetime] = None
    actual_departure: Optional[datetime] = None
    current_delay: float = Field(default=0.0, description="Delay deviation in minutes")
    status: str = Field(default="ON-TIME", description="ON-TIME | DELAYED | HELD | ARRIVED")
    max_speed_kmph: float = Field(default=110.0, gt=0.0)


class TrainCreate(TrainBase):
    pass


class TrainUpdate(BaseModel):
    current_location: Optional[str] = None
    actual_arrival: Optional[datetime] = None
    actual_departure: Optional[datetime] = None
    current_delay: Optional[float] = None
    status: Optional[str] = None
    max_speed_kmph: Optional[float] = None


class TrainResponse(TrainBase):
    model_config = ConfigDict(from_attributes=True)
    # Extra aliases for frontend table compatibility
    train_number: str
    name: str
    priority_class: str
    current_resource_id: str
    delay_minutes: float


# ==============================================================================
# 6. TrainMovement / TrainStateHistory Schemas
# ==============================================================================

class TrainMovementBase(BaseModel):
    train_id: str = Field(..., description="Train identifier")
    location_id: str = Field(..., description="Block, platform, or junction resource ID")
    location_type: str = Field(default="block", description="block | platform | junction")
    speed_kmph: float = Field(default=0.0, ge=0.0)
    delay_minutes: float = Field(default=0.0)
    event_type: str = Field(default="TELEMETRY_TICK", description="OCCUPIED | CLEARED | SPEED_CHANGE | HOLD_START")
    notes: Optional[str] = None
    predicted_eta: Optional[datetime] = None
    confidence_score: Optional[float] = Field(default=1.0)


class TrainMovementCreate(TrainMovementBase):
    timestamp: Optional[datetime] = Field(default_factory=lambda: datetime.now(UTC))


class TrainMovementUpdate(BaseModel):
    location_id: Optional[str] = None
    location_type: Optional[str] = None
    speed_kmph: Optional[float] = None
    delay_minutes: Optional[float] = None
    event_type: Optional[str] = None
    notes: Optional[str] = None
    predicted_eta: Optional[datetime] = None
    confidence_score: Optional[float] = None


class TrainMovementResponse(TrainMovementBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    timestamp: datetime


# ==============================================================================
# 7. Conflict Schemas
# ==============================================================================

class ConflictWindow(BaseModel):
    start: str
    end: str
    duration_minutes: float


class ConflictBase(BaseModel):
    conflict_id: str = Field(..., max_length=64, description="Unique conflict identifier")
    resource_type: str = Field(default="block", description="block | platform | junction")
    resource_id: str = Field(..., description="Resource ID under contention")
    involved_trains: List[str] = Field(default_factory=list, description="IDs of conflicting trains")
    conflict_type: str = Field(default="same_direction", description="same_direction | head_on | platform_occupancy | junction_crossing")
    severity: str = Field(default="HIGH", description="CRITICAL | HIGH | MEDIUM | LOW")
    status: str = Field(default="OPEN", description="OPEN | RESOLVED | OVERRIDDEN | MODIFIED")
    window_start: datetime
    window_end: datetime


class ConflictCreate(ConflictBase):
    detected_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(UTC))


class ConflictUpdate(BaseModel):
    status: Optional[str] = None
    window_end: Optional[datetime] = None
    severity: Optional[str] = None


class ConflictResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    conflict_id: str
    resource_id: str
    resource_type: str
    conflict_type: str
    severity: str
    status: str
    trains: List[str] = Field(default_factory=list)
    detected_at: Optional[datetime] = None
    window: ConflictWindow


# ==============================================================================
# 8. CandidateAction Schemas
# ==============================================================================

class CandidateActionBase(BaseModel):
    action_id: str = Field(..., max_length=64)
    conflict_id: str = Field(..., max_length=64)
    action_type: str = Field(..., description="HOLD_AT_LOOP | HOLD_BEFORE_BLOCK | PROCEED | REROUTE")
    target_train_id: str = Field(..., description="Train ID subjected to the action")
    hold_duration_minutes: int = Field(default=0, ge=0)
    reroute_resource_id: Optional[str] = None
    is_feasible: bool = Field(default=True)
    feasibility_reason: Optional[str] = None
    projected_delay_minutes: float = Field(default=0.0)


class CandidateActionCreate(CandidateActionBase):
    pass


class CandidateActionUpdate(BaseModel):
    action_type: Optional[str] = None
    target_train_id: Optional[str] = None
    hold_duration_minutes: Optional[int] = None
    reroute_resource_id: Optional[str] = None
    is_feasible: Optional[bool] = None
    feasibility_reason: Optional[str] = None
    projected_delay_minutes: Optional[float] = None


class CandidateActionResponse(CandidateActionBase):
    model_config = ConfigDict(from_attributes=True)
    created_at: datetime


# ==============================================================================
# 9. Prediction Schemas
# ==============================================================================

class PredictionBase(BaseModel):
    prediction_id: str = Field(..., max_length=64)
    train_id: str = Field(..., max_length=64)
    target_resource_id: str = Field(..., max_length=64)
    predicted_arrival: datetime
    predicted_delay_minutes: float = Field(default=0.0)
    confidence_interval_low: Optional[float] = None
    confidence_interval_high: Optional[float] = None
    confidence_score: float = Field(default=0.95, ge=0.0, le=1.0)
    model_version: str = Field(default="v1.0-gbdt")
    feature_factors: Optional[Dict[str, Any]] = None


class PredictionCreate(PredictionBase):
    pass


class PredictionUpdate(BaseModel):
    predicted_arrival: Optional[datetime] = None
    predicted_delay_minutes: Optional[float] = None
    confidence_interval_low: Optional[float] = None
    confidence_interval_high: Optional[float] = None
    confidence_score: Optional[float] = None
    feature_factors: Optional[Dict[str, Any]] = None


class PredictionResponse(PredictionBase):
    model_config = ConfigDict(from_attributes=True)
    created_at: datetime


# ==============================================================================
# 10. SimulationRun Schemas
# ==============================================================================

class SimulationRunBase(BaseModel):
    simulation_id: str = Field(..., max_length=64)
    conflict_id: Optional[str] = None
    candidate_action_id: Optional[str] = None
    action_type: str
    target_train_id: str
    hold_minutes: int = Field(default=0, ge=0)
    original_conflict_resolved: bool = Field(default=True)
    projected_total_delay: float = Field(default=0.0)
    new_conflicts_count: int = Field(default=0)
    cascading_conflicts: Optional[List[Dict[str, Any]]] = None
    simulation_payload: Optional[Dict[str, Any]] = None


class SimulationRunCreate(SimulationRunBase):
    pass


class SimulationRunUpdate(BaseModel):
    action_type: Optional[str] = None
    target_train_id: Optional[str] = None
    hold_minutes: Optional[int] = None
    original_conflict_resolved: Optional[bool] = None
    projected_total_delay: Optional[float] = None
    new_conflicts_count: Optional[int] = None
    cascading_conflicts: Optional[List[Dict[str, Any]]] = None
    simulation_payload: Optional[Dict[str, Any]] = None


class SimulationRunResponse(SimulationRunBase):
    model_config = ConfigDict(from_attributes=True)
    executed_at: datetime


# ==============================================================================
# 11. Recommendation Schemas
# ==============================================================================

class RecommendationBase(BaseModel):
    recommendation_id: str = Field(..., max_length=64)
    conflict_id: str = Field(..., max_length=64)
    action_type: str = Field(..., description="HOLD_AT_LOOP | HOLD_BEFORE_BLOCK | PROCEED")
    affected_trains: List[str] = Field(default_factory=list)
    proposed_action: str
    predicted_delay: float = Field(default=0.0)
    simulation_result: Optional[Dict[str, Any]] = None
    feasibility_status: str = Field(default="FEASIBLE", description="FEASIBLE | CONDITIONAL | INFEASIBLE")
    explanation: str = Field(..., description="Plain-language AI operational rationale")
    ranking_score: int = Field(default=1, description="Rank 1 is preferred optimal, 2 alternative")
    controller_status: str = Field(default="PENDING", description="PENDING | ACCEPTED | OVERRIDDEN | MODIFIED")


class RecommendationCreate(RecommendationBase):
    pass


class RecommendationUpdate(BaseModel):
    controller_status: Optional[str] = None
    feasibility_status: Optional[str] = None


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rec_id: str
    rank: int
    action_type: str
    target_train: Optional[str] = None
    hold_minutes: int
    rationale: str
    projected_delay_delta_minutes: Dict[str, Any]
    feasibility_status: str = "FEASIBLE"
    controller_status: str = "PENDING"


# ==============================================================================
# 12. ControllerDecision Schemas
# ==============================================================================

class ControllerDecisionBase(BaseModel):
    decision_id: Optional[str] = None
    recommendation_id: str = Field(..., max_length=64, description="Foreign key to target recommendation")
    controller_id: str = Field(default="controller", description="Identifier of the human dispatcher")
    decision_type: str = Field(..., description="ACCEPT | OVERRIDE | MODIFY")
    override_action: Optional[str] = Field(default=None, description="Custom action notes or modified hold duration")
    modified_parameters: Optional[Dict[str, Any]] = None


class ControllerDecisionCreate(ControllerDecisionBase):
    pass


class ControllerDecisionUpdate(BaseModel):
    override_action: Optional[str] = None
    modified_parameters: Optional[Dict[str, Any]] = None


class DecisionRequest(BaseModel):
    decision_type: str = Field(..., description="ACCEPT | OVERRIDE | MODIFY")
    controller_id: str = Field(default="controller", description="Identifier of the human dispatcher")
    override_action: Optional[str] = Field(default=None, description="Custom action notes or modified hold duration")
    modified_parameters: Optional[Dict[str, Any]] = None


class DecisionResponse(BaseModel):
    decision_id: str
    status: str
    rec_id: str
    decision_type: str


class ControllerDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    decision_id: str
    rec_id: str
    controller_id: str
    decision_type: str
    override_action: Optional[str]
    modified_parameters: Optional[Dict[str, Any]]
    timestamp: datetime


# ==============================================================================
# 13. Disruption Schemas
# ==============================================================================

class DisruptionBase(BaseModel):
    disruption_id: str = Field(..., max_length=64)
    disruption_type: str = Field(..., description="WEATHER_RAIN | HIGH_WIND_OHE | SPEED_RESTRICTION | SIGNAL_FAILURE")
    affected_resource_id: str = Field(..., max_length=64)
    affected_resource_type: str = Field(default="block", description="block | platform | junction")
    severity: str = Field(default="MODERATE", description="MINOR | MODERATE | SEVERE")
    start_time: datetime
    end_time: datetime
    speed_limit_kmph: Optional[float] = None
    description: Optional[str] = None


class DisruptionCreate(DisruptionBase):
    pass


class DisruptionUpdate(BaseModel):
    severity: Optional[str] = None
    end_time: Optional[datetime] = None
    speed_limit_kmph: Optional[float] = None
    description: Optional[str] = None


class DisruptionResponse(DisruptionBase):
    model_config = ConfigDict(from_attributes=True)
    created_at: datetime


# ==============================================================================
# Simulation & Scenario REST Requests
# ==============================================================================

class SimulateRequest(BaseModel):
    conflict_id: Optional[str] = None
    action_type: str = Field(..., description="HOLD_AT_LOOP | HOLD_BEFORE_BLOCK | PROCEED")
    target_train: str = Field(..., description="Train ID to apply action to")
    hold_minutes: int = Field(..., ge=0, description="Duration in minutes to hold the train")


from app.domain.scenario import Configuration
from app.domain.infrastructure import ID


class ScenarioRequest(Configuration):
    scenario_id: ID | None = None


class ScenarioResponse(BaseModel):
    fingerprint: str
    scenario_id: str
    status: str
    stats: Dict[str, Any]


class AuditStatsResponse(BaseModel):
    total_decisions: int
    acceptance_rate: float
    override_rate: float
    modification_rate: float
    avg_hold_minutes: float
    compliance_score: float
    controllers_active: int
    breakdown: Dict[str, int]


# ==============================================================================
# Authentication Schemas
# ==============================================================================

class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64, description="Unique controller username")
    password: str = Field(..., min_length=4, description="Plaintext password to hash")
    role: Optional[str] = Field(default="controller", description="Role: controller | admin")


class UserLoginRequest(BaseModel):
    username: str = Field(..., description="Controller username")
    password: str = Field(..., description="Password")


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: str
    username: str
    role: str
    created_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ==============================================================================
# Diagnostics & Health Schemas
# ==============================================================================

class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    environment: str
    database: Any
    timestamp: str


class RootInfoResponse(BaseModel):
    app: str
    version: str
    status: str
    docs: str
    health: str
    api_v1: str
