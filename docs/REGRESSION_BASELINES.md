# Reference rules

Runtime rules use scheduled duration, canonical physical minimum, minimum plus pooled training mean or median residual, and minimum plus the class median. Arrival rules include a zero timetable delay, last observed delay, current departure delay plus known physical deviation, and the domain estimate max(0, entry + minimum - next due). The pooled and class residual adjustments are also propagated to arrival. The class dictionary and pooled statistics use only training labels.

All reported primary errors use the physical lower bound for both statistical and deterministic outputs. Raw values remain in the prediction Parquets. In particular the unadjusted timetable-only delay is zero. After physical adjustment this baseline recovers accumulated lateness. Validation selected the pooled median residual for both tasks (11 seconds). The class rule tied on the locked cohort. No MAPE was used.
