# Research limitations

* The policy sees a partial 20-slot queue. It chooses the next leading request and cannot optimize a complete ordering directly. The EDD remainder affects results.
* The three short training runs differ in exposure to scenarios and stochastic policy trajectories. They do not establish PPO convergence. The ablation has a single training seed.
* One synthetic generator supplies repeated corridor templates. Locked family groups contain four scenarios each. Each robustness group has six. These are descriptive sensitivity checks.
* Hidden closures are revealed at Phase 9 event boundaries. To avoid hidden timing leakage in reservation probes this version declines stochastic runtime, release and dwell jitter. The parameter shift is an offline out-of-scope probe.
* Full-journey results apply to initialized scenarios. Fixed CP-SAT comparisons use independently validated feasible plans with a median relative bound gap of about 99.07%. No optimality guarantee follows.
* The best-of-five portfolio uses realized per-case results. It serves as a retrospective comparison. Its reported cost sums all five conventional runs.
* Class-level delay differences are descriptive. Matching or improving weighted delay would not by itself establish equitable treatment.
* The 20-slot ceiling limits scaling. The two-leg fixture sizes quantify computation only. No live deployment, safety certification or direct control is supported.
* Phase 11's 10.67% GNN scheduling deficit relative to EDD, teacher gaps, unavailable ETA contribution and unresolved sidecar history still stand. Phase 12 cannot retroactively establish when or why those sidecars appeared.
