# CPU training record

The pilot used 128 decisions, eight complete episodes and 19.03 seconds (6.72 decisions per second including setup). The formal budget was two 256-step segments per run. Three independent weighted runs and one total-delay ablation yielded 2048 formal steps. No test result informed the budget or selection.

Each actor and critic uses two 64-unit tanh layers. Adam uses learning rate 0.0003. The rollout length is 128 decisions with 64-sample minibatches, four optimization epochs, entropy coefficient 0.01 and gamma 1. CPU training used one PyTorch thread. Each segment starts with fresh episodes and a deterministic shuffle seeded by training seed plus segment index. A completed segment saves policy and optimizer tensors, per-update losses, episode records, time and partial tail. The next segment reloads those tensors.

| Seed and reward | Finished episodes | Distinct completed scenarios | Runtime s | Mean training return | Validation mean weighted delay |
|---|---:|---:|---:|---:|---:|
| 12 weighted |34|28|46.08|-6.4813|562335.75|
| 112 weighted |33|27|61.76|-6.7576|631244.42|
| 212 weighted |34|25|54.33|-6.4762|620798.17|
| 12 total |34|28|15.03|-2.3883|excluded|

All 135 completed formal training episodes were valid. The union of the three weighted runs covered all 36 training scenarios. Partial tails do not increase those counts. Throughput varied with host load. The three weighted finalists each completed 12 validation cases. Ranking first maximized valid completions then minimized mean weighted delay and used the lower seed on ties. The selected seed was 12. The final update logged entropy 0.79909 nats, policy loss -0.001045, value loss 7.0672 and approximate KL 0.0000865.

The matched total-delay ablation cost 7980 additional weighted seconds on average. The 95% paired interval for improvement from priority weighting spans -9636 to 24309. One seed and a short run do not demonstrate convergence or a reliable benefit from weighting.
