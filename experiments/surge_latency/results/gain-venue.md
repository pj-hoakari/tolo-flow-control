# surge latency study: base, flow-floor-3, base@g0.6, flow-floor-3@g0.6, base@g0.8, flow-floor-3@g0.8, base@g1.25, flow-floor-3@g1.25, base@g1.5, flow-floor-3@g1.5, base@g2.0, flow-floor-3@g2.0

10 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | flow-floor-3 | base@g0.6 | flow-floor-3@g0.6 | base@g0.8 | flow-floor-3@g0.8 | base@g1.25 | flow-floor-3@g1.25 | base@g1.5 | flow-floor-3@g1.5 | base@g2.0 | flow-floor-3@g2.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| standing, 4 h history: delay | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] | 11.2 [9.0-14.0] | 11.2 [9.0-14.0] | 11.5 [9.0-13.5] | 11.5 [9.0-13.5] | 12.2 [10.5-13.5] | 12.2 [10.5-13.5] | 11.8 [9.5-13.5] | 11.8 [9.5-13.5] | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] |
| flow only 4x/15 min, 4 h: delay | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] | 14.2 [11.5-16.0] |
| plateau with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: first-fire RI spread | 0.60 (10) | 0.60 (10) | 0.62 (10) | 0.62 (10) | 0.62 (10) | 0.62 (10) | 0.54 (10) | 0.54 (10) | 0.37 (10) | 0.37 (10) | 0.32 (10) | 0.32 (10) |
| venue-persist-plateau: gain over base per seed | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.8, min -1.5 (10) | median 0.8, min -1.5 (10) | median 0.0, min -0.5 (10) | median 0.0, min -0.5 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) |
| venue-surge-ramp4: gain over base per seed | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) | median 0.0, min 0.0 (10) |
| false fires: venue-standing-j1j2-steady-low-p10 | 2 | 0 | 3 | 0 | 3 | 0 | 2 | 0 | 2 | 1 | 2 | 2 |
| false fires: all scenarios | 2 | 0 | 3 | 0 | 3 | 0 | 2 | 0 | 2 | 1 | 2 | 2 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 10 | 0 | 12.2 [10.5-14.0] | 0/10 | 1.70 | 60.0 / 60.0 | 0.60 (10) | - |
| base@g0.6 | venue-persist-plateau | 10 | 0 | 11.2 [9.0-14.0] | 0/10 | 1.80 | 60.0 / 60.0 | 0.62 (10) | - |
| base@g0.8 | venue-persist-plateau | 10 | 0 | 11.5 [9.0-13.5] | 0/10 | 1.90 | 60.0 / 60.0 | 0.62 (10) | - |
| base@g1.25 | venue-persist-plateau | 10 | 0 | 12.2 [10.5-13.5] | 0/10 | 1.90 | 60.0 / 60.0 | 0.54 (10) | - |
| base@g1.5 | venue-persist-plateau | 10 | 0 | 11.8 [9.5-13.5] | 0/10 | 1.90 | 60.0 / 60.0 | 0.37 (10) | - |
| base@g2.0 | venue-persist-plateau | 10 | 0 | 12.2 [10.5-14.0] | 0/10 | 1.70 | 60.0 / 60.0 | 0.32 (10) | - |
| flow-floor-3 | venue-persist-plateau | 10 | 0 | 12.2 [10.5-14.0] | 0/10 | 1.70 | 60.0 / 60.0 | 0.60 (10) | - |
| flow-floor-3@g0.6 | venue-persist-plateau | 10 | 0 | 11.2 [9.0-14.0] | 0/10 | 1.80 | 60.0 / 60.0 | 0.62 (10) | - |
| flow-floor-3@g0.8 | venue-persist-plateau | 10 | 0 | 11.5 [9.0-13.5] | 0/10 | 1.90 | 60.0 / 60.0 | 0.62 (10) | - |
| flow-floor-3@g1.25 | venue-persist-plateau | 10 | 0 | 12.2 [10.5-13.5] | 0/10 | 1.90 | 60.0 / 60.0 | 0.54 (10) | - |
| flow-floor-3@g1.5 | venue-persist-plateau | 10 | 0 | 11.8 [9.5-13.5] | 0/10 | 1.90 | 60.0 / 60.0 | 0.37 (10) | - |
| flow-floor-3@g2.0 | venue-persist-plateau | 10 | 0 | 12.2 [10.5-14.0] | 0/10 | 1.70 | 60.0 / 60.0 | 0.32 (10) | - |
| base | venue-standing-j1j2-steady-low-p10 | 10 | 2 | - | - | 0.20 | - | 1.57 (2) | 0 (in_j1 0) / 108 (j1_j2 93) / 459 (j1_j2 459) / 2 (j1_j2 2) of 16870 |
| base@g0.6 | venue-standing-j1j2-steady-low-p10 | 10 | 3 | - | - | 0.30 | - | 2.11 (3) | 0 (in_j1 0) / 163 (j1_j2 106) / 444 (j1_j2 444) / 3 (j1_j2 3) of 16870 |
| base@g0.8 | venue-standing-j1j2-steady-low-p10 | 10 | 3 | - | - | 0.30 | 60.0 / 60.0 | 1.35 (2) | 0 (in_j1 0) / 122 (j1_j2 86) / 449 (j1_j2 449) / 3 (j1_j2 3) of 16870 |
| base@g1.25 | venue-standing-j1j2-steady-low-p10 | 10 | 2 | - | - | 0.20 | - | 1.62 (2) | 0 (in_j1 0) / 140 (j1_j2 113) / 459 (j1_j2 459) / 2 (j1_j2 2) of 16870 |
| base@g1.5 | venue-standing-j1j2-steady-low-p10 | 10 | 2 | - | - | 0.20 | - | 1.72 (2) | 0 (in_j1 0) / 121 (j1_j2 99) / 459 (j1_j2 459) / 2 (j1_j2 2) of 16870 |
| base@g2.0 | venue-standing-j1j2-steady-low-p10 | 10 | 2 | - | - | 0.20 | - | 1.57 (2) | 0 (in_j1 0) / 108 (j1_j2 93) / 459 (j1_j2 459) / 2 (j1_j2 2) of 16870 |
| flow-floor-3 | venue-standing-j1j2-steady-low-p10 | 10 | 0 | - | - | 0.00 | - | - | 2986 (j1_j2 2394) / 14 (j1_hallB 6) / 472 (j1_j2 472) / 0 (in_j1 0) of 16870 |
| flow-floor-3@g0.6 | venue-standing-j1j2-steady-low-p10 | 10 | 0 | - | - | 0.00 | - | - | 9422 (j1_j2 2410) / 11 (hallA_j2 10) / 472 (j1_j2 472) / 0 (in_j1 0) of 16870 |
| flow-floor-3@g0.8 | venue-standing-j1j2-steady-low-p10 | 10 | 0 | - | - | 0.00 | - | - | 5638 (j1_j2 2410) / 20 (hallA_j2 9) / 472 (j1_j2 472) / 0 (in_j1 0) of 16870 |
| flow-floor-3@g1.25 | venue-standing-j1j2-steady-low-p10 | 10 | 0 | - | - | 0.00 | - | - | 2078 (j1_j2 2025) / 38 (j1_hallB 12) / 472 (j1_j2 472) / 0 (in_j1 0) of 16870 |
| flow-floor-3@g1.5 | venue-standing-j1j2-steady-low-p10 | 10 | 1 | - | - | 0.10 | - | - | 1302 (j1_j2 1302) / 70 (j1_j2 48) / 472 (j1_j2 472) / 1 (j1_j2 1) of 16870 |
| flow-floor-3@g2.0 | venue-standing-j1j2-steady-low-p10 | 10 | 2 | - | - | 0.20 | - | 1.13 (2) | 292 (j1_j2 292) / 95 (j1_j2 80) / 459 (j1_j2 459) / 2 (j1_j2 2) of 16870 |
| base | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.95 (10) | - |
| base@g0.6 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.97 (10) | - |
| base@g0.8 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.83 (10) | - |
| base@g1.25 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.93 (10) | - |
| base@g1.5 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.90 (10) | - |
| base@g2.0 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.73 (10) | - |
| flow-floor-3 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.95 (10) | - |
| flow-floor-3@g0.6 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.97 (10) | - |
| flow-floor-3@g0.8 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.83 (10) | - |
| flow-floor-3@g1.25 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.93 (10) | - |
| flow-floor-3@g1.5 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.90 (10) | - |
| flow-floor-3@g2.0 | venue-surge-ramp4 | 10 | 0 | 14.2 [11.5-16.0] | 0/10 | 1.00 | - | 0.73 (10) | - |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 10 | 12.2 | 0/10 | 12.2 | 1.5 | 6.5 | 12.2 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| base | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 12.2 | 4.0 | 14.2 | 12.2 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| flow-floor-3 | venue-persist-plateau | 10 | 12.2 | 0/10 | 12.2 | 1.5 | 6.5 | 12.2 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 12.2 | 4.0 | 14.2 | 12.2 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| base@g0.6 | venue-persist-plateau | 10 | 11.2 | 0/10 | 11.0 | 1.5 | 6.5 | 11.0 | surge 9, same cycle 1 | delta 10 | 0.0 | - | 0.00 |
| base@g0.6 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 11.8 | 4.0 | 14.2 | 11.8 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| flow-floor-3@g0.6 | venue-persist-plateau | 10 | 11.2 | 0/10 | 11.0 | 1.5 | 6.5 | 11.0 | surge 9, same cycle 1 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3@g0.6 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 11.8 | 4.0 | 14.2 | 11.8 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| base@g0.8 | venue-persist-plateau | 10 | 11.5 | 0/10 | 11.0 | 1.5 | 6.5 | 11.0 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| base@g0.8 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 11.8 | 4.0 | 14.2 | 11.8 | stagnation 8, same cycle 1, surge 1 | delta 10 | 2.0 | - | 0.00 |
| flow-floor-3@g0.8 | venue-persist-plateau | 10 | 11.5 | 0/10 | 11.0 | 1.5 | 6.5 | 11.0 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3@g0.8 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 11.8 | 4.0 | 14.2 | 11.8 | stagnation 8, same cycle 1, surge 1 | delta 10 | 2.0 | - | 0.00 |
| base@g1.25 | venue-persist-plateau | 10 | 12.2 | 0/10 | 12.0 | 1.5 | 6.5 | 12.0 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| base@g1.25 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 12.0 | 4.0 | 14.2 | 12.0 | stagnation 8, same cycle 1, surge 1 | delta 10 | 2.0 | - | 0.00 |
| flow-floor-3@g1.25 | venue-persist-plateau | 10 | 12.2 | 0/10 | 12.0 | 1.5 | 6.5 | 12.0 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3@g1.25 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 12.0 | 4.0 | 14.2 | 12.0 | stagnation 8, same cycle 1, surge 1 | delta 10 | 2.0 | - | 0.00 |
| base@g1.5 | venue-persist-plateau | 10 | 11.8 | 0/10 | 11.8 | 1.5 | 6.5 | 11.8 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| base@g1.5 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 11.8 | 4.0 | 14.2 | 12.2 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| flow-floor-3@g1.5 | venue-persist-plateau | 10 | 11.8 | 0/10 | 11.8 | 1.5 | 6.5 | 11.8 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3@g1.5 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 11.8 | 4.0 | 14.2 | 12.2 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| base@g2.0 | venue-persist-plateau | 10 | 12.2 | 0/10 | 12.2 | 1.5 | 6.5 | 12.2 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| base@g2.0 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 12.2 | 4.0 | 14.2 | 12.2 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
| flow-floor-3@g2.0 | venue-persist-plateau | 10 | 12.2 | 0/10 | 12.2 | 1.5 | 6.5 | 12.2 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3@g2.0 | venue-surge-ramp4 | 10 | 14.2 | 0/10 | 12.2 | 4.0 | 14.2 | 12.2 | stagnation 9, surge 1 | delta 10 | 2.0 | - | 0.00 |
