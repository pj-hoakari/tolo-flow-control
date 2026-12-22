# surge latency study: base, surge-hold-1, surge-hold-2, surge-hold-3, surge-hold-4, theta-6, theta-7, residual-floor-resolution-1.5se, residual-floor-resolution-2se

20 seeds per scenario. Times are minutes from the onset. Delay cells are median [p10-p90] over the runs that fired.

## Summary

| row | base | surge-hold-1 | surge-hold-2 | surge-hold-3 | surge-hold-4 | theta-6 | theta-7 | residual-floor-resolution-1.5se | residual-floor-resolution-2se |
|---|---|---|---|---|---|---|---|---|---|
| false fires: venue-standing-j1j2-steady-low-p10 | 8 | 4 | 4 | 3 | 3 | 4 | 3 | 0 | 0 |
| false fires: all scenarios | 8 | 4 | 4 | 3 | 3 | 4 | 3 | 0 | 0 |

## Comparison

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | venue-standing-j1j2-steady-low-p10 | 20 | 8 | - | - | 0.40 | 60.0 / 60.0 | 1.42 (7) | 0 (in_j1 0) / 203 (j1_j2 178) / 858 (j1_j2 858) / 10 (j1_j2 10) of 33740 |
| residual-floor-resolution-1.5se | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| residual-floor-resolution-2se | venue-standing-j1j2-steady-low-p10 | 20 | 0 | - | - | 0.00 | - | - | 0 (in_j1 0) / 0 (in_j1 0) / 941 (j1_j2 941) / 0 (in_j1 0) of 33740 |
| surge-hold-1 | venue-standing-j1j2-steady-low-p10 | 20 | 4 | - | - | 0.20 | - | 0.13 (4) | 0 (in_j1 0) / 141 (j1_j2 130) / 902 (j1_j2 902) / 5 (j1_j2 5) of 33740 |
| surge-hold-2 | venue-standing-j1j2-steady-low-p10 | 20 | 4 | - | - | 0.20 | 60.0 / 60.0 | 0.04 (2) | 0 (in_j1 0) / 110 (j1_j2 102) / 907 (j1_j2 907) / 4 (j1_j2 4) of 33740 |
| surge-hold-3 | venue-standing-j1j2-steady-low-p10 | 20 | 3 | - | - | 0.15 | 60.0 / 60.0 | - | 0 (in_j1 0) / 98 (j1_j2 91) / 919 (j1_j2 919) / 3 (j1_j2 3) of 33740 |
| surge-hold-4 | venue-standing-j1j2-steady-low-p10 | 20 | 3 | - | - | 0.15 | 60.0 / 60.0 | - | 0 (in_j1 0) / 86 (j1_j2 79) / 925 (j1_j2 925) / 3 (j1_j2 3) of 33740 |
| theta-6 | venue-standing-j1j2-steady-low-p10 | 20 | 4 | - | - | 0.20 | 60.0 / 60.0 | 1.32 (3) | 0 (in_j1 0) / 82 (j1_j2 82) / 903 (j1_j2 903) / 4 (j1_j2 4) of 33740 |
| theta-7 | venue-standing-j1j2-steady-low-p10 | 20 | 3 | - | - | 0.15 | 60.0 / 60.0 | 0.26 (2) | 0 (in_j1 0) / 40 (j1_j2 40) / 913 (j1_j2 913) / 3 (j1_j2 3) of 33740 |

## Attribution

| variant | scenario | runs | fire (median) | miss | surge first on | (a) first on | (a) established first | (a) and surge first together | last true at fire | (a) last part | (a) restarts before the run that fired (median) | miss reasons | skipped share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
