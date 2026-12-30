# Phase 12 architecture

[Study findings](RL_BENCHMARK.md) | [Procedure](RL_REPRODUCIBILITY.md) | [Boundaries](RL_LIMITATIONS.md)

![Simulation and inference architecture](../backend/experiments/phase12/charts/01.png)

The isolated railway_rl package pauses the Phase 9 online SimPy process at ready-request ordering. A worker owns each simulation. Its queues supply a Gymnasium observation and receive one masked slot. The agent never writes a twin event. Only the existing simulator can commit reservations and emit movements in the private episode. The registered proposer rechecks a complete candidate with the independent validator.

The trainer uses sb3-contrib MaskablePPO with separate actor and critic MLPs. No graph encoder participates. Phase 11 achieved 92.92% teacher imitation but its assisted ranking incurred 10.67% more weighted delay than EDD. The earlier feasibility gaps, restricted scope, missing ETA ablation and historical sidecar uncertainty remain documented in [Phase 11](GNN_BENCHMARK.md) and [verification](VERIFICATION.md).

The API is separate from production routing. The experiment does not connect PPO to CP-SAT or external control systems. CP-SAT runs only as a comparison arm.
