# Simulator CPU profile

See backend/experiments/phase10/profile.py and simulator_profile.json. The dense 20-train case took 0.29 s. With 50 trains the sparse case took 0.16 s and the contended case 3.75 s. The interaction between contention and workload makes extrapolation from train count alone unreliable.

On the latter case reservation consumed 2.596 s including 2.214 s in calendar checks. Digest work took 0.405 s, tables 0.171, event emission 0.108, reducer 0.062 and monitor verification 0.020. Cumulative timings overlap. Profiling adds overhead.

First benchmark interval indexes per resource, then reuse eligibility for unchanged resources. Investigate incremental hashing only with identical replay hashes. Require identical event ordering, occupancy, monitor verdict and terminal state on fixed seeds before accepting changes. Phase 10 leaves the simulator unchanged.
