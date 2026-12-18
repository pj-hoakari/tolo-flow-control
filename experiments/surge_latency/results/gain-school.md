# gain check on school scenarios

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | school-relay-k1-per-report | 10 | 0 | 21.5 [20.0-23.0] | 0/10 | 4.80 | 0.5 / 34.0 | 5.87 (10) | - |
| base@g0.6 | school-relay-k1-per-report | 10 | 0 | 21.0 [16.5-22.5] | 0/10 | 4.90 | 0.5 / 9.0 | 5.63 (10) | - |
| base@g0.8 | school-relay-k1-per-report | 10 | 0 | 21.0 [16.5-23.0] | 0/10 | 4.90 | 1.5 / 9.0 | 5.11 (10) | - |
| base@g1.5 | school-relay-k1-per-report | 10 | 0 | 21.0 [19.0-23.0] | 0/10 | 4.70 | 0.5 / 8.0 | 6.26 (10) | - |
| flow-floor-3 | school-relay-k1-per-report | 10 | 0 | 21.5 [20.0-23.0] | 0/10 | 4.80 | 0.5 / 34.0 | 5.87 (10) | - |
| flow-floor-3@g0.6 | school-relay-k1-per-report | 10 | 0 | 21.0 [16.5-22.5] | 0/10 | 4.90 | 0.5 / 9.0 | 5.63 (10) | - |
| flow-floor-3@g0.8 | school-relay-k1-per-report | 10 | 0 | 21.0 [16.5-23.0] | 0/10 | 4.90 | 1.5 / 9.0 | 5.11 (10) | - |
| flow-floor-3@g1.5 | school-relay-k1-per-report | 10 | 0 | 21.0 [19.0-23.0] | 0/10 | 4.70 | 0.5 / 8.0 | 6.26 (10) | - |
| base | school-simultaneous-spread-k1-per-report | 10 | 20 | 13.0 [10.5-45.5] | 0/10 | 3.00 | 19.5 / 39.0 | 0.23 (10) | - |
| base@g0.6 | school-simultaneous-spread-k1-per-report | 10 | 20 | 13.2 [10.5-45.5] | 0/10 | 3.00 | 24.5 / 39.0 | 0.29 (10) | - |
| base@g0.8 | school-simultaneous-spread-k1-per-report | 10 | 19 | 13.5 [4.0-45.5] | 0/10 | 3.00 | 6.5 / 41.2 | 0.28 (10) | - |
| base@g1.5 | school-simultaneous-spread-k1-per-report | 10 | 20 | 13.5 [10.5-45.5] | 0/10 | 3.00 | 24.0 / 41.2 | 0.32 (10) | - |
| flow-floor-3 | school-simultaneous-spread-k1-per-report | 10 | 20 | 13.0 [10.5-45.5] | 0/10 | 3.00 | 19.5 / 39.0 | 0.23 (10) | - |
| flow-floor-3@g0.6 | school-simultaneous-spread-k1-per-report | 10 | 20 | 13.2 [10.5-45.5] | 0/10 | 3.00 | 24.5 / 39.0 | 0.29 (10) | - |
| flow-floor-3@g0.8 | school-simultaneous-spread-k1-per-report | 10 | 19 | 13.5 [4.0-45.5] | 0/10 | 3.00 | 6.5 / 41.2 | 0.28 (10) | - |
| flow-floor-3@g1.5 | school-simultaneous-spread-k1-per-report | 10 | 20 | 13.5 [10.5-45.5] | 0/10 | 3.00 | 24.0 / 41.2 | 0.32 (10) | - |
| base | school-spread-k1-per-report | 10 | 0 | 13.2 [10.0-15.0] | 0/10 | 3.70 | 1.5 / 23.0 | 3.82 (10) | - |
| base@g0.6 | school-spread-k1-per-report | 10 | 0 | 12.2 [10.0-15.5] | 0/10 | 3.50 | 2.0 / 23.5 | 4.25 (10) | - |
| base@g0.8 | school-spread-k1-per-report | 10 | 0 | 13.0 [10.5-15.0] | 0/10 | 3.70 | 2.0 / 23.0 | 3.79 (10) | - |
| base@g1.5 | school-spread-k1-per-report | 10 | 0 | 13.2 [10.5-15.0] | 0/10 | 3.60 | 1.5 / 23.0 | 4.01 (10) | - |
| flow-floor-3 | school-spread-k1-per-report | 10 | 0 | 13.2 [10.0-15.0] | 0/10 | 3.70 | 1.5 / 23.0 | 3.82 (10) | - |
| flow-floor-3@g0.6 | school-spread-k1-per-report | 10 | 0 | 12.2 [10.0-15.5] | 0/10 | 3.50 | 2.0 / 23.5 | 4.25 (10) | - |
| flow-floor-3@g0.8 | school-spread-k1-per-report | 10 | 0 | 13.0 [10.5-15.0] | 0/10 | 3.70 | 2.0 / 23.0 | 3.79 (10) | - |
| flow-floor-3@g1.5 | school-spread-k1-per-report | 10 | 0 | 13.2 [10.5-15.0] | 0/10 | 3.60 | 1.5 / 23.0 | 4.01 (10) | - |
| base | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 40970 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| base@g0.6 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 40970 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| base@g0.8 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 40970 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| base@g1.5 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 40970 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| flow-floor-3 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 41008 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| flow-floor-3@g0.6 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 43310 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| flow-floor-3@g0.8 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 41686 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
| flow-floor-3@g1.5 | school-steady-noise | 10 | 0 | - | - | 0.00 | - | - | 40970 (hall_north_landing_f1 2410) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) / 0 (hall_north_landing_f1 0) of 69890 |
