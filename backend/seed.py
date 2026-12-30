"""Append a scenario to a migrated database. No downstream processing."""
import argparse
from app.database.db import SessionLocal
from app.database.scenarios import store
from app.domain.scenario import Configuration
from app.data.synthetic_generator import generate_scenario


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("seed", type=int, nargs="?", default=42)
    parser.add_argument("--family", default="normal")
    args = parser.parse_args()
    scenario = generate_scenario(Configuration(**vars(args)))
    with SessionLocal() as db:
        print(store(db, scenario), scenario.fingerprint)
