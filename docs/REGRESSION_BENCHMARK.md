# Phase 10 synthetic entry forecasts

The [partition protocol](ML_DATASET_PARTITIONS.md) assigns 300 scenarios to fitting, 60 to selection, 60 to calibration and 120 to the locked comparison. See [selection](REGRESSION_MODEL_SELECTION.md) and [raw results](../backend/experiments/phase10/locked_test_results.json). The 48 evaluations cover twelve reference fits and 36 regressors. Both tasks selected a 24-tree depth-12 residual forest with minimum leaf size 20, feature fraction 0.8 and seed 1042. Fit times were about 4.24 and 4.18 s. Validation MAE was 6.746 s against 8.726 for the training median.

## Locked movements

| Predictor | MAE seconds | RMSE seconds |
|---|---:|---:|
| Physical floor |12.063|15.659|
| Mean correction |8.804|9.985|
| Median correction |8.793|10.041|
| Residual forest |6.682|8.322|

Both tasks share these errors. The physical arrival bound was never below zero before clipping on these 15,440 movements. The arrival offset cancels, leaving the same residual. Treat this as one result. Median absolute error was 6.070 s, p90 13.707, p95 14.759 and bias -0.020. Runtime and delay R squared reached 0.999950 and 0.999999. Physics alone already explains 0.999825 of runtime variance. The selected models required no physical corrections. Direct delay forest outputs needed 1,283 corrections in the corresponding configuration.

Relative to the pooled median, the forest won 108 scenarios, tied zero and lost 12. Equal-weight mean improvement was 2.109 s (95% scenario bootstrap interval 1.516 to 2.732, 4,000 draws). Movement-weighted improvement was 24.01% (17.61 to 30.38%). Family MAE ranged from 6.394 to 6.897 s, class from 6.631 to 6.790 and policy from 5.668 to 6.984. The 48 pre-surprise movements averaged 7.741 s absolute error.

## Sensitivity

Validation MAE at 25, 50, 100, 200 and 300 training scenarios was 7.129, 6.946, 6.856, 6.775 and 6.746 s. Removing history raised it to 8.706. Removing disruption, occupancy, train or policy features gave 6.725, 6.738, 6.740 and 6.746 respectively. Physical features alone gave 8.781. See [importance](MODEL_EXPLAINABILITY.md).

The model can infer the simulation noise regime from history. Deterministic MAE was 2.029 s against 11 for the pooled median. On 12,352 noisy movements the model achieved 7.845 against 8.242, but a known-noise midpoint of 15 s achieved 7.686. Regime inference accounts for much of the pooled advantage.

| Stress case | Raw MAE seconds | Movement coverage at nominal 90% |
|---|---:|---:|
| Wider jitter |47.231|24.84%|
| Changed infrastructure parameters |6.812|94.14%|
| Missing optional features |9.061|81.18%|
| Unknown policy |6.848|93.91%|

The last two probe the predictor before service fallback. [Calibration](PREDICTION_UNCERTAINTY.md) assumes comparable scenarios. No new network or field data was tested.

## Serving costs

First traced load took 62.615 ms, median reload 19.191 ms and traced peak 3,429,222 bytes. Serial calls on a repeated snapshot took median 16.32, 163.07, 292.53, 792.65, 1409.14 and 3128.75 ms for 1, 10, 20, 50, 100 and 200 items. Larger runs exceed API batch limits and have only five samples. Single-call median component times in ms were extraction 4.687, preprocessing 7.374, model 3.281, postprocessing 0.038 and explanation 0.017. TestClient over 100 requests measured median 27.567, p95 36.447 and p99 76.865 ms. These local timings exclude network transit.
