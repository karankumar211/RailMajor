# Local model registry

The model_registry.json digest is pinned in graph_learning/trust.py after local inspection. Registry metadata includes the selected fit, split digests, temperature, schema, limits and evaluation. The service verifies the registry and checkpoint bytes at first activation, then loads the CPU state dictionary using weights_only=True. The normalization buffers are embedded in the signed-off digest scope. The separate preprocessing copy and calibration report are for audit. No network model loading or file uploads exist.

The 168819-byte checkpoint is cached in process. To rotate it, verify the proposed files offline, review scope and selection, change the trusted digest and restart. Revert the bundle and pin together for rollback. Failed verification at load leads to EDD fallback. The checksum manifest requires an independently trusted copy. A local attacker able to replace Python source can change these pins.
