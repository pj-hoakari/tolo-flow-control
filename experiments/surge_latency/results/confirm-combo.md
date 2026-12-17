# surge latency study: base, residual-floor-resolution, surge-confirm-r, surge-confirm-r+residual-floor-resolution

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | residual-floor-resolution | surge-confirm-r | surge-confirm-r+residual-floor-resolution |
|---|---|---|---|---|
| standing, 4 h history: delay | 12.2 [10.5-14.0] | 15.0 [12.5-17.5] | 13.0 [11.5-14.5] | 16.0 [13.5-17.5] |
| standing, 0 min history: delay | 11.8 [10.5-15.0] | 14.5 [13.0-16.0] | 12.2 [11.0-15.5] | 15.2 [13.5-16.5] |
| flow only 4x/15 min, 4 h: delay | 13.8 [11.5-17.0] | 15.2 [13.5-17.5] | 14.0 [11.5-17.0] | 15.5 [13.5-17.5] |
| flow only 3x step: delay | 6.0 [5.5-7.5] | 8.0 [6.0-8.0] | 6.5 [6.0-8.0] | 8.0 [6.5-8.0] |
| flow only 3x step: miss | 7/20 | 17/20 | 7/20 | 17/20 |
| plateau with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: first-fire RI spread | 0.64 (20) | 0.73 (20) | 0.73 (20) | 0.82 (19) |
| venue-persist-plateau: gain over base per seed | median 0.0, min 0.0 (20) | median -2.5, min -5.5 (20) | median -0.5, min -1.5 (20) | median -3.5, min -5.5 (19) |
| venue-persist-plateau-hist0: gain over base per seed | median 0.0, min 0.0 (20) | median -3.0, min -6.0 (17) | median -0.5, min -1.5 (20) | median -3.0, min -6.0 (16) |
| venue-surge-ramp4: gain over base per seed | median 0.0, min 0.0 (20) | median -1.0, min -6.5 (14) | median 0.0, min -0.5 (20) | median -1.5, min -6.5 (14) |
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 2 | 5 | 1 |
| false fires: all scenarios | 8 | 2 | 5 | 1 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| residual-floor-resolution | venue-persist-plateau | 20 | 0 | 15.0 [12.5-17.5] | 0/20 | 1.30 | 60.0 / 60.0 | 0.73 (20) | - |
| surge-confirm-r | venue-persist-plateau | 20 | 0 | 13.0 [11.5-14.5] | 0/20 | 1.70 | 60.0 / 60.0 | 0.73 (20) | - |
| surge-confirm-r+residual-floor-resolution | venue-persist-plateau | 20 | 0 | 16.0 [13.5-17.5] | 1/20 | 1.20 | 60.0 / 60.0 | 0.82 (19) | - |
| base | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| residual-floor-resolution | venue-persist-plateau-hist0 | 20 | 0 | 14.5 [13.0-16.0] | 3/20 | 0.85 | - | 0.48 (17) | - |
| surge-confirm-r | venue-persist-plateau-hist0 | 20 | 0 | 12.2 [11.0-15.5] | 0/20 | 1.00 | - | 0.67 (20) | - |
| surge-confirm-r+residual-floor-resolution | venue-persist-plateau-hist0 | 20 | 0 | 15.2 [13.5-16.5] | 4/20 | 0.80 | - | 0.81 (16) | - |
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| residual-floor-resolution | venue-standing-j1j2-steady-low-p10 | 20 | 2 | - | - | 0.10 | - | 0.00 (2) | 0 (in_j1 0) / 3 (j1_j2 3) / 927 (j1_j2 927) / 2 (j1_j2 2) of 33740 |
| surge-confirm-r | venue-standing-j1j2-steady-low-p10 | 20 | 5 | - | - | 0.25 | 60.0 / 60.0 | 1.11 (4) | 0 (in_j1 0) / 149 (j1_j2 137) / 902 (j1_j2 902) / 5 (j1_j2 5) of 33740 |
| surge-confirm-r+residual-floor-resolution | venue-standing-j1j2-steady-low-p10 | 20 | 1 | - | - | 0.05 | - | - | 0 (in_j1 0) / 1 (j1_j2 1) / 931 (j1_j2 931) / 1 (j1_j2 1) of 33740 |
| base | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 3 (j1_j2 3) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 149 (j1_j2 137) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| surge-confirm-r+residual-floor-resolution | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 1 (j1_j2 1) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| base | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 3 (j1_j2 3) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 149 (j1_j2 137) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| surge-confirm-r+residual-floor-resolution | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 1 (j1_j2 1) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| residual-floor-resolution | venue-surge-ramp4 | 20 | 0 | 15.2 [13.5-17.5] | 6/20 | 0.70 | - | 0.97 (14) | - |
| surge-confirm-r | venue-surge-ramp4 | 20 | 0 | 14.0 [11.5-17.0] | 0/20 | 1.00 | - | 0.93 (20) | - |
| surge-confirm-r+residual-floor-resolution | venue-surge-ramp4 | 20 | 0 | 15.5 [13.5-17.5] | 6/20 | 0.70 | - | 0.93 (14) | - |
| base | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| residual-floor-resolution | venue-surge-step3 | 20 | 0 | 8.0 [6.0-8.0] | 17/20 | 0.15 | - | 0.86 (3) | - |
| surge-confirm-r | venue-surge-step3 | 20 | 0 | 6.5 [6.0-8.0] | 7/20 | 0.65 | - | 0.93 (13) | - |
| surge-confirm-r+residual-floor-resolution | venue-surge-step3 | 20 | 0 | 8.0 [6.5-8.0] | 17/20 | 0.15 | - | 0.88 (3) | - |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| base | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| base | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| residual-floor-resolution | venue-persist-plateau | 20 | 15.0 | 0/20 | 15.0 | 1.5 | 6.5 | 15.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| residual-floor-resolution | venue-persist-plateau-hist0 | 20 | 14.5 | 3/20 | 14.5 (1 never) | 1.5 | 6.5 | 14.5 (1 never) | surge 16, stagnation 1 | delta 17 | 0.0 | never together 2, no surge 1 | 0.00 |
| residual-floor-resolution | venue-surge-ramp4 | 20 | 15.2 | 6/20 | 15.0 (2 never) | 4.0 | 13.2 | 15.0 (2 never) | surge 10, stagnation 2, same cycle 2 | delta 14 | 2.0 | never together 4, no surge 2 | 0.00 |
| residual-floor-resolution | venue-surge-step3 | 20 | 8.0 | 17/20 | 10.0 (13 never) | 0.5 | 6.0 (3 never) | 10.0 (13 never) | surge 2, same cycle 1 | delta 3 | 0.0 | no surge 13, never together 4 | 0.00 |
| surge-confirm-r | venue-persist-plateau | 20 | 13.0 | 0/20 | 12.2 | 1.5 | 6.5 | 12.2 | surge 19, same cycle 1 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-persist-plateau-hist0 | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 18, stagnation 2 | delta 20 | 0.0 | - | 0.00 |
| surge-confirm-r | venue-surge-ramp4 | 20 | 14.0 | 0/20 | 13.0 | 4.0 | 13.2 | 13.0 | stagnation 13, same cycle 4, surge 3 | delta 20 | 2.0 | - | 0.00 |
| surge-confirm-r | venue-surge-step3 | 20 | 6.5 | 7/20 | 7.0 | 0.5 | 6.0 (3 never) | 7.0 | surge 10, stagnation 3 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| surge-confirm-r+residual-floor-resolution | venue-persist-plateau | 20 | 16.0 | 1/20 | 15.5 (1 never) | 1.5 | 6.5 | 15.5 (1 never) | surge 17, stagnation 2 | delta 19 | 0.0 | no surge 1 | 0.00 |
| surge-confirm-r+residual-floor-resolution | venue-persist-plateau-hist0 | 20 | 15.2 | 4/20 | 15.5 (1 never) | 1.5 | 6.5 | 15.2 (2 never) | surge 15, stagnation 1 | delta 16 | 0.0 | never together 3, no surge 1 | 0.00 |
| surge-confirm-r+residual-floor-resolution | venue-surge-ramp4 | 20 | 15.5 | 6/20 | 15.5 (2 never) | 4.0 | 13.2 | 15.5 (2 never) | surge 11, stagnation 2, same cycle 1 | delta 14 | 2.0 | never together 4, no surge 2 | 0.00 |
| surge-confirm-r+residual-floor-resolution | venue-surge-step3 | 20 | 8.0 | 17/20 | 9.0 (14 never) | 0.5 | 6.0 (3 never) | 9.0 (14 never) | surge 3 | delta 3 | 0.0 | no surge 14, never together 3 | 0.00 |
