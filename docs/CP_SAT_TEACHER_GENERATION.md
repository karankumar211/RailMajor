# Teacher protocol

experiments/phase11/teacher.py uses the approved Phase 8 Tight model with the Phase 7 solver and extraction path. A portfolio of five validated policies supplies the best available hint. Full horizon 86400 s, weighted delay, one solver worker, seed 42, 2 wall seconds and 0.01 deterministic seconds. No rolling solve is used. A hint can dominate these short searches.

Only native FEASIBLE or OPTIMAL extraction with VALID independent assessment, complete coverage, bound snapshot, policy and matching objective supplies labels. No fallback schedule supplies labels. Each compressed seed record stores a graph, metadata and interval evidence. The formal JSONL retains all attempts, including reasons where applicable.

The 12 pilot cases yielded 1882 pairs, 849 positive, 910 nodes, 7532 edges, 69768 compressed bytes and 8.36 cumulative seconds. Five pilot training epochs took 0.148 s. Eighteen simulator prefix observations use the Phase 9 replay extension. External surprise observations are unsupported by the teacher and have no labels.
