# Phase 8 research summary

In 600 paired synthetic corridor scenarios, the strengthened single-worker model returned 600 independently valid feasible schedules when initialized from the best of five validated dispatch policies. The same short search without hints returned 600 UNKNOWN outcomes. Conventional fallback covered all 600 cold failures at mean system time 1.942 seconds. No primary fallback was needed. The portfolio took 1.426 seconds on average and the strengthened system took 2.069 seconds.

The primary schedule improved on EDD by 3.657 percent and Static Priority by 3.356 percent in mean paired weighted destination delay. Much of that advantage came from conventional policy selection. Against the retrospective portfolio the incremental change was 0.126 percent (95 percent paired bootstrap interval 0.098 to 0.156). There were 112 improvements and 488 ties. The median change was zero. Gains occurred only in opposing and congestion cases. All six predefined directional tests passed Holm adjustment under the study assumptions.

Mean total unweighted delay increased by 281 seconds per roster against the portfolio. Passenger-class mean delay increased about 483 seconds per train. Passenger delays over four hours increased from 291 to 383 of 2400. Freight delays over four hours fell from 2000 to 1930 but remained frequent. Rajdhani mean delay was unchanged. The weighted objective can move delay between classes.

The independent relaxation reduced the mean reported relative gap from 95.07 percent using native evidence alone to 65.36 percent with combined evidence. The matched reference native gap was 95.02 percent. No primary optimum was proved. On 60 matched cases the mean cost fell by 27102 weighted seconds from 0.5 to 10 seconds while 31 trajectories stayed flat. Longer wall budgets have a substantial computational cost.

These are bounded plans on related synthetic inputs. The study supplies no evidence about live performance, railway safety certification or learning. See [detailed results](OPTIMIZATION_BENCHMARK_RESULTS.md) and [limitations](RESEARCH_LIMITATIONS.md).
