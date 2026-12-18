# surge latency study: base, surge-confirm-r

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | surge-confirm-r |
|---|---|---|
| standing, 4 h history: delay | 12.2 [10.5-14.0] | 13.0 [11.5-14.5] |
| standing, 15 min history: delay | 12.0 [10.5-13.5] | 12.8 [10.5-14.0] |
| standing, 0 min history: delay | 11.8 [10.5-15.0] | 12.2 [11.0-15.5] |
| standing, onset 5 min after a cold start: delay | 6.5 [6.0-7.0] | 6.5 [6.0-7.0] |
| flow only 4x/15 min, 4 h: delay | 13.8 [11.5-17.0] | 14.0 [11.5-17.0] |
| flow only 4x/15 min, 15 min history: delay | 16.0 [14.0-17.5] | 16.0 [14.0-17.5] |
| flow only 4x/15 min, 15 min history: miss | 10/20 | 10/20 |
| flow only 4x/15 min, 0 min history: delay | 15.5 [12.0-16.0] | 15.5 [12.0-16.0] |
| flow only 4x/15 min, 0 min history: miss | 13/20 | 13/20 |
| flow only 3x step: delay | 6.0 [5.5-7.5] | 6.5 [6.0-8.0] |
| flow only 3x step: miss | 7/20 | 7/20 |
| standing, 2x/15 min: miss | 20/20 | 20/20 |
| standing, 4x/45 min: miss | 20/20 | 20/20 |
| waves with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: first-fire RI spread | 0.64 (20) | 0.73 (20) |
| venue-persist-plateau: gain over base per seed | median 0.0, min 0.0 (20) | median -0.5, min -1.5 (20) |
| venue-persist-plateau-hist15: gain over base per seed | median 0.0, min 0.0 (20) | median -0.5, min -1.0 (20) |
| venue-persist-plateau-hist0: gain over base per seed | median 0.0, min 0.0 (20) | median -0.5, min -1.5 (20) |
| venue-surge-ramp4: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min -0.5 (20) |
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 5 |
| false fires: all scenarios | 8 | 5 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-k1-per-report | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.70 | 60.0 / 60.0 | 0.64 (20) | - |
| surge-confirm-r | venue-persist-k1-per-report | 20 | 0 | 13.0 [11.5-14.5] | 0/20 | 1.85 | 60.0 / 60.0 | 0.73 (20) | - |
| base | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| surge-confirm-r | venue-persist-plateau | 20 | 0 | 13.0 [11.5-14.5] | 0/20 | 1.70 | 60.0 / 60.0 | 0.73 (20) | - |
| base | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| surge-confirm-r | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| base | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| surge-confirm-r | venue-persist-plateau-hist0 | 20 | 0 | 12.2 [11.0-15.5] | 0/20 | 1.00 | - | 0.67 (20) | - |
| base | venue-persist-plateau-hist15 | 20 | 0 | 12.0 [10.5-13.5] | 0/20 | 1.00 | - | 0.70 (20) | - |
| surge-confirm-r | venue-persist-plateau-hist15 | 20 | 0 | 12.8 [10.5-14.0] | 0/20 | 1.00 | - | 0.61 (20) | - |
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| surge-confirm-r | venue-standing-j1j2-steady-low-p10 | 20 | 5 | - | - | 0.25 | 60.0 / 60.0 | 1.11 (4) | 0 (in_j1 0) / 149 (j1_j2 137) / 902 (j1_j2 902) / 5 (j1_j2 5) of 33740 |
| base | venue-standing-steady-flow | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 746 (j1_hallA 746) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-standing-steady-flow | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 746 (j1_hallA 746) / 0 (in_j1 0) of 33740 |
| base | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 149 (j1_j2 137) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| base | venue-steady-bursts | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-steady-bursts | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-steady-bursts-hist15 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 8 (j1_j2 4) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-steady-bursts-hist15 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 3 (j1_j2 3) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-steady-cold | 20 | 0 | - | - | 0.00 | - | - | 142 (j1_j2 22) / 798 (j1_j2 152) / 0 (in_j1 0) / 0 (in_j1 0) of 33600 |
| surge-confirm-r | venue-steady-cold | 20 | 0 | - | - | 0.00 | - | - | 422 (j1_j2 62) / 445 (j1_j2 92) / 0 (in_j1 0) / 0 (in_j1 0) of 33600 |
| base | venue-steady-dip | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 38 (j1_hallA 19) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-steady-dip | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 36 (j1_hallA 18) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 149 (j1_j2 137) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-steady-noise | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-steady-noise | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| surge-confirm-r | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| base | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| surge-confirm-r | venue-surge-ramp4 | 20 | 0 | 14.0 [11.5-17.0] | 0/20 | 1.00 | - | 0.93 (20) | - |
| base | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| surge-confirm-r | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| base | venue-surge-ramp4-hist15 | 20 | 0 | 16.0 [14.0-17.5] | 10/20 | 0.50 | - | 1.22 (10) | - |
| surge-confirm-r | venue-surge-ramp4-hist15 | 20 | 0 | 16.0 [14.0-17.5] | 10/20 | 0.50 | - | 1.22 (10) | - |
| base | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| surge-confirm-r | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| base | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| surge-confirm-r | venue-surge-step3 | 20 | 0 | 6.5 [6.0-8.0] | 7/20 | 0.65 | - | 0.93 (13) | - |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| base | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| base | venue-surge-ramp4-hist15 | 20 | 16.0 | 10/20 | 12.5 | 4.2 | 16.0 (8 never) | 12.5 | stagnation 10 | delta 10 | 3.0 | not established 8, never together 2 | 0.00 |
| base | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| base | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-hist15 | 20 | 12.0 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| base | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| base | venue-persist-k1-per-report | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-surge-ramp4 | 20 | 14.0 | 0/20 | 13.0 | 4.0 | 13.2 | 13.0 | stagnation 13, same cycle 4, surge 3 | delta 20 | 2.0 | - | 0.00 |
| surge-confirm-r | venue-surge-step3 | 20 | 6.5 | 7/20 | 7.0 | 0.5 | 6.0 (3 never) | 7.0 | surge 10, stagnation 3 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| surge-confirm-r | venue-surge-ramp4-hist15 | 20 | 16.0 | 10/20 | 12.5 | 4.2 | 16.0 (8 never) | 13.0 | stagnation 10 | delta 10 | 3.0 | not established 8, never together 2 | 0.00 |
| surge-confirm-r | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 13.0 | 4.0 | 15.5 (13 never) | 13.0 | stagnation 5, surge 1, same cycle 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| surge-confirm-r | venue-persist-plateau | 20 | 13.0 | 0/20 | 12.2 | 1.5 | 6.5 | 12.2 | surge 19, same cycle 1 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-persist-plateau-hist15 | 20 | 12.8 | 0/20 | 12.5 | 1.5 | 6.5 | 12.5 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-persist-plateau-hist0 | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 18, stagnation 2 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.2 | 1.5 | 6.5 | 2.8 | stagnation 17, same cycle 2, surge 1 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| surge-confirm-r | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| surge-confirm-r | venue-persist-k1-per-report | 20 | 13.0 | 0/20 | 12.2 | 1.5 | 6.5 | 12.2 | surge 19, same cycle 1 | delta 20 | 0.0 | - | 0.00 |
