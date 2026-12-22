# surge latency study: base, flow-floor-3, noise-gate-0.8, noise-gate-0.9, noise-gate-1.0, share-gate-0.25

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | flow-floor-3 | noise-gate-0.8 | noise-gate-0.9 | noise-gate-1.0 | share-gate-0.25 |
|---|---|---|---|---|---|---|
| standing, 4 h history: delay | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] | 12.2 [10.5-14.0] |
| standing, 0 min history: delay | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] | 11.8 [10.5-15.0] |
| standing, onset 5 min after a cold start: delay | 6.5 [6.0-7.0] | 6.5 [6.0-7.0] | 6.5 [6.0-7.0] | 6.5 [6.0-7.0] | 6.5 [6.0-7.0] | 6.5 [6.0-7.0] |
| flow only 4x/15 min, 4 h: delay | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] | 13.8 [11.5-17.0] |
| flow only 4x/15 min, 0 min history: delay | 15.5 [12.0-16.0] | 15.5 [12.0-16.0] | 15.5 [12.0-16.0] | 15.5 [12.0-16.0] | 15.5 [12.0-16.0] | 15.5 [12.0-16.0] |
| flow only 4x/15 min, 0 min history: miss | 13/20 | 13/20 | 13/20 | 13/20 | 13/20 | 13/20 |
| flow only 3x step: delay | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] | 6.0 [5.5-7.5] |
| flow only 3x step: miss | 7/20 | 7/20 | 7/20 | 7/20 | 7/20 | 7/20 |
| plateau with standing: refire min / median | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 | 60.0 / 60.0 |
| plateau with standing: first-fire RI spread | 0.64 (20) | 0.64 (20) | 0.64 (20) | 0.64 (20) | 0.64 (20) | 0.64 (20) |
| venue-persist-plateau: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) |
| venue-persist-plateau-hist0: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) |
| venue-surge-ramp4: gain over base per seed | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) | median 0.0, min 0.0 (20) |
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 0 | 3 | 4 | 6 | 2 |
| false fires: all scenarios | 8 | 0 | 3 | 4 | 6 | 2 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| flow-floor-3 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| noise-gate-0.8 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| noise-gate-0.9 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| noise-gate-1.0 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| share-gate-0.25 | venue-persist-plateau | 20 | 0 | 12.2 [10.5-14.0] | 0/20 | 1.80 | 60.0 / 60.0 | 0.64 (20) | - |
| base | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| flow-floor-3 | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| noise-gate-0.8 | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| noise-gate-0.9 | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| noise-gate-1.0 | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| share-gate-0.25 | venue-persist-plateau-cold5 | 20 | 0 | 6.5 [6.0-7.0] | 0/20 | 1.00 | - | 0.44 (20) | - |
| base | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| flow-floor-3 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| noise-gate-0.8 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| noise-gate-0.9 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| noise-gate-1.0 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| share-gate-0.25 | venue-persist-plateau-hist0 | 20 | 0 | 11.8 [10.5-15.0] | 0/20 | 1.00 | - | 0.52 (20) | - |
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| flow-floor-3 | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 6195 (j1_j2 4781) / 24 (j1_hallB 13) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| noise-gate-0.8 | venue-standing-j1j2-steady-low-p10 | 20 | 3 | - | - | 0.15 | 60.0 / 60.0 | 0.50 (2) | 17621 (j1_j2 4148) / 39 (j1_j2 31) / 911 (j1_j2 911) / 3 (j1_j2 3) of 33740 |
| noise-gate-0.9 | venue-standing-j1j2-steady-low-p10 | 20 | 4 | - | - | 0.20 | 60.0 / 60.0 | 1.33 (3) | 12898 (j1_j2 3466) / 64 (j1_j2 50) / 901 (j1_j2 901) / 4 (j1_j2 4) of 33740 |
| noise-gate-1.0 | venue-standing-j1j2-steady-low-p10 | 20 | 6 | - | - | 0.30 | 60.0 / 60.0 | 1.30 (5) | 9341 (j1_j2 2646) / 113 (j1_j2 97) / 887 (j1_j2 887) / 6 (j1_j2 6) of 33740 |
| share-gate-0.25 | venue-standing-j1j2-steady-low-p10 | 20 | 2 | - | - | 0.10 | - | 1.03 (2) | 5093 (j1_j2 4578) / 27 (j1_hallB 13) / 921 (j1_j2 921) / 2 (j1_j2 2) of 33740 |
| base | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| flow-floor-3 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 6195 (j1_j2 4781) / 24 (j1_hallB 13) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| noise-gate-0.8 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 17621 (j1_j2 4148) / 39 (j1_j2 31) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| noise-gate-0.9 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 12898 (j1_j2 3466) / 64 (j1_j2 50) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| noise-gate-1.0 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 9341 (j1_j2 2646) / 113 (j1_j2 97) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| share-gate-0.25 | venue-standing-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 5093 (j1_j2 4578) / 27 (j1_hallB 13) / 859 (j1_hallA 859) / 0 (in_j1 0) of 33740 |
| base | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 203 (j1_j2 178) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| flow-floor-3 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 6195 (j1_j2 4781) / 24 (j1_hallB 13) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| noise-gate-0.8 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 17621 (j1_j2 4148) / 39 (j1_j2 31) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| noise-gate-0.9 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 12898 (j1_j2 3466) / 64 (j1_j2 50) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| noise-gate-1.0 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 9341 (j1_j2 2646) / 113 (j1_j2 97) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| share-gate-0.25 | venue-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 5093 (j1_j2 4578) / 27 (j1_hallB 13) / 0 (in_j1 0) / 0 (in_j1 0) of 33740 |
| base | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| flow-floor-3 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| noise-gate-0.8 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| noise-gate-0.9 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| noise-gate-1.0 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| share-gate-0.25 | venue-surge-ramp4 | 20 | 0 | 13.8 [11.5-17.0] | 0/20 | 1.00 | - | 0.94 (20) | - |
| base | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| flow-floor-3 | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| noise-gate-0.8 | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| noise-gate-0.9 | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| noise-gate-1.0 | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| share-gate-0.25 | venue-surge-ramp4-hist0 | 20 | 0 | 15.5 [12.0-16.0] | 13/20 | 0.35 | - | 0.72 (7) | - |
| base | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| flow-floor-3 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| noise-gate-0.8 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| noise-gate-0.9 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| noise-gate-1.0 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |
| share-gate-0.25 | venue-surge-step3 | 20 | 0 | 6.0 [5.5-7.5] | 7/20 | 0.65 | - | 1.11 (13) | - |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| base | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| base | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| base | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| flow-floor-3 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| flow-floor-3 | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| flow-floor-3 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| noise-gate-0.8 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-0.8 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-0.8 | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-0.8 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| noise-gate-0.8 | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| noise-gate-0.8 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| noise-gate-0.9 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-0.9 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-0.9 | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-0.9 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| noise-gate-0.9 | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| noise-gate-0.9 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| noise-gate-1.0 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-1.0 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-1.0 | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| noise-gate-1.0 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| noise-gate-1.0 | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| noise-gate-1.0 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
| share-gate-0.25 | venue-persist-plateau | 20 | 12.2 | 0/20 | 12.0 | 1.5 | 6.5 | 12.0 | surge 19, stagnation 1 | delta 20 | 0.0 | - | 0.00 |
| share-gate-0.25 | venue-persist-plateau-hist0 | 20 | 11.8 | 0/20 | 11.8 | 1.5 | 6.5 | 11.8 | surge 20 | delta 20 | 0.0 | - | 0.00 |
| share-gate-0.25 | venue-persist-plateau-cold5 | 20 | 6.5 | 0/20 | 0.0 | 1.5 | 6.5 | 2.0 | stagnation 19, surge 1 | delta 20 | 0.0 | - | 0.00 |
| share-gate-0.25 | venue-surge-ramp4 | 20 | 13.8 | 0/20 | 12.5 | 4.0 | 13.2 | 12.5 | stagnation 16, surge 2, same cycle 2 | delta 20 | 2.0 | - | 0.00 |
| share-gate-0.25 | venue-surge-ramp4-hist0 | 20 | 15.5 | 13/20 | 12.5 | 4.0 | 15.5 (13 never) | 12.5 | stagnation 6, surge 1 | delta 7 | 2.0 | not established 13 | 0.00 |
| share-gate-0.25 | venue-surge-step3 | 20 | 6.0 | 7/20 | 6.5 | 0.5 | 6.0 (3 never) | 6.5 | surge 6, stagnation 5, same cycle 2 | delta 13 | 0.0 | never together 4, not established 3 | 0.00 |
