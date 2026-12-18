# surge latency study: base, residual-floor-resolution, residual-floor-resolution-1.25se, residual-floor-resolution-1.5se, residual-floor-resolution-2se

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | residual-floor-resolution | residual-floor-resolution-1.25se | residual-floor-resolution-1.5se | residual-floor-resolution-2se |
|---|---|---|---|---|---|
| standing, 4 h history: delay | 12.2 [10.5-14.0] | 15.0 [12.5-17.5] | 15.5 [13.5-18.5] | 15.8 [14.0-16.5] | 18.0 [14.0-18.0] |
| standing, 15 min history: delay | 12.0 [10.5-13.5] | 15.0 [13.5-16.5] | 15.0 [14.0-17.5] | 16.0 [14.0-17.5] | 17.2 [17.0-17.5] |
| standing, 0 min history: delay | 11.8 [10.5-15.0] | 14.5 [13.0-16.0] | 15.2 [13.5-17.0] | 16.2 [14.5-17.0] | 17.5 [15.5-18.0] |
| standing, onset 5 min after a cold start: delay | 6.5 [6.0-7.0] | 6.5 [6.0-8.5] | 7.0 [6.0-7.5] | 7.0 [6.0-9.5] | 8.5 [6.5-10.0] |
| flow only 4x/15 min, 4 h: delay | 13.8 [11.5-17.0] | 15.2 [13.5-17.5] | 15.5 [14.0-16.5] | 17.0 [14.5-17.5] | 17.0 [16.0-17.0] |
| flow only 4x/15 min, 15 min history: delay | 16.0 [14.0-17.5] | 16.2 [14.0-17.5] | 16.5 [14.5-17.5] | 16.5 [16.0-17.5] | 17.5 [17.5-17.5] |
| flow only 4x/15 min, 15 min history: miss | 10/20 | 10/20 | 11/20 | 13/20 | 16/20 |
| flow only 4x/15 min, 0 min history: delay | 15.5 [12.0-16.0] | 15.5 [14.5-16.0] | 15.5 [15.0-16.0] | 16.0 [16.0-16.0] | - |
| flow only 4x/15 min, 0 min history: miss | 13/20 | 14/20 | 14/20 | 17/20 | 20/20 |
| flow only 3x step: delay | 6.0 [5.5-7.5] | 8.0 [6.0-8.0] | 8.5 [6.5-8.5] | 9.0 [7.0-9.0] | - |
| flow only 3x step: miss | 7/20 | 17/20 | 17/20 | 17/20 | 20/20 |
| standing, 2x/15 min: miss | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| standing, 4x/45 min: miss | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| waves with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: first-fire RI spread | 0.64 (20) | 0.73 (20) | 0.65 (17) | 0.95 (14) | 0.78 (7) |
| venue-persist-plateau: gain over base per seed | median 0.0, min 0.0 (20) | median -2.5, min -5.5 (20) | median -3.0, min -6.0 (17) | median -3.5, min -6.0 (14) | median -5.0, min -7.5 (7) |
| venue-persist-plateau-hist15: gain over base per seed | median 0.0, min 0.0 (20) | median -3.0, min -4.0 (17) | median -3.5, min -5.5 (14) | median -4.0, min -7.0 (13) | median -5.0, min -6.0 (4) |
| venue-persist-plateau-hist0: gain over base per seed | median 0.0, min 0.0 (20) | median -3.0, min -6.0 (17) | median -3.5, min -6.0 (16) | median -4.5, min -7.0 (12) | median -5.5, min -7.0 (7) |
| venue-surge-ramp4: gain over base per seed | median 0.0, min 0.0 (20) | median -1.0, min -6.5 (14) | median -2.0, min -4.5 (12) | median -2.8, min -6.5 (10) | median -4.0, min -4.5 (3) |
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 2 | 0 | 0 | 0 |
| false fires: all scenarios | 8 | 2 | 0 | 0 | 0 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-k1-per-report | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.70 | 60.0 / 60.0 | 0.64 (20) | - |
| residual-floor-resolution | venue-persist-k1-per-report | 20 | 0 | 15.0 [12.5-17.5] | 0/20 | 1.55 | 60.0 / 60.0 | 0.73 (20) | - |
| residual-floor-resolution-1.25se | venue-persist-k1-per-report | 20 | 0 | 15.5 [13.5-18.5] | 3/20 | 1.35 | 60.0 / 60.0 | 0.65 (17) | - |
| residual-floor-resolution-1.5se | venue-persist-k1-per-report | 20 | 0 | 15.8 [14.0-16.5] | 6/20 | 1.05 | 60.0 / 60.0 | 0.95 (14) | - |
| residual-floor-resolution-2se | venue-persist-k1-per-report | 20 | 0 | 18.0 [14.0-18.0] | 13/20 | 0.50 | 60.0 / 60.0 | 0.78 (7) | - |
| base | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| residual-floor-resolution | venue-persist-plateau | 20 | 0 | 15.0 [12.5-17.5] | 0/20 | 1.30 | 60.0 / 60.0 | 0.73 (20) | - |
| residual-floor-resolution-1.25se | venue-persist-plateau | 20 | 0 | 15.5 [13.5-18.5] | 3/20 | 1.15 | 60.0 / 60.0 | 0.65 (17) | - |
| residual-floor-resolution-1.5se | venue-persist-plateau | 20 | 0 | 15.8 [14.0-16.5] | 6/20 | 0.85 | 60.0 / 60.0 | 0.95 (14) | - |
| residual-floor-resolution-2se | venue-persist-plateau | 20 | 0 | 18.0 [14.0-18.0] | 13/20 | 0.40 | 60.0 / 60.0 | 0.78 (7) | - |
| base | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| residual-floor-resolution | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-8.5] | 1/20 | 0.95 | - | 0.54 (19) | - |
| residual-floor-resolution-1.25se | venue-persist-plateau-cold5 | 20 | 0 | 7.0 [6.0-7.5] | 3/20 | 0.85 | - | 0.53 (17) | - |
| residual-floor-resolution-1.5se | venue-persist-plateau-cold5 | 20 | 0 | 7.0 [6.0-9.5] | 4/20 | 0.80 | - | 0.48 (16) | - |
| residual-floor-resolution-2se | venue-persist-plateau-cold5 | 20 | 0 | 8.5 [6.5-10.0] | 7/20 | 0.65 | - | 0.49 (13) | - |
| base | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| residual-floor-resolution | venue-persist-plateau-hist0 | 20 | 0 | 14.5 [13.0-16.0] | 3/20 | 0.85 | - | 0.48 (17) | - |
| residual-floor-resolution-1.25se | venue-persist-plateau-hist0 | 20 | 0 | 15.2 [13.5-17.0] | 4/20 | 0.80 | - | 0.61 (16) | - |
| residual-floor-resolution-1.5se | venue-persist-plateau-hist0 | 20 | 0 | 16.2 [14.5-17.0] | 8/20 | 0.60 | - | 0.63 (12) | - |
| residual-floor-resolution-2se | venue-persist-plateau-hist0 | 20 | 0 | 17.5 [15.5-18.0] | 13/20 | 0.35 | - | 0.69 (7) | - |
| base | venue-persist-plateau-hist15 | 20 | 0 | 12.0 [10.5-13.5] | 0/20 | 1.00 | - | 0.70 (20) | - |
| residual-floor-resolution | venue-persist-plateau-hist15 | 20 | 0 | 15.0 [13.5-16.5] | 3/20 | 0.85 | - | 0.53 (17) | - |
| residual-floor-resolution-1.25se | venue-persist-plateau-hist15 | 20 | 0 | 15.0 [14.0-17.5] | 6/20 | 0.70 | - | 0.46 (14) | - |
| residual-floor-resolution-1.5se | venue-persist-plateau-hist15 | 20 | 0 | 16.0 [14.0-17.5] | 7/20 | 0.65 | - | 0.69 (13) | - |
| residual-floor-resolution-2se | venue-persist-plateau-hist15 | 20 | 0 | 17.2 [17.0-17.5] | 16/20 | 0.20 | - | 0.47 (4) | - |
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| residual-floor-resolution | venue-standing-j1j2-steady-low-p10 | 20 | 2 | - | - | 0.10 | - | 0.00 (2) | 0 (in_j1 0) / 3 (j1_j2 3) / 927 (j1_j2 927) / 2 (j1_j2 2) of 33740 |
| residual-floor-resolution-1.25se | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-1.5se | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-2se | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| base | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 3 (j1_j2 3) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-1.25se | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-1.5se | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-2se | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| base | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 3 (j1_j2 3) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-1.25se | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-1.5se | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-2se | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution-1.25se | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution-1.5se | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution-2se | venue-surge-ramp2-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| base | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| residual-floor-resolution | venue-surge-ramp4 | 20 | 0 | 15.2 [13.5-17.5] | 6/20 | 0.70 | - | 0.97 (14) | - |
| residual-floor-resolution-1.25se | venue-surge-ramp4 | 20 | 0 | 15.5 [14.0-16.5] | 8/20 | 0.60 | - | 1.07 (12) | - |
| residual-floor-resolution-1.5se | venue-surge-ramp4 | 20 | 0 | 17.0 [14.5-17.5] | 10/20 | 0.50 | - | 0.92 (10) | - |
| residual-floor-resolution-2se | venue-surge-ramp4 | 20 | 0 | 17.0 [16.0-17.0] | 17/20 | 0.15 | - | 0.27 (3) | - |
| base | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| residual-floor-resolution | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [14.5-16.0] | 14/20 | 0.30 | - | 0.61 (6) | - |
| residual-floor-resolution-1.25se | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [15.0-16.0] | 14/20 | 0.30 | - | 0.59 (6) | - |
| residual-floor-resolution-1.5se | venue-surge-ramp4-hist0 | 20 | 0 | 16.0 [16.0-16.0] | 17/20 | 0.15 | - | 0.90 (3) | - |
| residual-floor-resolution-2se | venue-surge-ramp4-hist0 | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| base | venue-surge-ramp4-hist15 | 20 | 0 | 16.0 [14.0-17.5] | 10/20 | 0.50 | - | 1.22 (10) | - |
| residual-floor-resolution | venue-surge-ramp4-hist15 | 20 | 0 | 16.2 [14.0-17.5] | 10/20 | 0.50 | - | 1.18 (10) | - |
| residual-floor-resolution-1.25se | venue-surge-ramp4-hist15 | 20 | 0 | 16.5 [14.5-17.5] | 11/20 | 0.45 | - | 1.15 (9) | - |
| residual-floor-resolution-1.5se | venue-surge-ramp4-hist15 | 20 | 0 | 16.5 [16.0-17.5] | 13/20 | 0.35 | - | 1.24 (7) | - |
| residual-floor-resolution-2se | venue-surge-ramp4-hist15 | 20 | 0 | 17.5 [17.5-17.5] | 16/20 | 0.20 | - | 0.50 (4) | - |
| base | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution-1.25se | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution-1.5se | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| residual-floor-resolution-2se | venue-surge-slow45-standing | 20 | 0 | - | 20/20 | 0.00 | - | - | - |
| base | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| residual-floor-resolution | venue-surge-step3 | 20 | 0 | 8.0 [6.0-8.0] | 17/20 | 0.15 | - | 0.86 (3) | - |
| residual-floor-resolution-1.25se | venue-surge-step3 | 20 | 0 | 8.5 [6.5-8.5] | 17/20 | 0.15 | - | 0.80 (3) | - |
| residual-floor-resolution-1.5se | venue-surge-step3 | 20 | 0 | 9.0 [7.0-9.0] | 17/20 | 0.15 | - | 0.90 (3) | - |
| residual-floor-resolution-2se | venue-surge-step3 | 20 | 0 | - | 20/20 | 0.00 | - | - | - |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-hist15 | 20 | 12.0 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| base | venue-surge-ramp4-hist15 | 20 | 16.0 | 10/20 | 12.5 | 4.2 | 16.0 (8 never) | 12.5 | stagnation 10 | delta 10 | 3.0 | not established 8, never together 2 | 0.00 |
| base | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| base | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| base | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| base | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| base | venue-persist-k1-per-report | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| residual-floor-resolution | venue-persist-plateau | 20 | 15.0 | 0/20 | 15.0 | 1.5 | 6.5 | 15.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| residual-floor-resolution | venue-persist-plateau-hist15 | 20 | 15.0 | 3/20 | 15.0 (1 never) | 1.5 | 6.5 | 15.0 (1 never) | surge 17 | delta 17 | 0.0 | never together 2, no surge 1 | 0.00 |
| residual-floor-resolution | venue-persist-plateau-hist0 | 20 | 14.5 | 3/20 | 14.5 (1 never) | 1.5 | 6.5 | 14.5 (1 never) | surge 16, stagnation 1 | delta 17 | 0.0 | never together 2, no surge 1 | 0.00 |
| residual-floor-resolution | venue-persist-plateau-cold5 | 20 | 6.5 | 1/20 | 3.8 | 1.5 | 6.5 | 5.0 | stagnation 10, surge 6, same cycle 3 | delta 19 | 0.0 | never together 1 | 0.00 |
| residual-floor-resolution | venue-surge-ramp4 | 20 | 15.2 | 6/20 | 15.0 (2 never) | 4.0 | 13.2 | 15.0 (2 never) | surge 10, stagnation 2, same cycle 2 | delta 14 | 2.0 | never together 4, no surge 2 | 0.00 |
| residual-floor-resolution | venue-surge-ramp4-hist15 | 20 | 16.2 | 10/20 | 15.0 (1 never) | 4.2 | 16.0 (8 never) | 15.0 (1 never) | stagnation 6, same cycle 3, surge 1 | delta 10 | 2.5 | not established 7, never together 2, no surge 1 | 0.00 |
| residual-floor-resolution | venue-surge-ramp4-hist0 | 20 | 15.5 | 14/20 | 15.0 (1 never) | 4.0 | 15.5 (13 never) | 15.0 (1 never) | stagnation 5, surge 1 | delta 6 | 2.0 | not established 12, no surge 1, never together 1 | 0.00 |
| residual-floor-resolution | venue-surge-step3 | 20 | 8.0 | 17/20 | 10.0 (13 never) | 0.5 | 6.0 (3 never) | 10.0 (13 never) | surge 2, same cycle 1 | delta 3 | 0.0 | no surge 13, never together 4 | 0.00 |
| residual-floor-resolution | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution | venue-persist-k1-per-report | 20 | 15.0 | 0/20 | 15.0 | 1.5 | 6.5 | 15.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| residual-floor-resolution-1.25se | venue-persist-plateau | 20 | 15.5 | 3/20 | 15.2 (2 never) | 1.5 | 6.5 | 15.2 (2 never) | surge 16, same cycle 1 | delta 17 | 0.0 | no surge 2, never together 1 | 0.00 |
| residual-floor-resolution-1.25se | venue-persist-plateau-hist15 | 20 | 15.0 | 6/20 | 15.8 (2 never) | 1.5 | 6.5 | 15.8 (2 never) | surge 14 | delta 14 | 0.0 | never together 4, no surge 2 | 0.00 |
| residual-floor-resolution-1.25se | venue-persist-plateau-hist0 | 20 | 15.2 | 4/20 | 15.5 (1 never) | 1.5 | 6.5 | 15.2 (2 never) | surge 14, stagnation 1, same cycle 1 | delta 16 | 0.0 | never together 3, no surge 1 | 0.00 |
| residual-floor-resolution-1.25se | venue-persist-plateau-cold5 | 20 | 7.0 | 3/20 | 5.2 | 1.5 | 6.5 | 6.8 | surge 7, stagnation 7, same cycle 3 | delta 17 | 0.0 | never together 3 | 0.00 |
| residual-floor-resolution-1.25se | venue-surge-ramp4 | 20 | 15.5 | 8/20 | 15.5 (6 never) | 4.0 | 13.2 | 15.5 (6 never) | surge 10, stagnation 1, same cycle 1 | delta 12 | 2.0 | no surge 6, never together 2 | 0.00 |
| residual-floor-resolution-1.25se | venue-surge-ramp4-hist15 | 20 | 16.5 | 11/20 | 15.8 (2 never) | 4.2 | 16.0 (8 never) | 15.5 (3 never) | stagnation 4, surge 3, same cycle 2 | delta 9 | 2.0 | not established 7, never together 2, no surge 2 | 0.00 |
| residual-floor-resolution-1.25se | venue-surge-ramp4-hist0 | 20 | 15.5 | 14/20 | 15.5 (1 never) | 4.0 | 15.5 (13 never) | 15.5 (1 never) | stagnation 4, surge 1, same cycle 1 | delta 6 | 2.0 | not established 12, no surge 1, never together 1 | 0.00 |
| residual-floor-resolution-1.25se | venue-surge-step3 | 20 | 8.5 | 17/20 | 8.5 (17 never) | 0.5 | 6.0 (3 never) | 8.5 (17 never) | surge 3 | delta 3 | 0.0 | no surge 17 | 0.00 |
| residual-floor-resolution-1.25se | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-1.25se | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-1.25se | venue-persist-k1-per-report | 20 | 15.5 | 3/20 | 15.2 (2 never) | 1.5 | 6.5 | 15.2 (2 never) | surge 16, same cycle 1 | delta 17 | 0.0 | no surge 2, never together 1 | 0.00 |
| residual-floor-resolution-1.5se | venue-persist-plateau | 20 | 15.8 | 6/20 | 15.8 (6 never) | 1.5 | 6.5 | 15.8 (6 never) | surge 13, stagnation 1 | delta 14 | 0.0 | no surge 6 | 0.00 |
| residual-floor-resolution-1.5se | venue-persist-plateau-hist15 | 20 | 16.0 | 7/20 | 16.5 (4 never) | 1.5 | 6.5 | 16.5 (4 never) | surge 12, stagnation 1 | delta 13 | 0.0 | no surge 4, never together 3 | 0.00 |
| residual-floor-resolution-1.5se | venue-persist-plateau-hist0 | 20 | 16.2 | 8/20 | 16.0 (5 never) | 1.5 | 6.5 | 16.0 (6 never) | surge 12 | delta 12 | 0.0 | no surge 5, never together 3 | 0.00 |
| residual-floor-resolution-1.5se | venue-persist-plateau-cold5 | 20 | 7.0 | 4/20 | 7.0 | 1.5 | 6.5 | 7.0 | surge 10, stagnation 5, same cycle 1 | delta 16 | 0.0 | never together 4 | 0.00 |
| residual-floor-resolution-1.5se | venue-surge-ramp4 | 20 | 17.0 | 10/20 | 17.0 (9 never) | 4.0 | 13.2 | 17.0 (9 never) | surge 10 | delta 10 | 1.5 | no surge 9, never together 1 | 0.00 |
| residual-floor-resolution-1.5se | venue-surge-ramp4-hist15 | 20 | 16.5 | 13/20 | 16.5 (6 never) | 4.2 | 16.0 (8 never) | 16.5 (6 never) | stagnation 3, same cycle 2, surge 2 | delta 7 | 3.0 | no surge 6, not established 4, never together 3 | 0.00 |
| residual-floor-resolution-1.5se | venue-surge-ramp4-hist0 | 20 | 16.0 | 17/20 | 16.8 (2 never) | 4.0 | 15.5 (13 never) | 16.8 (2 never) | surge 2, stagnation 1 | delta 3 | 2.0 | not established 12, never together 3, no surge 2 | 0.00 |
| residual-floor-resolution-1.5se | venue-surge-step3 | 20 | 9.0 | 17/20 | 9.0 (17 never) | 0.5 | 6.0 (3 never) | 9.0 (17 never) | surge 3 | delta 3 | 0.0 | no surge 17 | 0.00 |
| residual-floor-resolution-1.5se | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-1.5se | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-1.5se | venue-persist-k1-per-report | 20 | 15.8 | 6/20 | 15.8 (6 never) | 1.5 | 6.5 | 15.8 (6 never) | surge 13, stagnation 1 | delta 14 | 0.0 | no surge 6 | 0.00 |
| residual-floor-resolution-2se | venue-persist-plateau | 20 | 18.0 | 13/20 | 17.8 (12 never) | 1.5 | 6.5 | 17.8 (12 never) | surge 7 | delta 7 | 0.0 | no surge 12, never together 1 | 0.00 |
| residual-floor-resolution-2se | venue-persist-plateau-hist15 | 20 | 17.2 | 16/20 | 18.0 (12 never) | 1.5 | 6.5 | 17.5 (13 never) | surge 4 | delta 4 | 0.0 | no surge 12, never together 4 | 0.00 |
| residual-floor-resolution-2se | venue-persist-plateau-hist0 | 20 | 17.5 | 13/20 | 17.5 (11 never) | 1.5 | 6.5 | 17.5 (11 never) | surge 7 | delta 7 | 0.0 | no surge 11, never together 2 | 0.00 |
| residual-floor-resolution-2se | venue-persist-plateau-cold5 | 20 | 8.5 | 7/20 | 8.0 (1 never) | 1.5 | 6.5 | 8.5 (3 never) | surge 11, stagnation 2 | delta 13 | 0.0 | never together 6, no surge 1 | 0.00 |
| residual-floor-resolution-2se | venue-surge-ramp4 | 20 | 17.0 | 17/20 | 17.0 (17 never) | 4.0 | 13.2 | 17.0 (17 never) | surge 3 | delta 3 | 3.0 | no surge 17 | 0.00 |
| residual-floor-resolution-2se | venue-surge-ramp4-hist15 | 20 | 17.5 | 16/20 | 18.0 (12 never) | 4.2 | 16.0 (8 never) | 18.0 (13 never) | surge 3, same cycle 1 | delta 4 | 3.0 | no surge 12, never together 3, not established 1 | 0.00 |
| residual-floor-resolution-2se | venue-surge-ramp4-hist0 | 20 | - | 20/20 | 17.2 (12 never) | 4.0 | 15.5 (13 never) | 17.5 (13 never) | - | - | - | no surge 12, not established 6, never together 2 | 0.00 |
| residual-floor-resolution-2se | venue-surge-step3 | 20 | - | 20/20 | - (20 never) | 0.5 | 6.0 (3 never) | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-2se | venue-surge-ramp2-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-2se | venue-surge-slow45-standing | 20 | - | 20/20 | - (20 never) | 1.5 | 6.5 | - (20 never) | - | - | - | no surge 20 | 0.00 |
| residual-floor-resolution-2se | venue-persist-k1-per-report | 20 | 18.0 | 13/20 | 17.8 (12 never) | 1.5 | 6.5 | 17.8 (12 never) | surge 7 | delta 7 | 0.0 | no surge 12, never together 1 | 0.00 |
