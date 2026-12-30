# Probability calibration and abstention

A positive scalar temperature minimizes log loss on 42 calibration graphs. The typed model fitted 0.919529. At locked evaluation the ten-bin expected calibration error fell from .04866 to .04791. Brier score rose from .06746 to .06765 and log loss from .20808 to .20842. Calibration did not improve every score.

The frozen 0.60 confidence threshold alone retains 89.73% of pairs at 93.73% accuracy. The service applies a stronger cycle rule. It builds a directed train graph across blocks, identifies strongly connected components and withholds learned preferences touching those nodes. There were 69 cyclic graphs out of 78, with up to four trains in one component. Opposite preferences on different blocks can be legitimate.

Of 12241 pairs, 2274 met the cycle rule and 748 more were uncertain. The other 9219 used the model. The combined result with EDD fallback reached 91.54% teacher agreement. This rule does not guarantee an acyclic schedule. Raw scores remain available. No precedence is mandatory.
