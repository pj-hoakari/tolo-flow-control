# surge latency study: base, noise-gate-0.6, noise-gate-0.7, share-gate-0.35, share-gate-0.5

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | noise-gate-0.6 | noise-gate-0.7 | share-gate-0.35 | share-gate-0.5 |
|---|---|---|---|---|---|
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 2 | 2 | 0 | 0 |
| false fires: all scenarios | 8 | 2 | 2 | 0 | 0 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| noise-gate-0.6 | venue-standing-j1j2-steady-low-p10 | 20 | 2 | - | - | 0.10 | 60.0 / 60.0 | - | 28686 (hallA_j2 4609) / 32 (j1_j2 30) / 921 (j1_j2 921) / 2 (j1_j2 2) of 33740 |
| noise-gate-0.7 | venue-standing-j1j2-steady-low-p10 | 20 | 2 | - | - | 0.10 | 60.0 / 60.0 | - | 22771 (j1_j2 4383) / 36 (j1_j2 30) / 921 (j1_j2 921) / 2 (j1_j2 2) of 33740 |
| share-gate-0.35 | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 10475 (j1_j2 4820) / 10 (hallA_j2 5) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| share-gate-0.5 | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 20052 (j1_j2 4820) / 5 (hallA_j2 5) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
