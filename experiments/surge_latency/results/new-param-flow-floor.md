# surge latency study: base, flow-floor-2, flow-floor-3

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | flow-floor-2 | flow-floor-3 |
|---|---|---|---|
| standing, 4 h history: delay | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] |
| standing, 0 min history: delay | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] |
| flow only 4x/15 min, 4 h: delay | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] |
| flow only 3x step: delay | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] |
| flow only 3x step: miss | 7/20 | 7/20 | 7/20 |
| plateau with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: first-fire RI spread | 0.64 (20) | 0.64 (20) | 0.64 (20) |
| venue-persist-plateau: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) |
| venue-persist-plateau-hist0: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) |
| venue-surge-ramp4: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) |
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 4 | 0 |
| false fires: all scenarios | 8 | 4 | 0 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| flow-floor-2 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| flow-floor-3 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| base | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| flow-floor-2 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| flow-floor-3 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| flow-floor-2 | venue-standing-j1j2-steady-low-p10 | 20 | 4 | - | - | 0.20 | - | 1.38 (4) | 2424 (j1_j2 2422) / 104 (j1_j2 79) / 907 (j1_j2 907) / 4 (j1_j2 4) of 33740 |
| flow-floor-3 | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 6195 (j1_j2 4781) / 24 (j1_hallB 13) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| base | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| flow-floor-2 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 2424 (j1_j2 2422) / 104 (j1_j2 79) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| flow-floor-3 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 6195 (j1_j2 4781) / 24 (j1_hallB 13) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| base | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| flow-floor-2 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 2424 (j1_j2 2422) / 104 (j1_j2 79) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| flow-floor-3 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 6195 (j1_j2 4781) / 24 (j1_hallB 13) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| flow-floor-2 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| flow-floor-3 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| base | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| flow-floor-2 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| flow-floor-3 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| base | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| base | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-2 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-2 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| flow-floor-2 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| flow-floor-2 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| flow-floor-3 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| flow-floor-3 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
