# timeline run-all: one-way-proposals

Measured on 2026-12-16T12:09:21+09:00. Wall time 2123 s with 10 workers. Definitions in `devtools/timeline/README.md`.

| scenario | prop | runs | cycles/min | fires/run | false fires | pre-start fires | delay min (median [p10-p90]) | refire min / median | proposals/h | invariance mismatches | RI L1 (n) | demand CV ratio (n) [OD / flow per min] | explained |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| venue-steady-noise | P2 P3 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | 1.08 (5) [23.72 / 91.2] | 1.00 |
| venue-steady-dwell | P3 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | 1.14 (5) [29.65 / 115.2] | 1.00 |
| venue-surge-ramp4 | latency | 10 | 2.0 | 1.0 | 0 | 0 | 14.2 [11.5-16.0] | - | 0.67 | - | - (0) | - | 1.00 |
| venue-surge-step3 | latency | 10 | 2.0 | 0.5 | 0 | 0 | 6.0 [5.5-6.5] miss 5/10 | - | 0.33 | - | - (0) | - | 1.00 |
| venue-surge-ramp4-hist15 | P4 | 10 | 2.0 | 0.4 | 0 | 0 | 16.2 [14.0-16.5] miss 6/10 | - | 0.27 | - | - (0) | - | 1.00 |
| venue-surge-ramp4-hist0 | P4 | 10 | 2.0 | 0.2 | 0 | 0 | 14.8 [13.0-13.0] miss 8/10 | - | 0.13 | - | - (0) | - | 1.00 |
| venue-persist-k1-per-report | P2 | 10 | 2.0 | 1.5 | 0 | 0 | 12.2 [10.5-14.0] | 60.0 / 60.0 | 0.64 | - | 1.24 (5) | - | 1.00 |
| venue-persist-k4-per-report | P1 | 10 | 8.0 | 1.6 | 0 | 0 | 12.4 [10.4-13.6] | 60.0 / 60.0 | 0.69 | 9 vs k1-per-report<br>1 vs k4-fixed30 | 1.34 (6) | - | 1.00 |
| venue-persist-k4-aligned-per-report | P1 | 10 | 8.0 | 1.5 | 0 | 0 | 12.8 [11.0-14.0] | 60.0 / 60.0 | 0.64 | 2 vs k1-per-report | 1.38 (5) | - | 1.00 |
| venue-persist-k1-fixed30 | P2 | 10 | 2.0 | 1.5 | 0 | 0 | 12.2 [10.5-14.0] | 60.0 / 60.0 | 0.64 | - | 1.24 (5) | - | 1.00 |
| venue-persist-k4-fixed30 | P1 | 10 | 2.0 | 1.7 | 0 | 0 | 12.5 [10.5-13.5] | 60.0 / 60.0 | 0.73 | 6 vs k1-fixed30 | 1.37 (7) | - | 1.00 |
| venue-persist-k1-per-report-clean | P1 | 1 | 2.0 | 1.0 | 0 | 0 | 13.0 [13.0-13.0] | - | 0.43 | - | - (0) | - | 1.00 |
| venue-persist-k4-per-report-clean | P1 | 1 | 8.0 | 1.0 | 0 | 0 | 13.1 [13.1-13.1] | - | 0.43 | 0 vs k1-per-report-clean<br>0 vs k4-fixed30-clean | - (0) | - | 1.00 |
| venue-persist-k4-aligned-per-report-clean | P1 | 1 | 8.0 | 1.0 | 0 | 0 | 13.0 [13.0-13.0] | - | 0.43 | 0 vs k1-per-report-clean | - (0) | - | 1.00 |
| venue-persist-k1-fixed30-clean | P1 | 1 | 2.0 | 1.0 | 0 | 0 | 13.0 [13.0-13.0] | - | 0.43 | - | - (0) | - | 1.00 |
| venue-persist-k4-fixed30-clean | P1 | 1 | 2.0 | 1.0 | 0 | 0 | 13.0 [13.0-13.0] | - | 0.43 | 0 vs k1-fixed30-clean | - (0) | - | 1.00 |
| venue-persist-plateau | P2 | 10 | 2.0 | 1.7 | 0 | 0 | 12.2 [10.5-14.0] | 60.0 / 60.0 | 0.73 | - | 1.26 (7) | - | 1.00 |
| venue-growth-k1-per-report | P1 | 10 | 2.0 | 2.4 | 0 | 0 | 20.5 [16.0-23.5] | 60.0 / 60.0 | 0.90 | - | 2.10 (14) | - | 1.00 |
| venue-growth-k4-per-report | P1 | 10 | 8.0 | 2.4 | 0 | 0 | 20.6 [18.1-23.0] | 60.0 / 60.0 | 0.90 | 16 vs venue-growth-k1-per-report | 2.12 (14) | - | 1.00 |
| venue-growth-k4-aligned-per-report | P1 | 10 | 8.0 | 2.4 | 0 | 0 | 20.8 [16.5-24.0] | 60.0 / 60.0 | 0.90 | 6 vs venue-growth-k1-per-report | 1.94 (14) | - | 1.00 |
| venue-growth-k4-fixed30 | P1 | 10 | 2.0 | 2.5 | 0 | 0 | 20.5 [18.0-23.0] | 60.0 / 60.0 | 0.94 | 17 vs venue-growth-k1-per-report | 1.87 (15) | - | 1.00 |
| venue-growth-k4-fixed15 | P1 | 10 | 4.0 | 2.4 | 0 | 0 | 20.6 [18.2-23.0] | 60.0 / 60.0 | 0.90 | 16 vs venue-growth-k1-per-report | 2.12 (14) | - | 1.00 |
| venue-worsen-k1-per-report | refire | 10 | 2.0 | 2.0 | 0 | 0 | 12.2 [10.5-14.0] | 60.0 / 60.0 | 0.86 | - | 2.52 (10) | - | 1.00 |
| venue-worsen-k4-per-report | refire | 10 | 8.0 | 2.0 | 0 | 0 | 12.4 [10.4-13.6] | 60.0 / 60.0 | 0.86 | 8 vs venue-worsen-k1-per-report | 2.83 (10) | - | 1.00 |
| venue-worsen-k4-aligned-per-report | refire | 10 | 8.0 | 2.0 | 0 | 0 | 12.8 [11.0-14.0] | 60.0 / 60.0 | 0.86 | 0 vs venue-worsen-k1-per-report | 2.73 (10) | - | 1.00 |
| venue-worsen-k4-fixed30 | refire | 10 | 2.0 | 2.0 | 0 | 0 | 12.5 [10.5-13.5] | 60.0 / 60.0 | 0.86 | 4 vs venue-worsen-k1-per-report | 2.84 (10) | - | 1.00 |
| venue-worsen-k4-fixed15 | refire | 10 | 4.0 | 2.0 | 0 | 0 | 12.5 [10.5-13.8] | 60.0 / 60.0 | 0.86 | 4 vs venue-worsen-k1-per-report | 2.81 (10) | - | 1.00 |
| venue-mild-k1-per-report | P2 | 10 | 2.0 | 1.6 | 0 | 0 | 20.5 [16.0-23.5] | 60.0 / 60.0 | 0.69 | - | 2.02 (6) | - | 1.00 |
| venue-mild-k4-per-report | P2 | 10 | 8.0 | 1.5 | 0 | 0 | 20.6 [18.1-23.0] | 60.0 / 60.0 | 0.64 | 11 vs venue-mild-k1-per-report | 1.54 (5) | - | 1.00 |
| venue-mild-k4-aligned-per-report | P2 | 10 | 8.0 | 1.8 | 0 | 0 | 20.8 [16.5-24.0] | 60.0 / 60.0 | 0.77 | 6 vs venue-mild-k1-per-report | 1.88 (8) | - | 1.00 |
| venue-mild-k4-fixed30 | P2 | 10 | 2.0 | 1.5 | 0 | 0 | 20.5 [18.0-23.0] | 60.0 / 60.0 | 0.64 | 11 vs venue-mild-k1-per-report | 1.37 (5) | - | 1.00 |
| venue-mild-k4-fixed15 | P2 | 10 | 4.0 | 1.5 | 0 | 0 | 20.6 [18.2-23.0] | 60.0 / 60.0 | 0.64 | 11 vs venue-mild-k1-per-report | 1.54 (5) | - | 1.00 |
| venue-growth-with-diversity-k1-per-report | P1 P2 | 10 | 2.0 | 2.4 | 0 | 0 | 20.5 [16.0-23.5] | 60.0 / 60.0 | 0.90 | - | 2.10 (14) | - | 1.00 |
| venue-growth-with-diversity-k4-per-report | P1 P2 | 10 | 8.0 | 2.4 | 0 | 0 | 20.6 [18.1-23.0] | 60.0 / 60.0 | 0.90 | 16 vs venue-growth-with-diversity-k1-per-report | 2.12 (14) | - | 1.00 |
| venue-growth-with-diversity-k4-fixed30 | P1 P2 | 10 | 2.0 | 2.5 | 0 | 0 | 20.5 [18.0-23.0] | 60.0 / 60.0 | 0.94 | 17 vs venue-growth-with-diversity-k1-per-report | 1.87 (15) | - | 1.00 |
| venue-worsen-with-diversity-k1-per-report | refire | 10 | 2.0 | 2.0 | 0 | 0 | 12.2 [10.5-14.0] | 60.0 / 60.0 | 0.86 | - | 2.52 (10) | - | 1.00 |
| venue-worsen-with-diversity-k4-per-report | refire | 10 | 8.0 | 2.0 | 0 | 0 | 12.4 [10.4-13.6] | 60.0 / 60.0 | 0.86 | 8 vs venue-worsen-with-diversity-k1-per-report | 2.83 (10) | - | 1.00 |
| venue-worsen-with-diversity-k4-fixed30 | refire | 10 | 2.0 | 2.0 | 0 | 0 | 12.5 [10.5-13.5] | 60.0 / 60.0 | 0.86 | 4 vs venue-worsen-with-diversity-k1-per-report | 2.84 (10) | - | 1.00 |
| venue-growth-diversity1-k1-per-report | P1 P2 | 10 | 2.0 | 3.0 | 0 | 0 | 20.5 [16.0-23.5] | 8.0 / 43.0 | 1.12 | - | 1.43 (20) | - | 1.00 |
| venue-growth-diversity1-k4-per-report | P1 P2 | 10 | 8.0 | 3.0 | 0 | 0 | 20.6 [18.1-23.0] | 5.6 / 42.8 | 1.12 | 30 vs venue-growth-diversity1-k1-per-report | 1.62 (20) | - | 1.00 |
| venue-spread-diversity1-k1-per-report | refire | 10 | 2.0 | 2.6 | 0 | 0 | 13.8 [9.0-17.0] | 19.0 / 27.2 | 1.11 | - | 0.96 (16) | - | 1.00 |
| venue-spread-diversity1-k4-per-report | refire | 10 | 8.0 | 2.5 | 0 | 0 | 13.8 [9.1-17.2] | 20.1 / 27.1 | 1.07 | 13 vs venue-spread-diversity1-k1-per-report | 1.06 (15) | - | 1.00 |
| venue-persist-plateau-hist15 | P4 | 10 | 2.0 | 1.0 | 0 | 0 | 13.0 [12.0-13.5] | - | 0.75 | - | - (0) | - | 1.00 |
| venue-persist-plateau-hist0 | P4 | 10 | 2.0 | 1.0 | 0 | 0 | 11.8 [9.5-15.5] | - | 0.75 | - | - (0) | - | 1.00 |
| venue-persist-plateau-cold5 | P4 | 10 | 2.0 | 1.0 | 0 | 0 | 6.5 [6.0-7.0] | - | 0.92 | - | - (0) | - | 1.00 |
| venue-surge-ramp2-standing | latency | 10 | 2.0 | 0.0 | 0 | 0 | miss 10/10 | - | 0.00 | - | - (0) | - | 1.00 |
| venue-surge-slow45-standing | latency | 10 | 2.0 | 0.0 | 0 | 0 | miss 10/10 | - | 0.00 | - | - (0) | - | 1.00 |
| venue-standing-steady-flow | P2 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-steady-low-p10 | P2 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-standing-steady-low-p10 | P2 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-standing-j1j2-steady-low-p10 | P2 | 5 | 2.0 | 0.2 | 1 | 0 | - | - | 0.10 | - | - (0) | - | 1.00 |
| venue-standing-j1j2-steady-low-p10-k4 | P1 P2 | 5 | 8.0 | 0.0 | 0 | 0 | - | - | 0.00 | 1 vs venue-standing-j1j2-steady-low-p10 | - (0) | - | 1.00 |
| venue-standing-j1j2-steady-low-p10-k4-aligned | P1 P2 | 5 | 8.0 | 0.4 | 2 | 0 | - | 60.0 / 60.0 | 0.20 | 1 vs venue-standing-j1j2-steady-low-p10 | 1.68 (1) | - | 1.00 |
| venue-persist-plateau-k4 | P1 | 10 | 8.0 | 1.6 | 0 | 0 | 12.4 [10.4-13.6] | 60.0 / 60.0 | 0.69 | 9 vs plateau | 1.30 (6) | - | 1.00 |
| venue-persist-plateau-k4-aligned | P1 | 10 | 8.0 | 1.6 | 0 | 0 | 12.8 [11.0-14.0] | 60.0 / 60.0 | 0.69 | 1 vs plateau | 1.48 (6) | - | 1.00 |
| venue-steady-cold | P2 P4 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-steady-dip | P2 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-steady-bursts | P2 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-steady-bursts-hist15 | P2 P4 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| school-steady-noise | P2 P3 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | 6.54 (5) [1.14 / 208.9] | 1.00 |
| school-spread-k1-per-report | refire | 10 | 2.0 | 3.7 | 0 | 0 | 13.2 [10.0-15.0] | 1.5 / 23.0 | 1.59 | - | 9.09 (27) | - | 1.00 |
| school-spread-k4-per-report | refire | 10 | 8.0 | 3.8 | 0 | 0 | 12.9 [10.6-13.9] | 0.9 / 22.9 | 1.63 | 31 vs school-spread-k1-per-report | 8.71 (28) | - | 1.00 |
| school-relay-k1-per-report | P1 P2 | 10 | 2.0 | 4.8 | 0 | 0 | 21.5 [20.0-23.0] | 0.5 / 34.0 | 1.69 | - | 9.36 (38) | - | 1.00 |
| school-relay-k4-per-report | P1 P2 | 10 | 8.0 | 4.9 | 0 | 0 | 22.4 [20.1-22.8] | 0.8 / 6.4 | 1.73 | 33 vs school-relay-k1-per-report | 9.93 (39) | - | 1.00 |
| school-simultaneous-spread-k1-per-report | refire | 10 | 2.0 | 3.0 | 20 | 0 | 13.0 [10.5-45.5] masked 10 | 19.5 / 39.0 | 1.24 | - | 7.73 (20) | - | 1.00 |
| school-simultaneous-spread-k4-per-report | refire | 10 | 8.0 | 3.0 | 20 | 0 | 12.3 [10.2-13.6] masked 10 | 22.9 / 34.9 | 1.24 | 26 vs school-simultaneous-spread-k1-per-report | 8.29 (20) | - | 1.00 |
| venue-fill-drain | P3 | 5 | 2.0 | 0.0 | 0 | 0 | miss 5/5 | - | 0.00 | - | - (0) | 1.08 (5) [24.98 / 93.9] | 1.00 |
| ring-transfer | P3 | 5 | 2.0 | 0.0 | 0 | 0 | miss 5/5 | - | 0.00 | - | - (0) | 4.78 (5) [1.36 / 63.9] | 1.00 |
| venue-fill-drain-clean | P3 | 1 | 2.0 | 0.0 | 0 | 0 | miss 1/1 | - | 0.00 | - | - (0) | 1.78 (1) [25.31 / 94.6] | 1.00 |
| ring-transfer-clean | P3 | 1 | 2.0 | 0.0 | 0 | 0 | miss 1/1 | - | 0.00 | - | - (0) | 14.52 (1) [1.33 / 63.9] | 1.00 |
| venue-counterflow-surge | R2 | 10 | 2.0 | 0.2 | 0 | 0 | 7.2 [6.0-6.0] miss 8/10 | - | 0.07 | - | - (0) | - | 1.00 |
| venue-counterflow-sustained | R2 | 10 | 2.0 | 0.4 | 0 | 0 | 7.2 [6.0-6.0] miss 8/10 | 60.0 / 60.0 | 0.06 | - | 3.66 (2) | - | 1.00 |
| venue-counterflow-steady | P2 R2 | 5 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |
| venue-counterflow-steady-clean | P2 R2 | 1 | 2.0 | 0.0 | 0 | 0 | - | - | 0.00 | - | - (0) | - | 1.00 |

## Verdicts per scenario (all seeds), unexplained in brackets

- venue-steady-noise: SKIPPED_NO_TRIGGER 1205
- venue-steady-dwell: SKIPPED_NO_TRIGGER 1205
- venue-surge-ramp4: OPTIMIZED 10, QUEUED 12, SKIPPED_COOLDOWN 909, SKIPPED_NO_TRIGGER 879
- venue-surge-step3: OPTIMIZED 5, QUEUED 2, SKIPPED_COOLDOWN 532, SKIPPED_NO_TRIGGER 1271
- venue-surge-ramp4-hist15: OPTIMIZED 4, QUEUED 1, SKIPPED_COOLDOWN 351, SKIPPED_NO_TRIGGER 1454
- venue-surge-ramp4-hist0: OPTIMIZED 2, QUEUED 1, SKIPPED_COOLDOWN 180, SKIPPED_NO_TRIGGER 1617
- venue-persist-k1-per-report: OPTIMIZED 15, QUEUED 26, SKIPPED_COOLDOWN 1633, SKIPPED_NO_TRIGGER 1136
- venue-persist-k4-per-report: OPTIMIZED 16, QUEUED 29, SKIPPED_COOLDOWN 7038, SKIPPED_NO_TRIGGER 4127
- venue-persist-k4-aligned-per-report: OPTIMIZED 15, QUEUED 26, SKIPPED_COOLDOWN 6640, SKIPPED_NO_TRIGGER 4559
- venue-persist-k1-fixed30: OPTIMIZED 15, QUEUED 26, SKIPPED_COOLDOWN 1633, SKIPPED_NO_TRIGGER 1136
- venue-persist-k4-fixed30: OPTIMIZED 17, QUEUED 27, SKIPPED_COOLDOWN 1829, SKIPPED_NO_TRIGGER 937
- venue-persist-k1-per-report-clean: OPTIMIZED 1, QUEUED 2, SKIPPED_COOLDOWN 117, SKIPPED_NO_TRIGGER 161
- venue-persist-k4-per-report-clean: OPTIMIZED 1, QUEUED 2, SKIPPED_COOLDOWN 477, SKIPPED_NO_TRIGGER 641
- venue-persist-k4-aligned-per-report-clean: OPTIMIZED 1, QUEUED 5, SKIPPED_COOLDOWN 474, SKIPPED_NO_TRIGGER 644
- venue-persist-k1-fixed30-clean: OPTIMIZED 1, QUEUED 2, SKIPPED_COOLDOWN 117, SKIPPED_NO_TRIGGER 161
- venue-persist-k4-fixed30-clean: OPTIMIZED 1, QUEUED 2, SKIPPED_COOLDOWN 117, SKIPPED_NO_TRIGGER 161
- venue-persist-plateau: OPTIMIZED 17, QUEUED 26, SKIPPED_COOLDOWN 1834, SKIPPED_NO_TRIGGER 933
- venue-growth-k1-per-report: OPTIMIZED 24, QUEUED 607, SKIPPED_COOLDOWN 1767, SKIPPED_NO_TRIGGER 812
- venue-growth-k4-per-report: OPTIMIZED 24, QUEUED 683, SKIPPED_COOLDOWN 8812, SKIPPED_NO_TRIGGER 3291
- venue-growth-k4-aligned-per-report: OPTIMIZED 24, QUEUED 631, SKIPPED_COOLDOWN 8938, SKIPPED_NO_TRIGGER 3247
- venue-growth-k4-fixed30: OPTIMIZED 25, QUEUED 622, SKIPPED_COOLDOWN 1741, SKIPPED_NO_TRIGGER 822
- venue-growth-k4-fixed15: OPTIMIZED 24, QUEUED 639, SKIPPED_COOLDOWN 4100, SKIPPED_NO_TRIGGER 1647
- venue-worsen-k1-per-report: OPTIMIZED 20, QUEUED 62, SKIPPED_COOLDOWN 2078, SKIPPED_NO_TRIGGER 650
- venue-worsen-k4-per-report: OPTIMIZED 20, QUEUED 74, SKIPPED_COOLDOWN 8521, SKIPPED_NO_TRIGGER 2595
- venue-worsen-k4-aligned-per-report: OPTIMIZED 20, QUEUED 72, SKIPPED_COOLDOWN 8513, SKIPPED_NO_TRIGGER 2635
- venue-worsen-k4-fixed30: OPTIMIZED 20, QUEUED 62, SKIPPED_COOLDOWN 2079, SKIPPED_NO_TRIGGER 649
- venue-worsen-k4-fixed15: OPTIMIZED 20, QUEUED 74, SKIPPED_COOLDOWN 4215, SKIPPED_NO_TRIGGER 1301
- venue-mild-k1-per-report: OPTIMIZED 16, QUEUED 43, SKIPPED_COOLDOWN 1606, SKIPPED_NO_TRIGGER 1145
- venue-mild-k4-per-report: OPTIMIZED 15, QUEUED 47, SKIPPED_COOLDOWN 6311, SKIPPED_NO_TRIGGER 4837
- venue-mild-k4-aligned-per-report: OPTIMIZED 18, QUEUED 48, SKIPPED_COOLDOWN 7259, SKIPPED_NO_TRIGGER 3915
- venue-mild-k4-fixed30: OPTIMIZED 15, QUEUED 42, SKIPPED_COOLDOWN 1540, SKIPPED_NO_TRIGGER 1213
- venue-mild-k4-fixed15: OPTIMIZED 15, QUEUED 46, SKIPPED_COOLDOWN 3127, SKIPPED_NO_TRIGGER 2422
- venue-growth-with-diversity-k1-per-report: OPTIMIZED 24, QUEUED 607, SKIPPED_COOLDOWN 1767, SKIPPED_NO_TRIGGER 812
- venue-growth-with-diversity-k4-per-report: OPTIMIZED 24, QUEUED 683, SKIPPED_COOLDOWN 8812, SKIPPED_NO_TRIGGER 3291
- venue-growth-with-diversity-k4-fixed30: OPTIMIZED 25, QUEUED 622, SKIPPED_COOLDOWN 1741, SKIPPED_NO_TRIGGER 822
- venue-worsen-with-diversity-k1-per-report: OPTIMIZED 20, QUEUED 62, SKIPPED_COOLDOWN 2078, SKIPPED_NO_TRIGGER 650
- venue-worsen-with-diversity-k4-per-report: OPTIMIZED 20, QUEUED 74, SKIPPED_COOLDOWN 8521, SKIPPED_NO_TRIGGER 2595
- venue-worsen-with-diversity-k4-fixed30: OPTIMIZED 20, QUEUED 62, SKIPPED_COOLDOWN 2079, SKIPPED_NO_TRIGGER 649
- venue-growth-diversity1-k1-per-report: OPTIMIZED 30, QUEUED 595, SKIPPED_COOLDOWN 1773, SKIPPED_NO_TRIGGER 812
- venue-growth-diversity1-k4-per-report: OPTIMIZED 30, QUEUED 674, SKIPPED_COOLDOWN 8815, SKIPPED_NO_TRIGGER 3291
- venue-spread-diversity1-k1-per-report: OPTIMIZED 26, QUEUED 52, SKIPPED_COOLDOWN 1874, SKIPPED_NO_TRIGGER 858
- venue-spread-diversity1-k4-per-report: OPTIMIZED 25, QUEUED 55, SKIPPED_COOLDOWN 7594, SKIPPED_NO_TRIGGER 3536
- venue-persist-plateau-hist15: OPTIMIZED 10, QUEUED 5, SKIPPED_COOLDOWN 937, SKIPPED_NO_TRIGGER 658
- venue-persist-plateau-hist0: OPTIMIZED 10, QUEUED 10, SKIPPED_COOLDOWN 939, SKIPPED_NO_TRIGGER 641
- venue-persist-plateau-cold5: OPTIMIZED 10, SKIPPED_COOLDOWN 1069, SKIPPED_NO_TRIGGER 221
- venue-surge-ramp2-standing: SKIPPED_NO_TRIGGER 1810
- venue-surge-slow45-standing: SKIPPED_NO_TRIGGER 1810
- venue-standing-steady-flow: SKIPPED_NO_TRIGGER 1205
- venue-steady-low-p10: SKIPPED_NO_TRIGGER 1205
- venue-standing-steady-low-p10: SKIPPED_NO_TRIGGER 1205
- venue-standing-j1j2-steady-low-p10: OPTIMIZED 1, SKIPPED_COOLDOWN 119, SKIPPED_NO_TRIGGER 1085
- venue-standing-j1j2-steady-low-p10-k4: SKIPPED_NO_TRIGGER 4805
- venue-standing-j1j2-steady-low-p10-k4-aligned: OPTIMIZED 2, QUEUED 1, SKIPPED_COOLDOWN 673, SKIPPED_NO_TRIGGER 4144
- venue-persist-plateau-k4: OPTIMIZED 16, QUEUED 29, SKIPPED_COOLDOWN 7019, SKIPPED_NO_TRIGGER 4146
- venue-persist-plateau-k4-aligned: OPTIMIZED 16, QUEUED 26, SKIPPED_COOLDOWN 7047, SKIPPED_NO_TRIGGER 4151
- venue-steady-cold: SKIPPED_NO_TRIGGER 1200
- venue-steady-dip: SKIPPED_NO_TRIGGER 1205
- venue-steady-bursts: SKIPPED_NO_TRIGGER 1205
- venue-steady-bursts-hist15: SKIPPED_NO_TRIGGER 1205
- school-steady-noise: SKIPPED_NO_TRIGGER 1205
- school-spread-k1-per-report: OPTIMIZED 37, QUEUED 102, SKIPPED_COOLDOWN 1890, SKIPPED_NO_TRIGGER 781
- school-spread-k4-per-report: OPTIMIZED 38, QUEUED 166, SKIPPED_COOLDOWN 8055, SKIPPED_NO_TRIGGER 2951
- school-relay-k1-per-report: OPTIMIZED 48, QUEUED 1127, SKIPPED_COOLDOWN 1402, SKIPPED_NO_TRIGGER 833
- school-relay-k4-per-report: OPTIMIZED 49, QUEUED 1941, SKIPPED_COOLDOWN 8262, SKIPPED_NO_TRIGGER 3358
- school-simultaneous-spread-k1-per-report: OPTIMIZED 30, QUEUED 118, SKIPPED_COOLDOWN 2190, SKIPPED_NO_TRIGGER 572
- school-simultaneous-spread-k4-per-report: OPTIMIZED 30, QUEUED 149, SKIPPED_COOLDOWN 9110, SKIPPED_NO_TRIGGER 2321
- venue-fill-drain: SKIPPED_NO_TRIGGER 905
- ring-transfer: SKIPPED_NO_TRIGGER 905
- venue-fill-drain-clean: SKIPPED_NO_TRIGGER 181
- ring-transfer-clean: SKIPPED_NO_TRIGGER 181
- venue-counterflow-surge: OPTIMIZED 4, QUEUED 11, SKIPPED_COOLDOWN 465, SKIPPED_NO_TRIGGER 2830
- venue-counterflow-sustained: OPTIMIZED 5, QUEUED 11, SKIPPED_COOLDOWN 584, SKIPPED_NO_TRIGGER 7510
- venue-counterflow-steady: SKIPPED_NO_TRIGGER 1655
- venue-counterflow-steady-clean: SKIPPED_NO_TRIGGER 331

## Fire times per seed (minutes from t=0)

- venue-steady-noise: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-steady-dwell: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-surge-ramp4: s0: 44.5; s1: 46.0; s2: 41.5; s3: 44.5; s4: 47.0; s5: 44.0; s6: 43.0; s7: 44.5; s8: 41.5; s9: 43.0
- venue-surge-step3: s0: none; s1: 35.5; s2: 36.0; s3: none; s4: none; s5: none; s6: none; s7: 39.0; s8: 36.0; s9: 36.5
- venue-surge-ramp4-hist15: s0: none; s1: 47.5; s2: none; s3: none; s4: 46.0; s5: none; s6: 46.5; s7: none; s8: 44.0; s9: none
- venue-surge-ramp4-hist0: s0: none; s1: none; s2: none; s3: none; s4: none; s5: none; s6: none; s7: 43.0; s8: none; s9: 46.5
- venue-persist-k1-per-report: s0: 34.0; s1: 31.5; s2: 31.5; s3: 34.0, 94.0; s4: 35.0, 95.0; s5: 32.0; s6: 32.5, 92.5; s7: 31.0, 91.0; s8: 30.5; s9: 33.0, 93.0
- venue-persist-k4-per-report (vs venue-persist-k1-per-report: [0, 0, 0, 0, 4, 1, 3, 0, 1, 0]) (vs venue-persist-k4-fixed30: [0, 0, 0, 0, 0, 0, 1, 0, 0, 0]): s0: 34.1; s1: 31.6; s2: 31.9; s3: 33.5, 93.5; s4: 33.6, 93.6; s5: 33.0, 93.0; s6: 31.4; s7: 30.4, 90.4; s8: 31.5, 91.5; s9: 33.4, 93.4
- venue-persist-k4-aligned-per-report (vs venue-persist-k1-per-report: [0, 0, 0, 0, 0, 1, 1, 0, 0, 0]): s0: 34.0; s1: 32.0; s2: 32.0; s3: 34.0, 94.0; s4: 35.0, 95.0; s5: 32.5, 92.5; s6: 33.0; s7: 31.5, 91.5; s8: 31.0; s9: 33.5, 93.5
- venue-persist-k1-fixed30: s0: 34.0; s1: 31.5; s2: 31.5; s3: 34.0, 94.0; s4: 35.0, 95.0; s5: 32.0; s6: 32.5, 92.5; s7: 31.0, 91.0; s8: 30.5; s9: 33.0, 93.0
- venue-persist-k4-fixed30 (vs venue-persist-k1-fixed30: [0, 0, 0, 0, 4, 1, 0, 0, 1, 0]): s0: 34.0; s1: 31.5; s2: 32.0; s3: 33.5, 93.5; s4: 33.5, 93.5; s5: 33.0, 93.0; s6: 31.5, 91.5; s7: 30.5, 90.5; s8: 31.5, 91.5; s9: 33.5, 93.5
- venue-persist-k1-per-report-clean: s0: 33.0
- venue-persist-k4-per-report-clean (vs venue-persist-k1-per-report-clean: [0]) (vs venue-persist-k4-fixed30-clean: [0]): s0: 33.1
- venue-persist-k4-aligned-per-report-clean (vs venue-persist-k1-per-report-clean: [0]): s0: 33.0
- venue-persist-k1-fixed30-clean: s0: 33.0
- venue-persist-k4-fixed30-clean (vs venue-persist-k1-fixed30-clean: [0]): s0: 33.0
- venue-persist-plateau: s0: 34.0; s1: 31.5, 91.5; s2: 31.5, 91.5; s3: 34.0, 94.0; s4: 35.0; s5: 32.0, 92.0; s6: 32.5, 92.5; s7: 31.0; s8: 30.5, 90.5; s9: 33.0, 93.0
- venue-growth-k1-per-report: s0: 42.5, 102.5; s1: 40.0, 100.0, 160.0; s2: 36.0, 96.0, 156.0; s3: 40.5, 100.5; s4: 41.0, 101.0; s5: 40.5, 100.5; s6: 45.0, 105.0; s7: 43.5, 103.5; s8: 38.0, 98.0, 158.0; s9: 39.0, 99.0, 159.0
- venue-growth-k4-per-report (vs venue-growth-k1-per-report: [0, 0, 6, 1, 0, 0, 4, 0, 0, 5]): s0: 41.5, 101.5; s1: 39.4, 99.4, 159.4; s2: 39.0, 99.0, 159.0; s3: 39.5, 99.5, 159.5; s4: 40.2, 100.2; s5: 41.2, 101.2; s6: 48.5, 108.5; s7: 43.0, 103.0; s8: 38.1, 98.1, 158.1; s9: 40.9, 100.9
- venue-growth-k4-aligned-per-report (vs venue-growth-k1-per-report: [0, 6, 0, 0, 0, 0, 0, 0, 0, 0]): s0: 42.5, 102.5; s1: 36.5, 96.5, 156.5; s2: 36.5, 96.5, 156.5; s3: 41.0, 101.0; s4: 41.5, 101.5; s5: 40.5, 100.5; s6: 45.0, 105.0; s7: 44.0, 104.0; s8: 38.5, 98.5, 158.5; s9: 39.0, 99.0, 159.0
- venue-growth-k4-fixed30 (vs venue-growth-k1-per-report: [0, 0, 6, 1, 1, 0, 4, 0, 0, 5]): s0: 41.5, 101.5; s1: 39.5, 99.5, 159.5; s2: 39.0, 99.0, 159.0; s3: 39.5, 99.5, 159.5; s4: 40.0, 100.0, 160.0; s5: 41.0, 101.0; s6: 48.5, 108.5; s7: 43.0, 103.0; s8: 38.0, 98.0, 158.0; s9: 41.0, 101.0
- venue-growth-k4-fixed15 (vs venue-growth-k1-per-report: [0, 0, 6, 1, 0, 0, 4, 0, 0, 5]): s0: 41.5, 101.5; s1: 39.5, 99.5, 159.5; s2: 39.0, 99.0, 159.0; s3: 39.5, 99.5, 159.5; s4: 40.2, 100.2; s5: 41.2, 101.2; s6: 48.5, 108.5; s7: 43.0, 103.0; s8: 38.2, 98.2, 158.2; s9: 41.0, 101.0
- venue-worsen-k1-per-report: s0: 34.0, 94.0; s1: 31.5, 91.5; s2: 31.5, 91.5; s3: 34.0, 94.0; s4: 35.0, 95.0; s5: 32.0, 92.0; s6: 32.5, 92.5; s7: 31.0, 91.0; s8: 30.5, 90.5; s9: 33.0, 93.0
- venue-worsen-k4-per-report (vs venue-worsen-k1-per-report: [0, 0, 0, 0, 4, 0, 4, 0, 0, 0]): s0: 34.1, 94.1; s1: 31.6, 91.6; s2: 31.9, 91.9; s3: 33.5, 93.5; s4: 33.6, 93.6; s5: 33.0, 93.0; s6: 31.4, 91.4; s7: 30.4, 90.4; s8: 31.5, 91.5; s9: 33.4, 93.4
- venue-worsen-k4-aligned-per-report (vs venue-worsen-k1-per-report: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]): s0: 34.0, 94.0; s1: 32.0, 92.0; s2: 32.0, 92.0; s3: 34.0, 94.0; s4: 35.0, 95.0; s5: 32.5, 92.5; s6: 33.0, 93.0; s7: 31.5, 91.5; s8: 31.0, 91.0; s9: 33.5, 93.5
- venue-worsen-k4-fixed30 (vs venue-worsen-k1-per-report: [0, 0, 0, 0, 4, 0, 0, 0, 0, 0]): s0: 34.0, 94.0; s1: 31.5, 91.5; s2: 32.0, 92.0; s3: 33.5, 93.5; s4: 33.5, 93.5; s5: 33.0, 93.0; s6: 31.5, 91.5; s7: 30.5, 90.5; s8: 31.5, 91.5; s9: 33.5, 93.5
- venue-worsen-k4-fixed15 (vs venue-worsen-k1-per-report: [0, 0, 0, 0, 4, 0, 0, 0, 0, 0]): s0: 34.2, 94.2; s1: 31.8, 91.8; s2: 32.0, 92.0; s3: 33.5, 93.5; s4: 33.8, 93.8; s5: 33.0, 93.0; s6: 31.5, 91.5; s7: 30.5, 90.5; s8: 31.5, 91.5; s9: 33.5, 93.5
- venue-mild-k1-per-report: s0: 42.5, 102.5; s1: 40.0, 100.0; s2: 36.0; s3: 40.5; s4: 41.0; s5: 40.5, 100.5; s6: 45.0, 105.0; s7: 43.5, 103.5; s8: 38.0; s9: 39.0, 99.0
- venue-mild-k4-per-report (vs venue-mild-k1-per-report: [1, 0, 2, 1, 0, 0, 3, 0, 0, 4]): s0: 41.5; s1: 39.4, 99.4; s2: 39.0; s3: 39.5, 99.5; s4: 40.2; s5: 41.2, 101.2; s6: 48.5; s7: 43.0, 103.0; s8: 38.1; s9: 40.9, 100.9
- venue-mild-k4-aligned-per-report (vs venue-mild-k1-per-report: [0, 4, 0, 0, 1, 0, 0, 0, 1, 0]): s0: 42.5, 102.5; s1: 36.5, 96.5; s2: 36.5; s3: 41.0; s4: 41.5, 101.5; s5: 40.5, 100.5; s6: 45.0, 105.0; s7: 44.0, 104.0; s8: 38.5, 98.5; s9: 39.0, 99.0
- venue-mild-k4-fixed30 (vs venue-mild-k1-per-report: [1, 0, 2, 1, 0, 0, 3, 0, 0, 4]): s0: 41.5; s1: 39.5, 99.5; s2: 39.0; s3: 39.5, 99.5; s4: 40.0; s5: 41.0, 101.0; s6: 48.5; s7: 43.0, 103.0; s8: 38.0; s9: 41.0, 101.0
- venue-mild-k4-fixed15 (vs venue-mild-k1-per-report: [1, 0, 2, 1, 0, 0, 3, 0, 0, 4]): s0: 41.5; s1: 39.5, 99.5; s2: 39.0; s3: 39.5, 99.5; s4: 40.2; s5: 41.2, 101.2; s6: 48.5; s7: 43.0, 103.0; s8: 38.2; s9: 41.0, 101.0
- venue-growth-with-diversity-k1-per-report: s0: 42.5, 102.5; s1: 40.0, 100.0, 160.0; s2: 36.0, 96.0, 156.0; s3: 40.5, 100.5; s4: 41.0, 101.0; s5: 40.5, 100.5; s6: 45.0, 105.0; s7: 43.5, 103.5; s8: 38.0, 98.0, 158.0; s9: 39.0, 99.0, 159.0
- venue-growth-with-diversity-k4-per-report (vs venue-growth-with-diversity-k1-per-report: [0, 0, 6, 1, 0, 0, 4, 0, 0, 5]): s0: 41.5, 101.5; s1: 39.4, 99.4, 159.4; s2: 39.0, 99.0, 159.0; s3: 39.5, 99.5, 159.5; s4: 40.2, 100.2; s5: 41.2, 101.2; s6: 48.5, 108.5; s7: 43.0, 103.0; s8: 38.1, 98.1, 158.1; s9: 40.9, 100.9
- venue-growth-with-diversity-k4-fixed30 (vs venue-growth-with-diversity-k1-per-report: [0, 0, 6, 1, 1, 0, 4, 0, 0, 5]): s0: 41.5, 101.5; s1: 39.5, 99.5, 159.5; s2: 39.0, 99.0, 159.0; s3: 39.5, 99.5, 159.5; s4: 40.0, 100.0, 160.0; s5: 41.0, 101.0; s6: 48.5, 108.5; s7: 43.0, 103.0; s8: 38.0, 98.0, 158.0; s9: 41.0, 101.0
- venue-worsen-with-diversity-k1-per-report: s0: 34.0, 94.0; s1: 31.5, 91.5; s2: 31.5, 91.5; s3: 34.0, 94.0; s4: 35.0, 95.0; s5: 32.0, 92.0; s6: 32.5, 92.5; s7: 31.0, 91.0; s8: 30.5, 90.5; s9: 33.0, 93.0
- venue-worsen-with-diversity-k4-per-report (vs venue-worsen-with-diversity-k1-per-report: [0, 0, 0, 0, 4, 0, 4, 0, 0, 0]): s0: 34.1, 94.1; s1: 31.6, 91.6; s2: 31.9, 91.9; s3: 33.5, 93.5; s4: 33.6, 93.6; s5: 33.0, 93.0; s6: 31.4, 91.4; s7: 30.4, 90.4; s8: 31.5, 91.5; s9: 33.4, 93.4
- venue-worsen-with-diversity-k4-fixed30 (vs venue-worsen-with-diversity-k1-per-report: [0, 0, 0, 0, 4, 0, 0, 0, 0, 0]): s0: 34.0, 94.0; s1: 31.5, 91.5; s2: 32.0, 92.0; s3: 33.5, 93.5; s4: 33.5, 93.5; s5: 33.0, 93.0; s6: 31.5, 91.5; s7: 30.5, 90.5; s8: 31.5, 91.5; s9: 33.5, 93.5
- venue-growth-diversity1-k1-per-report: s0: 42.5, 59.5, 119.5; s1: 40.0, 59.0, 119.0; s2: 36.0, 60.0, 120.0; s3: 40.5, 61.5, 121.5; s4: 41.0, 55.0, 115.0; s5: 40.5, 56.5, 116.5; s6: 45.0, 53.0, 113.0; s7: 43.5, 63.0, 123.0; s8: 38.0, 64.0, 124.0; s9: 39.0, 57.5, 117.5
- venue-growth-diversity1-k4-per-report (vs venue-growth-diversity1-k1-per-report: [0, 0, 2, 4, 4, 4, 6, 4, 0, 6]): s0: 41.5, 59.0, 119.0; s1: 39.4, 59.6, 119.6; s2: 39.0, 59.5, 119.5; s3: 39.5, 58.5, 118.5; s4: 40.2, 57.0, 117.0; s5: 41.2, 59.6, 119.6; s6: 48.5, 54.1, 114.1; s7: 43.0, 61.0, 121.0; s8: 38.1, 63.8, 123.8; s9: 40.9, 58.8, 118.8
- venue-spread-diversity1-k1-per-report: s0: 33.5, 60.5; s1: 34.0, 56.5, 116.5; s2: 33.5, 56.5, 116.5; s3: 34.0, 55.0, 115.0; s4: 31.5, 59.0, 119.0; s5: 29.0, 57.5; s6: 37.0, 57.0; s7: 39.5, 58.5, 118.5; s8: 36.5, 60.0, 120.0; s9: 31.5, 58.0
- venue-spread-diversity1-k4-per-report (vs venue-spread-diversity1-k1-per-report: [0, 6, 0, 0, 0, 0, 2, 4, 1, 0]): s0: 33.9, 61.0; s1: 32.6, 59.5, 119.5; s2: 33.6, 55.6, 115.6; s3: 34.4, 55.1, 115.1; s4: 31.5, 59.2, 119.2; s5: 29.1, 57.5; s6: 37.2, 62.0; s7: 39.6, 59.8, 119.8; s8: 36.6, 61.0; s9: 31.5, 57.2
- venue-persist-plateau-hist15: s0: 32.0; s1: 35.5; s2: 33.0; s3: 32.0; s4: 33.0; s5: 32.0; s6: 33.0; s7: 33.5; s8: 32.0; s9: 33.0
- venue-persist-plateau-hist0: s0: 31.0; s1: 35.5; s2: 31.0; s3: 32.5; s4: 35.5; s5: 31.0; s6: 34.0; s7: 34.5; s8: 31.0; s9: 29.5
- venue-persist-plateau-cold5: s0: 11.5; s1: 12.0; s2: 11.5; s3: 11.5; s4: 11.0; s5: 12.0; s6: 11.0; s7: 11.0; s8: 12.0; s9: 12.0
- venue-surge-ramp2-standing: s0: none; s1: none; s2: none; s3: none; s4: none; s5: none; s6: none; s7: none; s8: none; s9: none
- venue-surge-slow45-standing: s0: none; s1: none; s2: none; s3: none; s4: none; s5: none; s6: none; s7: none; s8: none; s9: none
- venue-standing-steady-flow: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-steady-low-p10: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-standing-steady-low-p10: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-standing-j1j2-steady-low-p10: s0: none; s1: none; s2: 36.0; s3: none; s4: none
- venue-standing-j1j2-steady-low-p10-k4 (vs venue-standing-j1j2-steady-low-p10: [0, 0, 1, 0, 0]): s0: none; s1: none; s2: none; s3: none; s4: none
- venue-standing-j1j2-steady-low-p10-k4-aligned (vs venue-standing-j1j2-steady-low-p10: [0, 0, 1, 0, 0]): s0: none; s1: none; s2: 36.0, 96.0; s3: none; s4: none
- venue-persist-plateau-k4 (vs venue-persist-plateau: [1, 0, 0, 0, 3, 0, 3, 0, 1, 1]): s0: 34.1, 94.1; s1: 31.6, 91.6; s2: 31.9, 91.9; s3: 33.5, 93.5; s4: 33.6, 93.6; s5: 33.0, 93.0; s6: 31.4; s7: 30.4; s8: 31.5; s9: 33.4
- venue-persist-plateau-k4-aligned (vs venue-persist-plateau: [0, 1, 0, 0, 0, 0, 0, 0, 0, 0]): s0: 34.0; s1: 32.0; s2: 32.0, 92.0; s3: 34.0, 94.0; s4: 35.0; s5: 32.5, 92.5; s6: 33.0, 93.0; s7: 31.5; s8: 31.0, 91.0; s9: 33.5, 93.5
- venue-steady-cold: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-steady-dip: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-steady-bursts: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-steady-bursts-hist15: s0: none; s1: none; s2: none; s3: none; s4: none
- school-steady-noise: s0: none; s1: none; s2: none; s3: none; s4: none
- school-spread-k1-per-report: s0: 32.5, 36.0, 62.0, 122.0; s1: 34.0, 38.5, 60.5, 120.5; s2: 34.5, 36.5, 60.0, 120.0; s3: 31.0, 35.5, 59.0; s4: 35.0, 37.5, 60.5, 120.5; s5: 31.0, 33.5, 59.0, 119.0; s6: 33.5, 35.0, 58.0, 118.0; s7: 30.0, 35.0, 58.0, 118.0; s8: 33.0, 37.0, 61.5; s9: 35.0, 38.0, 60.0
- school-spread-k4-per-report (vs school-spread-k1-per-report: [0, 2, 5, 2, 2, 6, 2, 6, 1, 5]): s0: 32.5, 35.9, 62.1, 122.1; s1: 30.6, 38.9, 60.5, 120.5; s2: 34.2, 35.1, 58.6; s3: 31.2, 33.2, 59.2; s4: 33.9, 37.4, 59.8, 119.8; s5: 31.5, 34.6, 61.9, 121.9; s6: 33.5, 36.8, 58.1, 118.1; s7: 32.1, 57.9, 61.2, 121.2; s8: 33.5, 36.8, 62.5, 122.5; s9: 33.4, 39.9, 59.2, 119.2
- school-relay-k1-per-report: s0: 41.0, 42.5, 50.5, 110.5; s1: 43.0, 48.5, 108.5, 168.5; s2: 41.0, 44.5, 46.0, 106.0, 166.0; s3: 41.5, 45.5, 46.0, 106.0, 166.0; s4: 43.5, 45.5, 48.5, 108.5, 168.5; s5: 41.0, 44.5, 47.0, 107.0, 167.0; s6: 40.0, 43.5, 46.5, 106.5, 166.5; s7: 41.5, 44.0, 49.0, 109.0, 169.0; s8: 41.5, 45.0, 50.0, 110.0, 170.0; s9: 42.5, 45.0, 49.5, 109.5, 169.5
- school-relay-k4-per-report (vs school-relay-k1-per-report: [2, 1, 0, 4, 0, 8, 4, 2, 6, 6]): s0: 42.4, 43.8, 50.1, 110.1; s1: 42.9, 43.6, 48.6, 108.6, 168.6; s2: 41.2, 44.4, 45.4, 105.4, 165.4; s3: 42.6, 44.4, 46.2, 106.2, 166.2; s4: 42.8, 45.2, 47.8, 107.8, 167.8; s5: 42.4, 44.8, 49.6, 109.6, 169.6; s6: 41.4, 44.8, 46.9, 106.9, 166.9; s7: 40.1, 44.2, 49.0, 109.0, 169.0; s8: 41.6, 44.5, 45.9, 105.9, 165.9; s9: 42.4, 45.1, 46.5, 106.5, 166.5
- school-simultaneous-spread-k1-per-report: s0: 29.5, 71.0, 95.5; s1: 28.5, 70.0, 98.0; s2: 30.5, 67.5, 97.0; s3: 26.5, 69.0, 98.0; s4: 28.0, 71.0, 131.0; s5: 28.5, 70.5, 130.5; s6: 29.0, 68.0, 99.0; s7: 27.5, 68.5, 96.5; s8: 28.5, 76.0, 95.5; s9: 29.5, 68.5, 99.0
- school-simultaneous-spread-k4-per-report (vs school-simultaneous-spread-k1-per-report: [4, 4, 2, 0, 2, 4, 0, 4, 4, 2]): s0: 29.2, 72.1, 97.6; s1: 28.0, 71.2, 95.9; s2: 30.4, 74.1, 97.0; s3: 27.4, 69.1, 97.4; s4: 28.5, 71.0, 97.2; s5: 29.6, 70.5, 96.1; s6: 29.2, 68.5, 98.6; s7: 28.5, 69.9, 97.9; s8: 29.6, 70.2, 95.2; s9: 29.6, 67.4, 99.4
- venue-fill-drain: s0: none; s1: none; s2: none; s3: none; s4: none
- ring-transfer: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-fill-drain-clean: s0: none
- ring-transfer-clean: s0: none
- venue-counterflow-surge: s0: none; s1: none; s2: none; s3: 36.0; s4: none; s5: none; s6: 38.5; s7: none; s8: none; s9: none
- venue-counterflow-sustained: s0: none; s1: none; s2: none; s3: 36.0, 96.0; s4: none; s5: none; s6: 38.5, 98.5; s7: none; s8: none; s9: none
- venue-counterflow-steady: s0: none; s1: none; s2: none; s3: none; s4: none
- venue-counterflow-steady-clean: s0: none

## Adopted direction changes per seed (minutes from t=0)

- venue-counterflow-surge: s0: none; s1: none; s2: none; s3: 36.0 e_j1_hallA:A_TO_B, 103.5 e_j1_hallA:BIDIRECTIONAL; s4: none; s5: none; s6: 38.5 e_j1_hallA:A_TO_B, 102.5 e_j1_hallA:BIDIRECTIONAL; s7: none; s8: none; s9: none
- venue-counterflow-sustained: s0: none; s1: none; s2: none; s3: 36.0 e_j1_hallA:A_TO_B; s4: none; s5: none; s6: 38.5 e_j1_hallA:A_TO_B, 98.5 e_j1_j2:B_TO_A, 158.5 e_j1_j2:BIDIRECTIONAL; s7: none; s8: none; s9: none
