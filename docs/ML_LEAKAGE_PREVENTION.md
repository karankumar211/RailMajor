# Leakage prevention

The model accepts only the 23 named features in feature_contract.json. Scenario identity, family, seed, episode and train identifiers, physical block ID, fingerprints, status, exposure flags, future actions, post-event usage and target columns are excluded. Sequence and infrastructure attributes may still identify repeated templates indirectly.

Entry joins use the immediately available block observation. Previous traversal residual and station delay update only when the matching arrival is seen. Known published timetables and restrictions are public. Surprise schedules are filtered by reveal time before computing the floor. before_surprise is an evaluation slice only. Both entry time and availability must match. The 48 locked rows entered before a future surprise are a small subset. They need not traverse the affected block.

All fitted transformations are trained on the training partition. Calibration and locked tables were integrity-checked before use and excluded from fitting, ranking, early stopping and feature selection. Model choices were sealed before locked scoring. Tests inject forbidden columns, late timestamps and a future incident, and compare offline and online feature construction. No identity ablation is used.
