# Entry-independent graph observations

graph_learning/graph.py builds 22 columns. Train columns represent type, priority, delay, signed release age, observed holding duration, remaining legs, destination slack, position, direction, speed, length, availability of length, running and holding flags. Four capacity and demand slots are reserved for resources. The last four columns encode train class or resource kind.

Resource rows carry current speed, length, nominal and effective capacity, occupied count and projected request count. Missing train length has a separate mask. The seven pair attributes are projected starts relative to now, projected durations, signed overlap, opposing direction and headway. The reverse head swaps starts and durations. Train history is limited at initialization. Projection omits detailed future restriction effects, dwell changes and alternate platforms.

Phase 10 requires an actual entry event. The pre-release dataset has no matching observation. Availability and fallback flags remain false. No regression output was synthesized. The no-ETA result reuses the same model and provides no estimate of incremental ETA value.
