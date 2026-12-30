# Interpretation

The service provides signed priority and delay differences, projected overlap and the model score. These are evidence for human review. They do not prove which feature caused a decision. The offline evidence includes teacher intervals, raw predictions and paired model ablations.

Retraining without resource information yielded .9183 validation balanced accuracy versus .9233 full. Removing competition edges yielded .9191, pair attributes .9218, priority .9229 and message passing .9132. The restriction ablation replaces effective with nominal capacity. The history ablation removes holding duration. Both yielded .9233 at initialization, where little such evidence exists. Removing resource nodes is approximated by disconnecting and zeroing their raw rows while preserving a placeholder for the pair head. Homogeneous SAGE achieved .9227. No causal claims follow from this comparison.

The selected model uses relation-specific convolutions and has no attention coefficients. No attention weights are used as explanations.
