# Model selection

The manifest fixes a CPU grid of 18 regressors per task. Each algorithm predicts the target directly and predicts a correction to its physical floor. Linear regression uses default ordinary least squares. Ridge compares alpha 1 and 100. Forest uses 24 trees, depth 6 or 12, minimum leaf 20 and feature fraction 0.8. Histogram boosting uses 75 rounds, learning rate 0.1, leaves 8 or 24 and minimum leaf 30. XGBoost uses 85 rounds, depth 3 or 6, learning rate 0.1, subsample 0.9 and L2 coefficient 2. Random seed 1042 and bounded CPU threads. Histogram early stopping is disabled.

Within ML and reference tracks separately, rank by constrained violations, validation MAE, P95, worst family MAE, measured latency and serialized size. The baseline stays preferred unless the ML winner has a smaller validation MAE. Both tasks selected the depth-12 residual forest at 6.7455 s versus 8.7263 s. The training record stores every attempt with the raw and constrained errors, size, timestamps and timing. There were no failed configurations.

Validation prefixes of 25, 50, 100, 200 and 300 training scenarios gave 7.129, 6.946, 6.856, 6.775 and 6.746 s. The last 100 scenarios yielded about 0.029 s improvement. No larger training cohort was generated. Validation feature ablations are diagnostic only. The winners were unchanged after locked evaluation.
