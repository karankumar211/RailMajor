# Interpreting model evidence

Three seeded permutation repetitions use the first 12 validation scenarios. explainability_results.json reports whole-predictor permutation importance, standard deviations, standardized residual linear coefficients, encoded forest impurity importance and elapsed time. Permuting the physical minimum also corrupts the deterministic reconstruction. Its large whole-predictor effect should not be interpreted as learned predictive skill.

diagnostics.json isolates the learned residual component using the same subset. Previous observed block deviation was the strongest association, increasing MAE about 2.714 s under permutation. Prior arrival delay increased it by 0.463 s and route index by 0.423 s. Associations with template and policy are plausible. Removing history increased validation MAE to 8.706 s. Removing policy alone gave 6.746 s. These are not causal effects.

Local evidence reports the verified physical floor, estimated increment and reference increment in seconds. These sum directly to the constrained point and baseline. No feature-specific causal explanation is synthesized. SHAP was unnecessary for this bounded comparison.
