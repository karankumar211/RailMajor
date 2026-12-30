# Delay accounting

Let D_i be scheduled final arrival, A_i the actual final arrival once observed, w_i the canonical priority and t the current simulation time. Define b_i(t) as A_i after arrival and t while unresolved. The nonnegative accrued delay is

$$C(t)=\sum_i w_i\max(0,b_i(t)-D_i).$$

The initial accumulator is zero. At decision k the environment returns

$$r_k=-\frac{C(t_{k+1})-C(t_k)}{100000}.$$

The first reward includes any cost accumulated before the first decision. With gamma equal to one the complete return telescopes to minus the independently validated weighted delay divided by 100000. The runtime checks compare the full roster, simulator metric and validator objective. For the ablation replace all priority weights in the training reward with one. Both variants are evaluated on the original weighted metric.

For any invalid or incomplete terminal outcome add H times (1 plus the sum of all original priorities) to the terminal cost before differencing. H is the scenario horizon. This exceeds the maximum complete within-horizon weighted delay and prevents roster shrinkage from reducing the terminal penalty. The full unfinished roster, status and reason remain visible. A segment boundary is a training cutoff. Its partial rollout is recorded as segment_tail and never counted as completed or used as a successful schedule.

The value loss and policy-gradient loss come from the SB3 rollout updates. Discounting is disabled. Generalized advantage estimation uses lambda 0.95. A negative training return is expected.
