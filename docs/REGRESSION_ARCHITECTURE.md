# Phase 10 entry forecasts

The isolated backend/prediction package supports two forecasts at an authorized block entry. Runtime forecasts cover the block just entered. Delay forecasts cover the immediately following station. No destination extrapolation, railway control, state writes or optimizer adjustment occurs. The original app and simulation packages stay intact under historical source checks.

1. experiments/phase10/audit.py checks historical artifacts. generate.py runs fresh Phase 9 episodes in memory and creates hashed episode checkpoints. data.py verifies scenario signatures, target identities and split counts before writing Parquet.
2. prediction/features.py owns the observable contract. prediction/models.py fits training-only preprocessing and performs physical reconstruction. train.py ranks fixed validation candidates and seals selection before calibration and testing.
3. evaluate.py loads only verified selected research material, calibrates intervals and scores the locked cohort. studies.py uses training and validation exclusively. The registry stores complete pipeline, preprocessing copy, reference parameters and interval evidence in each version.
4. prediction/service.py checks exact entry history and returns a separate advisory prediction. The [authenticated API](PREDICTION_API.md) is an independent ASGI service. [Reproduction](ML_REPRODUCIBILITY.md) and [results](REGRESSION_BENCHMARK.md) describe the study boundary.
