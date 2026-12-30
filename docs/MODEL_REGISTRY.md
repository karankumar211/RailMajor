# Local research registry

The offline publisher in backend/experiments/phase10/evaluate.py produces model_registry.json and version directories under registry/. Inspect the model identifier, target, training evidence, schema, dependencies and component hashes before activation. Each selected residual forest plus preprocessing occupies 352,001 bytes. The bundle also supplies calibration and baseline parameters.

Only the local reviewer can change prediction/trust.py. Review the selection digest before scoring, then the registry digest and ACTIVE task set before serving. Restart the process after changing these pins. To withdraw a task remove it from ACTIVE. For rollback restore the reviewed registry and matching pins together, then restart and verify a known snapshot.

Joblib can execute code. Accept only locally trusted files. A checksum beside a downloaded file cannot establish trust. prediction/registry.py checks pinned metadata and artifact integrity before loading. Do not expose the directory for uploads. If model evidence fails, use the verified median rule where available or report unavailability.
