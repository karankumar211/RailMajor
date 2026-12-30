# Scenario-aware split calibration

Using only the 60 calibration scenarios, compute each scenario's higher empirical 90th percentile absolute error. Sort those 60 scores. For nominal level q choose rank ceil(61 q), capped at 60, using one-based indexing. The interval is point plus or minus the resulting radius with lower endpoint clipped at the physical floor. Calibrate the baseline separately. No retraining occurred.

The nominal 80 and 90 percent levels target the proportion of scenarios in which at least 90 percent of movements are covered. Locked empirical scenario rates were 83.33 and 90.83 percent. Movement coverages were 93.51 and 93.92 percent. Mean widths were 25.88 and 26.02 seconds. Median widths were 28.74 and 28.91 seconds. Radius values were 14.368 and 14.453 seconds. Scores and group-specific rates are in calibration_results.json and locked_test_results.json.

This hierarchy respects correlated observations but the fixed corridor and deterministic allocation limit exchangeability claims. The broad uncertainty probe reduced 90-level movement coverage to 24.84 percent. Treat this as an observed failure under distribution shift. No per-prediction correctness probability or real-world guarantee follows.
