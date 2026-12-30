"""RailOpt AI - Comprehensive 13-Entity CRUD Test Suite
Validates Create, Read, Update, Delete (CRUD) operations and domain query methods
across all 13 core domain entities:
 1. Station
 2. BlockSection
 3. Platform
 4. Junction
 5. Train
 6. TrainMovement
 7. Conflict
 8. CandidateAction
 9. Prediction
10. SimulationRun
11. Recommendation
12. ControllerDecision
13. Disruption

Run directly with: python test_crud.py
"""
import sys

if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__]))

import os
from datetime import UTC, datetime, timedelta

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.crud import (
    station_crud,
    block_crud,
    platform_crud,
    junction_crud,
    train_crud,
    movement_crud,
    conflict_crud,
    candidate_action_crud,
    prediction_crud,
    simulation_run_crud,
    recommendation_crud,
    decision_crud,
    disruption_crud,
)
from app.schemas.schemas import (
    StationCreate, StationUpdate,
    BlockSectionCreate, BlockSectionUpdate,
    PlatformCreate, PlatformUpdate,
    JunctionCreate, JunctionUpdate,
    TrainCreate, TrainUpdate,
    TrainMovementCreate, TrainMovementUpdate,
    ConflictCreate, ConflictUpdate,
    CandidateActionCreate, CandidateActionUpdate,
    PredictionCreate, PredictionUpdate,
    SimulationRunCreate, SimulationRunUpdate,
    RecommendationCreate, RecommendationUpdate,
    ControllerDecisionCreate, ControllerDecisionUpdate,
    DisruptionCreate, DisruptionUpdate,
)


def test_station_crud(db):
    print("  Testing 1/13: Station CRUD...", end=" ")
    test_id = "TEST_STN_01"
    # 1. Create
    stn_in = StationCreate(
        station_id=test_id,
        name="Test Station Junction",
        division_id="TEST-DIV",
        platform_count=2,
        code="TST",
        latitude=28.5,
        longitude=77.5,
    )
    stn = station_crud.create(db, obj_in=stn_in)
    assert stn.station_id == test_id
    assert stn.name == "Test Station Junction"

    # 2. Read
    fetched = station_crud.get(db, test_id)
    assert fetched is not None
    assert fetched.station_id == test_id
    by_div = station_crud.get_by_division(db, "TEST-DIV")
    assert any(s.station_id == test_id for s in by_div)

    # 3. Update
    upd_in = StationUpdate(name="Test Station Central", platform_count=3)
    updated = station_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.name == "Test Station Central"
    assert updated.platform_count == 3

    # 4. Delete
    removed = station_crud.remove(db, id=test_id)
    assert removed.station_id == test_id
    assert station_crud.get(db, test_id) is None
    print("[PASS]")


def test_train_crud(db):
    print("  Testing 2/13: Train CRUD...", end=" ")
    test_id = "TEST_TR_9999"
    # 1. Create
    tr_in = TrainCreate(
        train_id=test_id,
        train_name="Vande Bharat Test Special",
        train_class="Rajdhani",
        source="NDLS",
        destination="CNB",
        current_location="NDLS_PF_1",
        direction="DOWN",
        scheduled_arrival=datetime.now(UTC),
        scheduled_departure=datetime.now(UTC) + timedelta(minutes=15),
        actual_arrival=datetime.now(UTC),
        actual_departure=datetime.now(UTC) + timedelta(minutes=15),
        current_delay=0.0,
        status="ON-TIME",
        max_speed_kmph=160.0,
    )
    tr = train_crud.create(db, obj_in=tr_in)
    assert tr.train_id == test_id
    assert tr.train_name == "Vande Bharat Test Special"
    assert tr.priority_class == "Rajdhani"

    # 2. Read
    fetched = train_crud.get(db, test_id)
    assert fetched is not None
    by_cls = train_crud.get_by_class(db, "Rajdhani")
    assert any(t.train_id == test_id for t in by_cls)

    # 3. Update
    upd_in = TrainUpdate(current_delay=14.0, status="DELAYED", current_location="BLK_NDLS_GZB_DN")
    updated = train_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.current_delay == 14.0
    assert updated.status == "DELAYED"
    assert updated.current_location == "BLK_NDLS_GZB_DN"

    # Location update helper
    train_crud.update_location(db, test_id, current_location="GZB_PF_1", delay_minutes=16.0, status="DELAYED")
    refetched = train_crud.get(db, test_id)
    assert refetched.current_location == "GZB_PF_1"
    assert refetched.current_delay == 16.0

    # 4. Delete
    removed = train_crud.remove(db, id=test_id)
    assert removed.train_id == test_id
    assert train_crud.get(db, test_id) is None
    print("[PASS]")


def test_block_crud(db):
    print("  Testing 3/13: BlockSection CRUD...", end=" ")
    test_id = "TEST_BLK_01_DN"
    # 1. Create
    blk_in = BlockSectionCreate(
        block_id=test_id,
        start_station="NDLS",
        end_station="GZB",
        direction="DOWN",
        occupancy_status="CLEAR",
        occupied_by_train=None,
        capacity=1,
        length_km=25.0,
        max_speed_kmph=130.0,
    )
    blk = block_crud.create(db, obj_in=blk_in)
    assert blk.block_id == test_id
    assert blk.start_station == "NDLS"

    # 2. Read
    fetched = block_crud.get(db, test_id)
    assert fetched is not None
    between = block_crud.get_between_stations(db, "NDLS", "GZB")
    assert any(b.block_id == test_id for b in between)

    # 3. Update & occupancy helper
    block_crud.update_occupancy(db, test_id, status="OCCUPIED", occupied_by="TR_12423")
    upd_blk = block_crud.get(db, test_id)
    assert upd_blk.occupancy_status == "OCCUPIED"
    assert upd_blk.occupied_by_train == "TR_12423"

    upd_in = BlockSectionUpdate(max_speed_kmph=100.0, occupancy_status="CLEAR", occupied_by_train=None)
    updated = block_crud.update(db, db_obj=upd_blk, obj_in=upd_in)
    assert updated.max_speed_kmph == 100.0
    assert updated.occupancy_status == "CLEAR"

    # 4. Delete
    removed = block_crud.remove(db, id=test_id)
    assert removed.block_id == test_id
    assert block_crud.get(db, test_id) is None
    print("[PASS]")


def test_platform_crud(db):
    print("  Testing 4/13: Platform CRUD...", end=" ")
    test_id = "TEST_NDLS_PF_9"
    # 1. Create
    pf_in = PlatformCreate(
        platform_id=test_id,
        station_id="NDLS",
        platform_number=9,
        availability=True,
        occupied_by_train=None,
        length_m=700.0,
        loop_line=True,
    )
    pf = platform_crud.create(db, obj_in=pf_in)
    assert pf.platform_id == test_id
    assert pf.loop_line is True

    # 2. Read
    fetched = platform_crud.get(db, test_id)
    assert fetched is not None
    stn_pfs = platform_crud.get_by_station(db, "NDLS")
    assert any(p.platform_id == test_id for p in stn_pfs)
    avail_loops = platform_crud.get_available_loops(db, "NDLS")
    assert any(p.platform_id == test_id for p in avail_loops)

    # 3. Update & occupancy helper
    platform_crud.update_occupancy(db, test_id, availability=False, train_id="TR_12423")
    upd_pf = platform_crud.get(db, test_id)
    assert upd_pf.availability is False
    assert upd_pf.occupied_by_train == "TR_12423"

    upd_in = PlatformUpdate(availability=True, occupied_by_train=None, length_m=750.0)
    updated = platform_crud.update(db, db_obj=upd_pf, obj_in=upd_in)
    assert updated.availability is True
    assert updated.length_m == 750.0

    # 4. Delete
    removed = platform_crud.remove(db, id=test_id)
    assert removed.platform_id == test_id
    assert platform_crud.get(db, test_id) is None
    print("[PASS]")


def test_junction_crud(db):
    print("  Testing 5/13: Junction CRUD...", end=" ")
    test_id = "TEST_JNC_01"
    # 1. Create
    jnc_in = JunctionCreate(
        junction_id=test_id,
        name="Test Crossover Diamond",
        connected_blocks=["BLK_NDLS_GZB_DN", "BLK_GZB_ALJN_DN"],
        occupancy_status="CLEAR",
        occupied_by_train=None,
    )
    jnc = junction_crud.create(db, obj_in=jnc_in)
    assert jnc.junction_id == test_id

    # 2. Read
    fetched = junction_crud.get(db, test_id)
    assert fetched is not None
    assert len(fetched.connected_blocks) == 2

    # 3. Update & occupancy helper
    junction_crud.update_occupancy(db, test_id, status="OCCUPIED", train_id="TR_12423")
    upd_jnc = junction_crud.get(db, test_id)
    assert upd_jnc.occupancy_status == "OCCUPIED"

    upd_in = JunctionUpdate(occupancy_status="CLEAR", occupied_by_train=None, name="Test Crossover Renamed")
    updated = junction_crud.update(db, db_obj=upd_jnc, obj_in=upd_in)
    assert updated.occupancy_status == "CLEAR"
    assert updated.name == "Test Crossover Renamed"

    # 4. Delete
    removed = junction_crud.remove(db, id=test_id)
    assert removed.junction_id == test_id
    assert junction_crud.get(db, test_id) is None
    print("[PASS]")


def test_movement_crud(db):
    print("  Testing 6/13: TrainMovement CRUD...", end=" ")
    # 1. Create via log_movement helper
    mv = movement_crud.log_movement(
        db,
        train_id="TR_12423",
        location_id="BLK_NDLS_GZB_DN",
        location_type="block",
        speed_kmph=115.0,
        delay_minutes=3.5,
        event_type="SPEED_CHANGE",
        notes="Automated telemetry ping test",
        predicted_eta=datetime.now(UTC) + timedelta(minutes=45),
        confidence_score=0.98,
    )
    mv_id = mv.id
    assert mv_id is not None
    assert mv.speed_kmph == 115.0

    # 2. Read
    fetched = movement_crud.get(db, mv_id)
    assert fetched is not None
    recent = movement_crud.get_recent_for_train(db, "TR_12423", limit=10)
    assert any(m.id == mv_id for m in recent)

    # 3. Update
    upd_in = TrainMovementUpdate(delay_minutes=5.0, notes="Updated telemetry note")
    updated = movement_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.delay_minutes == 5.0
    assert updated.notes == "Updated telemetry note"

    # 4. Delete
    removed = movement_crud.remove(db, id=mv_id)
    assert removed.id == mv_id
    assert movement_crud.get(db, mv_id) is None
    print("[PASS]")


def test_conflict_crud(db):
    print("  Testing 7/13: Conflict CRUD...", end=" ")
    test_id = "TEST_CONF_001"
    now = datetime.now(UTC)
    # 1. Create
    c_in = ConflictCreate(
        conflict_id=test_id,
        resource_type="block",
        resource_id="BLK_NDLS_GZB_DN",
        involved_trains=["TR_12423", "TR_12397"],
        conflict_type="same_direction",
        severity="HIGH",
        status="OPEN",
        window_start=now,
        window_end=now + timedelta(minutes=15),
    )
    c = conflict_crud.create(db, obj_in=c_in)
    assert c.conflict_id == test_id
    assert c.status == "OPEN"

    # 2. Read
    fetched = conflict_crud.get(db, test_id)
    assert fetched is not None
    open_confs = conflict_crud.get_open_conflicts(db)
    assert any(x.conflict_id == test_id for x in open_confs)

    # 3. Update & resolve helper
    conflict_crud.resolve_conflict(db, test_id, new_status="RESOLVED")
    refetched = conflict_crud.get(db, test_id)
    assert refetched.status == "RESOLVED"

    upd_in = ConflictUpdate(severity="CRITICAL")
    updated = conflict_crud.update(db, db_obj=refetched, obj_in=upd_in)
    assert updated.severity == "CRITICAL"

    # 4. Delete
    removed = conflict_crud.remove(db, id=test_id)
    assert removed.conflict_id == test_id
    assert conflict_crud.get(db, test_id) is None
    print("[PASS]")


def test_candidate_action_crud(db):
    print("  Testing 8/13: CandidateAction CRUD...", end=" ")
    test_c_id = "CONF_CAN_TEST_01"
    now = datetime.now(UTC)
    # Setup parent conflict
    parent_c = ConflictCreate(
        conflict_id=test_c_id,
        resource_type="block",
        resource_id="BLK_GZB_ALJN_DN",
        involved_trains=["TR_12423", "TR_12397"],
        conflict_type="same_direction",
        severity="HIGH",
        status="OPEN",
        window_start=now,
        window_end=now + timedelta(minutes=10),
    )
    conflict_crud.create(db, obj_in=parent_c)

    # 1. Create CandidateAction
    act_id = "TEST_ACT_001"
    act_in = CandidateActionCreate(
        action_id=act_id,
        conflict_id=test_c_id,
        action_type="HOLD_AT_LOOP",
        target_train_id="TR_12397",
        hold_duration_minutes=10,
        is_feasible=True,
        feasibility_reason="Loop line available at Ghaziabad",
        projected_delay_minutes=10.0,
    )
    act = candidate_action_crud.create(db, obj_in=act_in)
    assert act.action_id == act_id
    assert act.hold_duration_minutes == 10

    # 2. Read
    fetched = candidate_action_crud.get(db, act_id)
    assert fetched is not None
    by_c = candidate_action_crud.get_by_conflict(db, test_c_id)
    assert any(a.action_id == act_id for a in by_c)
    feas = candidate_action_crud.get_feasible(db, test_c_id)
    assert any(a.action_id == act_id for a in feas)

    # 3. Update
    upd_in = CandidateActionUpdate(hold_duration_minutes=12, projected_delay_minutes=12.0)
    updated = candidate_action_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.hold_duration_minutes == 12
    assert updated.projected_delay_minutes == 12.0

    # 4. Delete
    removed = candidate_action_crud.remove(db, id=act_id)
    assert removed.action_id == act_id
    assert candidate_action_crud.get(db, act_id) is None

    # Cleanup parent conflict
    conflict_crud.remove(db, id=test_c_id)
    print("[PASS]")


def test_prediction_crud(db):
    print("  Testing 9/13: Prediction CRUD...", end=" ")
    pred_id = "TEST_PRED_001"
    now = datetime.now(UTC)
    # 1. Create
    p_in = PredictionCreate(
        prediction_id=pred_id,
        train_id="TR_12423",
        target_resource_id="CNB",
        predicted_arrival=now + timedelta(hours=2),
        predicted_delay_minutes=4.5,
        confidence_interval_low=2.0,
        confidence_interval_high=7.0,
        confidence_score=0.92,
        model_version="v1.4-lightgbm",
        feature_factors={"weather": "clear", "density": 0.65},
    )
    p = prediction_crud.create(db, obj_in=p_in)
    assert p.prediction_id == pred_id

    # 2. Read
    fetched = prediction_crud.get(db, pred_id)
    assert fetched is not None
    for_res = prediction_crud.get_for_resource(db, "CNB")
    assert any(x.prediction_id == pred_id for x in for_res)

    # 3. Update
    upd_in = PredictionUpdate(predicted_delay_minutes=6.0, confidence_score=0.95)
    updated = prediction_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.predicted_delay_minutes == 6.0
    assert updated.confidence_score == 0.95

    # 4. Delete
    removed = prediction_crud.remove(db, id=pred_id)
    assert removed.prediction_id == pred_id
    assert prediction_crud.get(db, pred_id) is None
    print("[PASS]")


def test_simulation_run_crud(db):
    print("  Testing 10/13: SimulationRun CRUD...", end=" ")
    sim_id = "TEST_SIM_001"
    # 1. Create
    sim_in = SimulationRunCreate(
        simulation_id=sim_id,
        conflict_id=None,
        candidate_action_id=None,
        action_type="HOLD_AT_LOOP",
        target_train_id="TR_12423",
        hold_minutes=8,
        original_conflict_resolved=True,
        projected_total_delay=8.0,
        new_conflicts_count=0,
        cascading_conflicts=[],
        simulation_payload={"test": True},
    )
    sim = simulation_run_crud.create(db, obj_in=sim_in)
    assert sim.simulation_id == sim_id
    assert sim.original_conflict_resolved is True

    # 2. Read
    fetched = simulation_run_crud.get(db, sim_id)
    assert fetched is not None
    assert fetched.hold_minutes == 8

    # 3. Update
    upd_in = SimulationRunUpdate(projected_total_delay=10.0, new_conflicts_count=1)
    updated = simulation_run_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.projected_total_delay == 10.0
    assert updated.new_conflicts_count == 1

    # 4. Delete
    removed = simulation_run_crud.remove(db, id=sim_id)
    assert removed.simulation_id == sim_id
    assert simulation_run_crud.get(db, sim_id) is None
    print("[PASS]")


def test_recommendation_crud(db):
    print("  Testing 11/13: Recommendation CRUD...", end=" ")
    test_c_id = "CONF_REC_TEST_01"
    now = datetime.now(UTC)
    # Setup parent conflict
    parent_c = ConflictCreate(
        conflict_id=test_c_id,
        resource_type="block",
        resource_id="BLK_ALJN_HRS_DN",
        involved_trains=["TR_12423", "TR_12397"],
        conflict_type="same_direction",
        severity="HIGH",
        status="OPEN",
        window_start=now,
        window_end=now + timedelta(minutes=10),
    )
    conflict_crud.create(db, obj_in=parent_c)

    # 1. Create Recommendation
    rec_id = "TEST_REC_001"
    rec_in = RecommendationCreate(
        recommendation_id=rec_id,
        conflict_id=test_c_id,
        action_type="HOLD_AT_LOOP",
        affected_trains=["TR_12397"],
        proposed_action="Hold Express at loop to allow Rajdhani to pass",
        predicted_delay=6.0,
        simulation_result={"TR_12397": 6, "TR_12423": 0},
        feasibility_status="FEASIBLE",
        explanation="Minimizes passenger weighted delay",
        ranking_score=1,
        controller_status="PENDING",
    )
    rec = recommendation_crud.create(db, obj_in=rec_in)
    assert rec.recommendation_id == rec_id

    # 2. Read
    fetched = recommendation_crud.get(db, rec_id)
    assert fetched is not None
    by_c = recommendation_crud.get_by_conflict(db, test_c_id)
    assert any(r.recommendation_id == rec_id for r in by_c)

    # 3. Update & status helper
    recommendation_crud.update_status(db, rec_id, "ACCEPTED")
    refetched = recommendation_crud.get(db, rec_id)
    assert refetched.controller_status == "ACCEPTED"

    upd_in = RecommendationUpdate(feasibility_status="FEASIBLE", controller_status="OVERRIDDEN")
    updated = recommendation_crud.update(db, db_obj=refetched, obj_in=upd_in)
    assert updated.controller_status == "OVERRIDDEN"

    # 4. Delete
    removed = recommendation_crud.remove(db, id=rec_id)
    assert removed.recommendation_id == rec_id
    assert recommendation_crud.get(db, rec_id) is None

    # Cleanup parent conflict
    conflict_crud.remove(db, id=test_c_id)
    print("[PASS]")


def test_decision_crud(db):
    print("  Testing 12/13: ControllerDecision CRUD...", end=" ")
    # Grab an existing seeded recommendation using recommendation_crud
    recs = recommendation_crud.get_multi(db, limit=1)
    assert len(recs) > 0, "A recommendation must exist in the database for decision test."
    rec = recs[0]

    # 1. Create via record_decision helper
    d = decision_crud.record_decision(
        db,
        rec_id=rec.recommendation_id,
        controller_id="TEST_CONTROLLER_01",
        decision_type="OVERRIDE",
        override_action="Manual test controller override action note",
        modified_parameters={"test_flag": True, "custom_delay": 5},
    )
    d_id = d.decision_id
    assert d_id is not None
    assert d.decision_type == "OVERRIDE"

    # 2. Read
    fetched = decision_crud.get(db, d_id)
    assert fetched is not None
    history = decision_crud.get_history(db, controller_id="TEST_CONTROLLER_01")
    assert any(x.decision_id == d_id for x in history)

    # 3. Update
    upd_in = ControllerDecisionUpdate(override_action="Revised controller note", modified_parameters={"test_flag": False})
    updated = decision_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.override_action == "Revised controller note"

    # 4. Delete
    removed = decision_crud.remove(db, id=d_id)
    assert removed.decision_id == d_id
    assert decision_crud.get(db, d_id) is None
    print("[PASS]")


def test_disruption_crud(db):
    print("  Testing 13/13: Disruption CRUD...", end=" ")
    disp_id = "TEST_DISP_001"
    now = datetime.now(UTC)
    # 1. Create
    disp_in = DisruptionCreate(
        disruption_id=disp_id,
        disruption_type="SPEED_RESTRICTION",
        affected_resource_id="BLK_TDL_FZD_DN",
        affected_resource_type="block",
        severity="MODERATE",
        start_time=now - timedelta(minutes=10),
        end_time=now + timedelta(hours=2),
        speed_limit_kmph=50.0,
        description="Track maintenance speed limit test",
    )
    disp = disruption_crud.create(db, obj_in=disp_in)
    assert disp.disruption_id == disp_id
    assert disp.speed_limit_kmph == 50.0

    # 2. Read
    fetched = disruption_crud.get(db, disp_id)
    assert fetched is not None
    active_disps = disruption_crud.get_active(db, at_time=now)
    assert any(d.disruption_id == disp_id for d in active_disps)
    res_disps = disruption_crud.get_for_resource(db, "BLK_TDL_FZD_DN")
    assert any(d.disruption_id == disp_id for d in res_disps)

    # 3. Update
    upd_in = DisruptionUpdate(severity="SEVERE", speed_limit_kmph=30.0, description="Severe speed restriction")
    updated = disruption_crud.update(db, db_obj=fetched, obj_in=upd_in)
    assert updated.severity == "SEVERE"
    assert updated.speed_limit_kmph == 30.0

    # 4. Delete
    removed = disruption_crud.remove(db, id=disp_id)
    assert removed.disruption_id == disp_id
    assert disruption_crud.get(db, disp_id) is None
    print("[PASS]")
