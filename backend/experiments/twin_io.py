"""Small isolated I/O sample, independent of the reducer stress timings."""
import json
import logging
import os
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import get_args

from .digital_twin_stress import Family, Configuration, generate_scenario, stats, sequence


def sample():
    if "app.config" in sys.modules:
        raise RuntimeError("Use a dedicated interpreter for the I/O sample")
    with TemporaryDirectory(prefix="twin-io-") as directory:
        path = Path(directory) / "probe.sqlite"
        os.environ.update(DATABASE_URL="sqlite:///" + path.as_posix(), ENVIRONMENT="testing",
                          ENABLE_DEMO="false", JWT_SECRET=secrets.token_urlsafe(48))
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
        from app.main import app
        from app.database.db import SessionLocal, engine
        from app.database.scenarios import store
        from app.services.twin.repository import accept, current, historical
        from fastapi.testclient import TestClient
        assert Path(engine.url.database) == path
        logging.getLogger("railopt.http").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        results = {}
        try:
            with TestClient(app) as client:
                response = client.post("/api/v1/auth/register", json={
                    "username": "sample_dispatcher", "password": secrets.token_urlsafe(24)})
                response.raise_for_status()
                client.headers["Authorization"] = "Bearer " + response.json()["access_token"]
                for mode in ("sqlite", "testclient"):
                    writes, reads = [], []
                    for seed, family in enumerate(get_args(Family)):
                        scenario = generate_scenario(Configuration(seed=seed, family=family))
                        with SessionLocal() as db:
                            key = store(db, scenario, mode + str(seed))
                            base = f"/api/v1/scenarios/{key}/twin"
                            for event in sequence(scenario, key):
                                start = perf_counter()
                                if mode == "sqlite":
                                    accept(db, key, event)
                                else:
                                    suffix = "initialize" if event.kind == "initialize" else "events"
                                    response = client.post(base + "/" + suffix, json=event.model_dump())
                                    response.raise_for_status()
                                writes.append(1000 * (perf_counter() - start))
                                start = perf_counter()
                                if mode == "sqlite":
                                    state = current(db, key)
                                else:
                                    response = client.get(base + "/state")
                                    response.raise_for_status()
                                reads.append(1000 * (perf_counter() - start))
                                digest = state.snapshot_fingerprint if mode == "sqlite" else response.json()["snapshot_fingerprint"]
                                assert historical(db, key, event.expected_version+1).snapshot_fingerprint == digest
                    results[mode] = {"writes": stats(writes), "reads": stats(reads)}
        finally:
            engine.dispose()
    return results


if __name__ == "__main__":
    output = json.dumps(sample(), indent=2)
    Path(__file__).with_suffix(".json").write_text(output+"\n", encoding="utf8")
    print(output)
