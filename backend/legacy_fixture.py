"""Isolated historical API fixture. Never imported by application routes."""
import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.db import Base, SessionLocal
from app.database.models import (
    Station,
    Platform,
    BlockSection,
    Junction,
    Train,
    Schedule,
    TrainMovement,
    TrainState,
    Conflict,
    CandidateAction,
    Prediction,
    SimulationRun,
    Recommendation,
    ControllerDecision,
    Disruption,
    DisruptionEvent,
)
from app.services.conflict_detection import detect_conflicts
from app.services.optimizer import resolve_all_open_conflicts

# ==============================================================================
# Topology Specification: Delhi-Kanpur Main Trunk Corridor (NCR)
# ==============================================================================

from app.data.corridor import STATION_DATA, MAINLINE_PAIRS, BRANCH_PAIRS, TRAIN_TEMPLATES, get_station_sequence

class ScenarioExists(RuntimeError):
    """The current schema can safely hold only one scenario."""


def require_empty_dataset(db: Session):
    for table in Base.metadata.sorted_tables:
        if table.name == "scenario_records" and not db.scalar(select(table.c.scenario_id).where(table.c.legacy.is_(False))):
            continue
        if table.name != "users" and db.execute(select(table).limit(1)).first() is not None:
            raise ScenarioExists("Existing railway data is protected. Use a new migrated database.")


def generate_topology(db: Session, rng: random.Random) -> Dict[str, List]:
    """Generates stations, platforms, block sections, and junctions."""
    stations = []
    platforms = []
    block_sections = []
    junctions = []

    # 1. Create Stations & Platforms
    for s_info in STATION_DATA:
        st = Station(
            station_id=s_info["id"],
            name=s_info["name"],
            division_id=s_info["division"],
            platform_count=s_info["platforms"],
            code=s_info["code"],
            latitude=s_info["lat"],
            longitude=s_info["lon"],
        )
        stations.append(st)
        db.add(st)

        # Create platforms (Platform 1 is main line, higher numbers can be loop lines)
        for p_idx in range(1, s_info["platforms"] + 1):
            is_loop = p_idx > 2  # Platforms 3+ are loop lines for overtakes/holds
            pf = Platform(
                platform_id=f"{s_info['id']}_PF_{p_idx}",
                station_id=s_info["id"],
                platform_number=p_idx,
                availability=True,
                occupied_by_train=None,
                length_m=650.0 if not is_loop else 720.0,
                loop_line=is_loop,
                resource_id=f"{s_info['id']}_PF_{p_idx}",
                resource_type="platform",
            )
            platforms.append(pf)
            db.add(pf)

    # 2. Create Block Sections (Double Track Territory)
    for from_st, to_st, dist in MAINLINE_PAIRS:
        # DOWN Line (Away from Delhi)
        blk_dn = BlockSection(
            block_id=f"BLK_{from_st}_{to_st}_DN",
            start_station=from_st,
            end_station=to_st,
            direction="DOWN",
            occupancy_status="CLEAR",
            occupied_by_train=None,
            capacity=1,
            length_km=dist,
            max_speed_kmph=130.0,
            resource_id=f"BLK_{from_st}_{to_st}_DN",
            resource_type="block",
        )
        block_sections.append(blk_dn)
        db.add(blk_dn)

        # UP Line (Towards Delhi)
        blk_up = BlockSection(
            block_id=f"BLK_{to_st}_{from_st}_UP",
            start_station=to_st,
            end_station=from_st,
            direction="UP",
            occupancy_status="CLEAR",
            occupied_by_train=None,
            capacity=1,
            length_km=dist,
            max_speed_kmph=130.0,
            resource_id=f"BLK_{to_st}_{from_st}_UP",
            resource_type="block",
        )
        block_sections.append(blk_up)
        db.add(blk_up)

    # Branch Lines
    for from_st, to_st, dist in BRANCH_PAIRS:
        blk_branch_dn = BlockSection(
            block_id=f"BLK_{from_st}_{to_st}_DN",
            start_station=from_st,
            end_station=to_st,
            direction="DOWN",
            occupancy_status="CLEAR",
            occupied_by_train=None,
            capacity=1,
            length_km=dist,
            max_speed_kmph=100.0,
            resource_id=f"BLK_{from_st}_{to_st}_DN",
            resource_type="block",
        )
        block_sections.append(blk_branch_dn)
        db.add(blk_branch_dn)

        blk_branch_up = BlockSection(
            block_id=f"BLK_{to_st}_{from_st}_UP",
            start_station=to_st,
            end_station=from_st,
            direction="UP",
            occupancy_status="CLEAR",
            occupied_by_train=None,
            capacity=1,
            length_km=dist,
            max_speed_kmph=100.0,
            resource_id=f"BLK_{to_st}_{from_st}_UP",
            resource_type="block",
        )
        block_sections.append(blk_branch_up)
        db.add(blk_branch_up)

    # 3. Create Junctions
    junc_gzb = Junction(
        junction_id="JNC_GZB",
        name="Ghaziabad Junction Triangle",
        connected_blocks=["BLK_NDLS_GZB_DN", "BLK_GZB_ALJN_DN", "BLK_GZB_MB_DN", "BLK_ALJN_GZB_UP", "BLK_MB_GZB_UP", "BLK_GZB_NDLS_UP"],
        occupancy_status="CLEAR",
        occupied_by_train=None,
        resource_id="JNC_GZB",
        resource_type="junction",
    )
    junc_tdl = Junction(
        junction_id="JNC_TDL",
        name="Tundla Junction Interlocking",
        connected_blocks=["BLK_HRS_TDL_DN", "BLK_TDL_FZD_DN", "BLK_TDL_AF_DN", "BLK_FZD_TDL_UP", "BLK_AF_TDL_UP", "BLK_TDL_HRS_UP"],
        occupancy_status="CLEAR",
        occupied_by_train=None,
        resource_id="JNC_TDL",
        resource_type="junction",
    )
    junctions.extend([junc_gzb, junc_tdl])
    db.add(junc_gzb)
    db.add(junc_tdl)

    db.flush()
    return {
        "stations": stations,
        "platforms": platforms,
        "blocks": block_sections,
        "junctions": junctions,
    }


def generate_trains_and_schedules(
    db: Session,
    topology: Dict[str, List],
    base_time: datetime,
    rng: random.Random,
) -> Tuple[List[Train], List[Schedule], List[TrainMovement]]:
    """Generates trains, timetables across operating window, and initial telemetry states."""
    trains = []
    schedules = []
    movements = []

    # Map block sections for fast lookup
    block_map: Dict[Tuple[str, str], BlockSection] = {}
    for b in topology["blocks"]:
        block_map[(b.start_station, b.end_station)] = b

    # Map station platforms
    st_pf_map: Dict[str, List[Platform]] = {}
    for pf in topology["platforms"]:
        st_pf_map.setdefault(pf.station_id, []).append(pf)

    # 1. Create and persist all 20 Trains first to satisfy foreign key constraints
    train_metadata: List[Dict[str, Any]] = []

    for idx, tmpl in enumerate(TRAIN_TEMPLATES):
        station_seq = get_station_sequence(tmpl["route_type"], tmpl["dir"])
        source_station = station_seq[0]
        dest_station = station_seq[-1]

        # Injected delay values to establish realistic operational scenarios
        injected_delay = 0.0
        if tmpl["id"] == "TR_BOXN_1":
            injected_delay = 24.0  # Slow freight delayed ahead of Express
        elif tmpl["id"] == "TR_12553":
            injected_delay = 18.0  # Express running behind schedule
        elif tmpl["id"] == "TR_04184":
            injected_delay = 12.0  # Passenger shuttle late
        elif rng.random() < 0.25:
            injected_delay = float(rng.randint(5, 15))

        start_offset_mins = (idx * 5) % 95
        sched_arr = base_time + timedelta(minutes=start_offset_mins)
        sched_dep = sched_arr + timedelta(minutes=10)
        act_arr = sched_arr + timedelta(minutes=int(injected_delay))
        act_dep = sched_dep + timedelta(minutes=int(injected_delay))
        train_status = "ON-TIME" if injected_delay == 0.0 else "DELAYED"

        tr = Train(
            train_id=tmpl["id"],
            train_name=tmpl["name"],
            train_class=tmpl["class"],
            source=source_station,
            destination=dest_station,
            current_location=station_seq[0] + "_PF_1",
            direction=tmpl["dir"],
            scheduled_arrival=sched_arr,
            scheduled_departure=sched_dep,
            actual_arrival=act_arr,
            actual_departure=act_dep,
            current_delay=injected_delay,
            status=train_status,
            max_speed_kmph=tmpl["speed"],
        )
        trains.append(tr)
        db.add(tr)

        train_metadata.append({
            "tmpl": tmpl,
            "train_obj": tr,
            "station_seq": station_seq,
            "injected_delay": injected_delay,
            "train_status": train_status,
            "start_offset_mins": start_offset_mins,
        })

    # Flush all trains to DB so subsequent foreign key references resolve
    db.flush()

    # 2. Build detailed timetables, schedules, and live telemetry movements
    for meta in train_metadata:
        tmpl = meta["tmpl"]
        tr = meta["train_obj"]
        station_seq = meta["station_seq"]
        injected_delay = meta["injected_delay"]
        train_status = meta["train_status"]
        start_offset_mins = meta["start_offset_mins"]

        curr_time = base_time + timedelta(minutes=start_offset_mins)
        seq_order = 1
        curr_resource_for_state = None

        for s_idx, st_id in enumerate(station_seq):
            pfs = st_pf_map.get(st_id, [])
            if tmpl["class"] == "Freight":
                loop_pfs = [p for p in pfs if p.loop_line]
                selected_pf = loop_pfs[0] if loop_pfs else pfs[0]
            elif tmpl["class"] == "Rajdhani":
                selected_pf = pfs[0]
            else:
                selected_pf = pfs[s_idx % len(pfs)]

            # Dwell time
            if s_idx == 0:
                dwell_mins = 0
            elif s_idx == len(station_seq) - 1:
                dwell_mins = 10
            else:
                if tmpl["class"] == "Rajdhani":
                    dwell_mins = 2 if st_id in ["GZB", "TDL", "CNB"] else 0
                elif tmpl["class"] == "Express":
                    dwell_mins = 3 if st_id in ["GZB", "ALJN", "TDL", "ETW", "CNB"] else 1
                elif tmpl["class"] == "Passenger":
                    dwell_mins = 2
                else:  # Freight
                    dwell_mins = 5 if selected_pf.loop_line else 0

            arrival_time = curr_time
            departure_time = arrival_time + timedelta(minutes=dwell_mins)

            sch_pf = Schedule(
                schedule_id=f"SCH_{tmpl['id']}_{seq_order}",
                train_id=tmpl["id"],
                resource_id=selected_pf.platform_id,
                resource_type="platform",
                sequence_order=seq_order,
                planned_arrival=arrival_time,
                planned_departure=departure_time,
            )
            schedules.append(sch_pf)
            db.add(sch_pf)
            seq_order += 1

            if curr_resource_for_state is None and arrival_time <= base_time + timedelta(minutes=45) <= departure_time:
                curr_resource_for_state = selected_pf.platform_id

            curr_time = departure_time

            # Schedule across connecting block section if not terminal station
            if s_idx < len(station_seq) - 1:
                next_st = station_seq[s_idx + 1]
                blk = block_map.get((st_id, next_st))
                if blk:
                    effective_speed = min(tmpl["speed"], blk.max_speed_kmph) * 0.85
                    transit_mins = max(4.0, (blk.length_km / effective_speed) * 60.0)

                    block_entry = curr_time
                    block_exit = block_entry + timedelta(minutes=round(transit_mins, 1))

                    sch_blk = Schedule(
                        schedule_id=f"SCH_{tmpl['id']}_{seq_order}",
                        train_id=tmpl["id"],
                        resource_id=blk.block_id,
                        resource_type="block",
                        sequence_order=seq_order,
                        planned_arrival=block_entry,
                        planned_departure=block_exit,
                    )
                    schedules.append(sch_blk)
                    db.add(sch_blk)
                    seq_order += 1

                    if curr_resource_for_state is None and block_entry <= base_time + timedelta(minutes=45) <= block_exit:
                        curr_resource_for_state = blk.block_id

                    curr_time = block_exit

        # Initial Live TrainMovement (Telemetry tick at simulated current time: base_time + 45 min)
        default_resource = curr_resource_for_state or (station_seq[0] + "_PF_1")
        tr.current_location = default_resource

        # Mark infrastructure occupancy
        if default_resource.startswith("BLK_"):
            blk_obj = next((b for b in topology["blocks"] if b.block_id == default_resource), None)
            if blk_obj:
                blk_obj.occupancy_status = "OCCUPIED"
                blk_obj.occupied_by_train = tr.train_id
        elif "_PF_" in default_resource:
            pf_obj = next((p for p in topology["platforms"] if p.platform_id == default_resource), None)
            if pf_obj:
                pf_obj.availability = False
                pf_obj.occupied_by_train = tr.train_id

        mv = TrainMovement(
            train_id=tmpl["id"],
            timestamp=base_time + timedelta(minutes=45),
            location_id=default_resource,
            location_type="block" if default_resource.startswith("BLK_") else "platform",
            speed_kmph=tmpl["speed"] if default_resource.startswith("BLK_") else 0.0,
            delay_minutes=injected_delay,
            event_type="OCCUPIED" if default_resource.startswith("BLK_") else "HOLD_AT_LOOP",
            notes=f"Active telemetry tick at simulated T+45min. Current status: {train_status}",
            predicted_eta=base_time + timedelta(minutes=75 + int(injected_delay)),
            confidence_score=0.96,
        )
        movements.append(mv)
        db.add(mv)

    db.flush()
    return trains, schedules, movements



def prepare_legacy_fixture():
    """Only for isolated regression tests of the pre-Phase 2 service stack."""
    rng = random.Random(42)
    with SessionLocal() as db:
        require_empty_dataset(db)
        topology = generate_topology(db, rng)
        generate_trains_and_schedules(db, topology, datetime(2025, 1, 1, 8), rng)
        db.commit()
        detect_conflicts(db)
        resolve_all_open_conflicts(db)
