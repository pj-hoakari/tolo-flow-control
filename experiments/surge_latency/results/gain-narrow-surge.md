# narrow-edge surge under gain

| variant | scenario | runs | false fires | delay median [p10-p90] | miss | fires/run | refire min / median | first-fire RI spread (n) | steady edge-cycles: surge skipped / surge / established / both (worst edge) |
|---|---|---|---|---|---|---|---|---|---|
| base | probe-narrow-surge-low-p10 | 10 | 0 | 11.8 [6.0-17.0] | 0/10 | 1.00 | - | 1.27 (10) | - |
| base@g0.6 | probe-narrow-surge-low-p10 | 10 | 0 | 11.0 [6.0-16.0] | 0/10 | 1.00 | - | 1.17 (10) | - |
| base@g0.8 | probe-narrow-surge-low-p10 | 10 | 0 | 9.8 [6.0-14.5] | 0/10 | 1.00 | - | 1.23 (10) | - |
| base@g1.5 | probe-narrow-surge-low-p10 | 10 | 0 | 10.0 [6.0-13.5] | 0/10 | 1.00 | - | 0.29 (10) | - |
| flow-floor-3 | probe-narrow-surge-low-p10 | 10 | 0 | 16.0 [12.0-17.0] | 1/10 | 0.90 | - | 1.78 (9) | - |
| flow-floor-3@g0.6 | probe-narrow-surge-low-p10 | 10 | 0 | 25.2 [18.5-26.0] | 4/10 | 0.60 | - | 0.82 (6) | - |
| flow-floor-3@g0.8 | probe-narrow-surge-low-p10 | 10 | 0 | 19.0 [15.0-19.5] | 3/10 | 0.70 | - | 0.54 (7) | - |
| flow-floor-3@g1.5 | probe-narrow-surge-low-p10 | 10 | 0 | 10.0 [7.5-13.5] | 0/10 | 1.00 | - | 0.90 (10) | - |
| base | probe-narrow-surge-low-p5 | 10 | 0 | 11.8 [7.0-15.5] | 0/10 | 1.00 | - | 0.14 (10) | - |
| base@g0.6 | probe-narrow-surge-low-p5 | 10 | 0 | 10.0 [6.0-17.5] | 0/10 | 1.00 | - | 0.95 (10) | - |
| base@g0.8 | probe-narrow-surge-low-p5 | 10 | 0 | 10.8 [6.0-17.5] | 0/10 | 1.00 | - | 0.03 (10) | - |
| base@g1.5 | probe-narrow-surge-low-p5 | 10 | 0 | 10.2 [7.5-16.0] | 0/10 | 1.00 | - | 0.42 (10) | - |
| flow-floor-3 | probe-narrow-surge-low-p5 | 10 | 0 | 16.0 [14.0-18.0] | 0/10 | 1.00 | - | 0.23 (10) | - |
| flow-floor-3@g0.6 | probe-narrow-surge-low-p5 | 10 | 0 | 25.2 [21.0-26.5] | 4/10 | 0.60 | - | 0.29 (6) | - |
| flow-floor-3@g0.8 | probe-narrow-surge-low-p5 | 10 | 0 | 20.0 [17.0-23.5] | 1/10 | 0.90 | - | 0.01 (9) | - |
| flow-floor-3@g1.5 | probe-narrow-surge-low-p5 | 10 | 0 | 11.0 [7.5-16.0] | 0/10 | 1.00 | - | 0.01 (10) | - |
| base | probe-narrow-surge-p5 | 10 | 0 | 12.2 [8.0-14.0] | 0/10 | 1.00 | - | 0.02 (10) | - |
| base@g0.6 | probe-narrow-surge-p5 | 10 | 0 | 10.8 [8.0-14.0] | 0/10 | 1.00 | - | 0.12 (10) | - |
| base@g0.8 | probe-narrow-surge-p5 | 10 | 0 | 11.5 [8.0-13.0] | 0/10 | 1.00 | - | 0.00 (10) | - |
| base@g1.5 | probe-narrow-surge-p5 | 10 | 0 | 11.2 [7.5-13.0] | 0/10 | 1.00 | - | 0.33 (10) | - |
| flow-floor-3 | probe-narrow-surge-p5 | 10 | 0 | 12.2 [8.0-14.0] | 0/10 | 1.00 | - | 0.02 (10) | - |
| flow-floor-3@g0.6 | probe-narrow-surge-p5 | 10 | 0 | 11.0 [8.0-14.0] | 0/10 | 1.00 | - | 0.12 (10) | - |
| flow-floor-3@g0.8 | probe-narrow-surge-p5 | 10 | 0 | 11.5 [8.0-13.0] | 0/10 | 1.00 | - | 0.00 (10) | - |
| flow-floor-3@g1.5 | probe-narrow-surge-p5 | 10 | 0 | 11.2 [7.5-13.0] | 0/10 | 1.00 | - | 0.33 (10) | - |
