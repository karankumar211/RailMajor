# Physical reconstruction

Recompute the canonical minimum from block length, train and track speeds and public overlapping restrictions. Speed in km/h and length in metres give ceil(3.6 times length divided by speed) seconds. Apply the greatest applicable weather factor once. Iterate through the published duration changes until stable. For runtime use this minimum directly. For delay propagate it to the next timetable time and clip at zero.

A residual estimator learns the simulated target minus this floor. Retain its raw reconstructed output and apply max(floor, raw) for the constrained prediction. No negative observed residuals were found. The selected forests needed zero corrections on the locked cases. Some other configurations did require correction, including 110 runtime predictions for depth-6 residual XGBoost. These adjustments are logged.

The physical formula alone explained 99.98245 percent of locked runtime variance under R-squared. In stochastic rows the simple midpoint of the known 0-30 s range gave 7.686 s MAE versus 7.845 s for the selected forest. The midpoint diagnostic assumes the regime is known. The selected model can exploit history to infer a regime but cannot reliably predict an independent next random draw.
