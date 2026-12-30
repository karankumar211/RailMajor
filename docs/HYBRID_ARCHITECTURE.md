# Hybrid recommendations, version hybrid-1

[API](HYBRID_API.md) | [Results](HYBRID_BENCHMARK.md) | [Reproduction](HYBRID_REPRODUCIBILITY.md)

The separate backend/hybrid package has no movement, acceptance or persistence endpoint.

```mermaid
flowchart TD
 A[Scenario + authoritative journal] --> B[Replay and snapshot verification]
 B --> C[Projected conflict detection]
 C --> D[Five conventional plans]
 C --> E[Optional GNN votes and PPO simulation]
 C --> F[Entry-time ETA evidence if supported]
 D --> G[Independent assessment]
 E --> G
 G --> H[Bounded CP-SAT with separate hints]
 H --> I[Fresh independent assessment]
 G --> J[Complete VALID schedules]
 I --> J
 J --> K[Deduplicate and rank by weighted delay]
 K --> L[Zero to three options for review]
 F --> L
```

## Generation

engine.check verifies scenario structure, fingerprint, replay, event count and remaining scope. Conflict detection uses the trusted policy's headways and junctions. Each provider receives the same immutable scenario, snapshot, complete event prefix and trusted validation policy. The horizon is the canonical end time. No rolling solver is implied.

Conventional plans use the existing dispatcher and its five policy definitions. The core CP-SAT run uses the strongest validated conventional hint, or a cold solve if no conventional plan qualifies. The Phase 8 Tight formulation retains the Phase 7 solver and extractor. A complete hint must populate every variable and reproduce the validated objective in a fixed-variable probe. Verification failure removes that attempted solver arm.

The graph service supplies calibrated, non-abstained pair votes. A private dispatcher subclass scores current ready route visits by net votes, preserves underway precedence and uses EDD tie-breaking. Its ordinary reservation checks remain intact. PPO must supply a genuine MaskedPPO candidate. Its internal EDD fallback is never counted as learned evidence. Missing providers are diagnostic outcomes. No model retraining or model upload occurs.

A bound but unfinished optional proposal with a deferred, held or in-progress journey can seed a new full solve. Partial hints impose no hard ordering. Invalid original plans cannot pass the gate. Missing or stale evidence is not repaired by changing the snapshot. Only a newly extracted and fully validated plan can qualify. The Phase 12 proposer normally withholds unfinished plans, so the partial repair path is exercised by a fixture.

## Assessment and ranking

Each complete candidate is reconstructed from its contract and independently assessed. The gate requires matching scenario identity, snapshot hash, version, policy fingerprint, horizon and roster, a VALID verdict, completed or already completed journeys, full objective coverage and zero unfinished trains. Solver arms must have a feasible native status and exact agreement between solver and validator costs. Invalid, indeterminate or failed attempts remain in the diagnostics.

For each candidate, minimize the sum of priority times nonnegative final arrival lateness across the original roster. Deduplication hashes train identity, selected route, sorted resource intervals and timed platform stops. Source metadata and solver statistics do not distinguish schedules. The stable tie order is EDD, static, FCFS, aging, most delayed, ordinary CP-SAT, GNN-assisted CP-SAT, PPO-assisted CP-SAT, raw GNN then raw PPO. The first three distinct schedules are shown. With no eligible plan the result is NO_FEASIBLE_RECOMMENDATION. Unsupported input is a separate outcome.

## Explanations

A deterministic ID binds the validator record, provider and timetable signature. Stop changes compare the plan with published stops. Affected train IDs link to projected conflict signatures through train membership. Remaining signatures compare kind, physical resource and train set. This coarse comparison cannot establish individual conflict resolution. The independent validator supplies the assessment.

The delay vector is derived from scheduled versus assessed final arrival. Throughput uses the validator's fixed horizon. An optional Phase 10 prediction is conditional on the EDD feature context at an actual entry event only. Neither forecasts nor their uncertainty bounds alter feasibility or ranking. No interval for an entire plan is inferred from a block forecast.
