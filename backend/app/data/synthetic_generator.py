"""Pure requested timetables for the synthetic Delhi-Kanpur corridor."""
from random import Random
from .corridor import STATION_DATA, MAINLINE_PAIRS, BRANCH_PAIRS, TRAIN_TEMPLATES, get_station_sequence
from app.domain.scenario import Configuration, Scenario
from app.domain.infrastructure import Arc, Resource, Station, JunctionGroup
from app.domain.trains import Stop, Train
from app.domain.disruptions import Disruption

# Priority and passenger assumptions for the demo corridor.
CLASSES = ("Rajdhani", "Express", "Passenger", "Freight")


def generate_scenario(config: Configuration) -> Scenario:
    rng = Random(config.seed)
    stations, resources, arcs, groups, trains = [], {}, {}, [], []
    platforms = {}
    for row in STATION_DATA:
        sid = row["id"]
        stations.append(Station(id=sid, name=row["name"], min_dwell=config.dwell))
        platforms[sid] = []
        for n in range(1, row["platforms"] + 1):
            key = f"{sid}_PF_{n}"
            platforms[sid].append(key)
            resources[key] = Resource(id=key, kind="loop" if n > 2 else "platform", station=sid,
                                      length_m=config.platform_length_m, speed_kmh=config.station_speed_kmh,
                                      headway=0, can_hold=True)

    for x, y, km in MAINLINE_PAIRS + BRANCH_PAIRS:
        shared = config.family == "opposing" and x == "NDLS"
        for u, v, direction, suffix in ((x, y, "DOWN", "DN"), (y, x, "UP", "UP")):
            block = f"BLK_{x}_{y}_SHARED" if shared else f"BLK_{u}_{v}_{suffix}"
            resources[block] = Resource(id=block, kind="block", headway=config.headway,
                                        directions=("UP", "DOWN") if shared else (direction,),
                                        length_m=round(km * 1000), speed_kmh=config.block_speed_kmh)
            arcs[u, v] = Arc(id=f"ARC_{u}_{v}", source=u, target=v, block=block, direction=direction)
    for sid in ("GZB", "TDL"):
        key = "JNC_" + sid
        resources[key] = Resource(id=key, kind="junction", station=sid, length_m=config.junction_length_m,
                                  speed_kmh=config.station_speed_kmh, headway=config.headway)
        groups.append(JunctionGroup(id="GROUP_" + sid, junction=key, incompatible_arcs=tuple(
            a.id for a in arcs.values() if sid in (a.source, a.target))))

    events = []
    for i, row in enumerate(TRAIN_TEMPLATES):
        seq = get_station_sequence(row["route_type"], row["dir"])
        release = (i * config.spacing) % 5700 + rng.randrange(30)
        if config.family == "congestion":
            release = rng.randrange(10)
        if config.family == "opposing" and i < 2:
            seq = ["NDLS", "GZB"] if not i else ["GZB", "NDLS"]
            release = 0
        delay = 0
        if i == 0 and config.family in ("single", "compound"):
            delay = rng.randint(300, 1500)
            events.append(Disruption(id="D_DELAY", target=row["id"], start=0, end=delay, kind="initial_delay"))
        stops, route = [], []
        clock = release
        speed = int(row["speed"])
        cls = row["class"]
        for n, sid in enumerate(seq):
            choices = platforms[sid]
            platform = choices[2] if cls == "Freight" and len(choices) > 2 else choices[n % len(choices)]
            departure = clock + (config.dwell if n else 0)
            stops.append(Stop(station=sid, platform=platform, arrival=clock, departure=departure))
            if n + 1 < len(seq):
                arc = arcs[sid, seq[n + 1]]
                route.append(arc.id)
                track = resources[arc.block]
                # Ceiling of metres / (km/h converted to m/s).
                denominator = 5 * min(speed, track.speed_kmh)
                clock = departure + (18 * track.length_m + denominator - 1) // denominator
        profile = CLASSES.index(cls)
        weight, load = config.priorities[profile], config.passenger_estimates[profile]
        trains.append(Train(id=row["id"], number=row["num"], name=row["name"], train_class=cls,
                            direction=row["dir"], origin=seq[0], destination=seq[-1], route=tuple(route),
                            stops=tuple(stops), release=release, initial_delay=delay, max_speed_kmh=speed,
                            priority_weight=weight, assumed_passengers=load, initial_position=stops[0].platform,
                            compatible_platforms=tuple(p for sid in seq for p in platforms[sid])))

    if config.family == "maintenance":
        events.append(Disruption(id="D_WORK", kind="maintenance", target="BLK_GZB_ALJN_DN",
                                 start=1800, end=5400))
    if config.family == "compound":
        for kind, target, options in (
            ("track_closure", "BLK_ALJN_HRS_DN", {}),
            ("platform_unavailable", "TDL_PF_1", {}),
            ("speed_limit", "BLK_GZB_ALJN_DN", {"speed_kmh": min(50, config.block_speed_kmh)}),
            ("weather", "BLK_GZB_ALJN_DN", {"runtime_percent": 125}),
            ("capacity_reduction", "GZB_PF_2", {"capacity": 0}),
        ):
            events.append(Disruption(id="D_" + kind, target=target, kind=kind, start=900, end=3600, **options))
    return Scenario(config=config, stations=tuple(stations), resources=tuple(resources.values()),
                    arcs=tuple(arcs.values()), groups=tuple(groups), trains=tuple(trains),
                    disruptions=tuple(events))
