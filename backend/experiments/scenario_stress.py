"""Generation and structural validation only. Run from backend as a module."""
from collections import Counter
from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import get_args
import json
import platform
from pydantic import ValidationError
from app.data.synthetic_generator import generate_scenario
from app.domain.scenario import Configuration, Family, Scenario


def run(count=1000):
    families = get_args(Family)
    fingerprints, durations, errors, failures = set(), [], [], []
    distribution = Counter()
    checks = duplicates = structural = 0
    start = perf_counter()
    for seed in range(count):
        family = families[seed % len(families)]
        distribution[family] += 1
        try:
            config = Configuration(seed=seed, family=family)
            t = perf_counter()
            scenario = generate_scenario(config)
            duration = perf_counter() - t
            restored = Scenario.model_validate_json(scenario.canonical())
            digest = restored.fingerprint
            if restored != scenario:
                raise ValueError("Round trip mismatch")
            duplicates += int(digest in fingerprints)
            fingerprints.add(digest)
            durations.append(duration)
            if seed % 17 == 0:
                checks += 1
                if generate_scenario(config).canonical() != scenario.canonical():
                    failures.append(seed)
        except Exception as exc:
            structural += int(isinstance(exc, ValidationError))
            errors.append({"seed": seed, "error": str(exc)})
    return dict(python=platform.python_version(), attempted=count, generated=len(durations),
                sequence="seed=0..999, family=order[seed % 6]", order=families,
                distribution=distribution, failures=len(errors), errors=errors,
                structural_failures=structural, duplicate_fingerprints=duplicates,
                repeat_checks=checks, mismatches=failures, total_seconds=perf_counter()-start,
                generation_seconds=sum(durations), mean_seconds=mean(durations) if durations else None,
                maximum_seconds=max(durations, default=None))


if __name__ == "__main__":
    result = run()
    report = json.dumps(result, indent=2)
    Path(__file__).with_name("scenario_stress.json").write_text(report + "\n", encoding="utf8")
    print(report)
    if result["failures"] or result["mismatches"] or result["duplicate_fingerprints"]:
        raise SystemExit(1)
