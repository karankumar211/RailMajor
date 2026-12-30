"""Trusted local publication only. No user-selected filesystem paths."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import joblib
import importlib.metadata
from . import trust
from .features import VERSION,TARGETS

ROOT = Path(__file__).resolve().parents[1]/"experiments"/"phase10"


def checked(path,expected):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError("ARTIFACT_INTEGRITY")
    return data


def selection():
    return json.loads(checked(ROOT/"selection.json",trust.SELECTION))


def catalog():
    return json.loads(checked(ROOT/"model_registry.json",trust.REGISTRY))


def load_model(task):
    if task not in TARGETS:
        raise ValueError("TASK")
    info = catalog()[task]
    if info["feature_schema"]!=VERSION or info["target_schema"]!="movement-1":
        raise ValueError("SCHEMA")
    for pkg,v in info["dependencies"]["versions"].items():
        if importlib.metadata.version(pkg)!=v:
            raise ValueError("DEPENDENCY_MISMATCH")
    path = ROOT/"registry"/info["version"]/task
    data = {k:checked(path/k,h) for k,h in info["files"].items()}
    bundle = json.loads(data["parameters.json"])
    bundle.update(info=info,model=joblib.load(BytesIO(data["model.joblib"])),
                  radii=json.loads(data["calibration.json"]))
    return bundle
