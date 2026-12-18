# surge latency study: base, flow-floor-2, flow-floor-3

10 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | flow-floor-2 | flow-floor-3 |
|---|---|---|---|
| false fires: venue-standing-j1j2-steady-low-p10-k4-aligned | 3 | 1 | 0 |
| false fires: all scenarios | 3 | 1 | 0 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau-k4 | 10 | 0 | 12.4 [10.4-13.6] | 0/10 | 1.60 | 60.0 / 60.0 | 0.58 (10) | - |
| flow-floor-2 | venue-persist-plateau-k4 | 10 | 0 | 12.4 [10.4-13.6] | 0/10 | 1.60 | 60.0 / 60.0 | 0.58 (10) | - |
| flow-floor-3 | venue-persist-plateau-k4 | 10 | 0 | 12.4 [10.4-13.6] | 0/10 | 1.60 | 60.0 / 60.0 | 0.58 (10) | - |
| base | venue-persist-plateau-k4-aligned | 10 | 0 | 12.8 [11.0-14.0] | 0/10 | 1.60 | 60.0 / 60.0 | 0.66 (10) | - |
| flow-floor-2 | venue-persist-plateau-k4-aligned | 10 | 0 | 12.8 [11.0-14.0] | 0/10 | 1.60 | 60.0 / 60.0 | 0.66 (10) | - |
| flow-floor-3 | venue-persist-plateau-k4-aligned | 10 | 0 | 12.8 [11.0-14.0] | 0/10 | 1.60 | 60.0 / 60.0 | 0.66 (10) | - |
| base | venue-standing-j1j2-steady-low-p10-k4 | 10 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 227 (j1_j2 133) / 1874 (j1_j2 1874) / 0 (in_j1 0) of 67270 |
| flow-floor-2 | venue-standing-j1j2-steady-low-p10-k4 | 10 | 0 | - | - | 0.00 | - | - | 4820 (j1_j2 4749) / 106 (j1_hallA 31) / 1874 (j1_j2 1874) / 0 (in_j1 0) of 67270 |
| flow-floor-3 | venue-standing-j1j2-steady-low-p10-k4 | 10 | 0 | - | - | 0.00 | - | - | 12015 (j1_j2 9412) / 90 (j1_hallA 31) / 1874 (j1_j2 1874) / 0 (in_j1 0) of 67270 |
| base | venue-standing-j1j2-steady-low-p10-k4-aligned | 10 | 3 | - | - | 0.30 | 60.0 / 60.0 | 0.82 (2) | 0 (in_j1 0) / 449 (j1_j2 381) / 1767 (j1_j2 1767) / 3 (j1_j2 3) of 67480 |
| flow-floor-2 | venue-standing-j1j2-steady-low-p10-k4-aligned | 10 | 1 | - | - | 0.10 | - | - | 5216 (j1_j2 5209) / 244 (j1_j2 176) / 1809 (j1_j2 1809) / 1 (j1_j2 1) of 67480 |
| flow-floor-3 | venue-standing-j1j2-steady-low-p10-k4-aligned | 10 | 0 | - | - | 0.00 | - | - | 12069 (j1_j2 9580) / 63 (j1_hallB 25) / 1848 (j1_j2 1848) / 0 (in_j1 0) of 67480 |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | venue-persist-plateau-k4 | 10 | 12.4 | 0/10 | 12.3 | 1.4 | 6.4 | 12.3 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| base | venue-persist-plateau-k4-aligned | 10 | 12.8 | 0/10 | 12.5 | 1.5 | 6.5 | 12.5 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-2 | venue-persist-plateau-k4 | 10 | 12.4 | 0/10 | 12.3 | 1.4 | 6.4 | 12.3 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-2 | venue-persist-plateau-k4-aligned | 10 | 12.8 | 0/10 | 12.5 | 1.5 | 6.5 | 12.5 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-persist-plateau-k4 | 10 | 12.4 | 0/10 | 12.3 | 1.4 | 6.4 | 12.3 | surge 10 | delta 10 | 0.0 | - | 0.00 |
| flow-floor-3 | venue-persist-plateau-k4-aligned | 10 | 12.8 | 0/10 | 12.5 | 1.5 | 6.5 | 12.5 | surge 10 | delta 10 | 0.0 | - | 0.00 |
