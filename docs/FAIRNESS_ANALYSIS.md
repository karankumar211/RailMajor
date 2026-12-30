# Delay and explicit holding

Thresholds fixed in the manifest are strictly above one and four hours. Values are seconds per train. Waiting uses recorded hold intervals clipped to the future window. It excludes unrecorded off-network release waiting. Finite long delays are not proof of starvation. The complete class tables for all policies are in fairness_summary.csv.

| Arm | Class | Metric | N | Mean | Median | P90 | P95 | Max | >1h | >4h |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EDD | Express | delay | 4800 | 12696 | 13460 | 18564 | 19615 | 28821 | 4477 | 1918 |
| EDD | Express | holding | 4800 | 7769.6 | 8400 | 12577 | 13227 | 21579 | 3654 | 196 |
| EDD | Freight | delay | 2400 | 17751 | 19958 | 26321 | 27746 | 32776 | 2020 | 2020 |
| EDD | Freight | holding | 2400 | 14379 | 18942 | 20848 | 22407 | 26810 | 2020 | 1764 |
| EDD | Passenger | delay | 2400 | 5996.6 | 68.5 | 14336 | 17595 | 21084 | 1123 | 235 |
| EDD | Passenger | holding | 2400 | 1255.7 | 0 | 2837 | 2837 | 5468 | 22 | 0 |
| EDD | Rajdhani | delay | 2400 | 6349.7 | 6664 | 12549 | 12567 | 25634 | 1523 | 88 |
| EDD | Rajdhani | holding | 2400 | 4635.2 | 3478 | 9960 | 9979 | 11508 | 1178 | 0 |
| Portfolio | Express | delay | 4800 | 12226 | 12918 | 18363 | 19615 | 28673 | 4426 | 1846 |
| Portfolio | Express | holding | 4800 | 6838.6 | 6296 | 11325 | 12577 | 23608 | 3247 | 138 |
| Portfolio | Freight | delay | 2400 | 17723 | 19958 | 26291 | 27746 | 32776 | 2020 | 2000 |
| Portfolio | Freight | holding | 2400 | 14183 | 16553 | 20846 | 21448 | 26810 | 2020 | 1774 |
| Portfolio | Passenger | delay | 2400 | 6212.2 | 2950.5 | 16875 | 17593 | 22710 | 1185 | 291 |
| Portfolio | Passenger | holding | 2400 | 2567 | 0 | 10776 | 12926 | 21190 | 293 | 83 |
| Portfolio | Rajdhani | delay | 2400 | 5905.3 | 4630 | 12543 | 12559 | 22356 | 1436 | 26 |
| Portfolio | Rajdhani | holding | 2400 | 4395.9 | 3440 | 9960 | 9979 | 17448 | 1123 | 2 |
| BEST | Express | delay | 4800 | 12058 | 12578 | 18363 | 19615 | 28673 | 4425 | 1754 |
| BEST | Express | holding | 4800 | 6851.4 | 6296 | 11325 | 12577 | 23608 | 3247 | 138 |
| BEST | Freight | delay | 2400 | 17645 | 19958 | 25847 | 27914 | 32776 | 2020 | 1930 |
| BEST | Freight | holding | 2400 | 13938 | 16564 | 20846 | 21398 | 26810 | 2003 | 1685 |
| BEST | Passenger | delay | 2400 | 6695.2 | 2950.5 | 17579 | 18747 | 22710 | 1186 | 383 |
| BEST | Passenger | holding | 2400 | 2567 | 0 | 10776 | 12926 | 21190 | 293 | 83 |
| BEST | Rajdhani | delay | 2400 | 5905.3 | 4630 | 12543 | 12559 | 22356 | 1436 | 26 |
| BEST | Rajdhani | holding | 2400 | 4395.9 | 3440 | 9960 | 9979 | 17448 | 1123 | 2 |

Relative to the matched portfolio, Passenger mean delay rose by 483 s while Express and Freight fell by approximately 168 and 78 s. Rajdhani was unchanged. Passenger delays above four hours rose by 92, even though Freight still had the largest absolute burden. Mean total roster delay rose by 281 s. See [research summary](PHASE8_RESEARCH_SUMMARY.md).
