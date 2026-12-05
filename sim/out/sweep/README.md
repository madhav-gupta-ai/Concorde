# Sweep over the number of users

Written by `python sim/sweep_n.py`. Do not edit by hand; the notes at the end come from the `NOTES` list in the script.

## Parameters

- K = 150 rounds, C = 3.0 (clipping norm), T = 1 x n steps per round, delta = 1e-06: the values of `sim/experiment.py` and `sim/concorde_sim.py`.
- sigma: the repository has no single default. (1.0, 2.0, 4.0, 8.0) are used throughout (the values of the demo loop in `concorde_sim.py`).
- n: (50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000).
- Monte Carlo: 20000 walks per setting, seed 20261203. Neighbouring datasets replace one user's data.
- A user contributes at every visit; a contribution is fixed before the round and does not depend on the token inside the round.

## How to read the numbers

- `eps` is the smallest eps with the Monte Carlo average of Delta(eps; mu(W)) at most delta. It is an estimate of the bound of Theorem A, not a certified value: at delta = 1e-6 a few rare walks carry the average. `eps_low` and `eps_high` move the average by 1.96 standard errors; the standard error is itself estimated from the same walks and is too small when the rare walks were not sampled.
- "Provably private" refers to E1 to E3 only, and there to the summation under Theorem A (the team's own statement, honest-but-curious participants). E4 is per block. E5 is illustrative, not a guarantee.
- The accuracy in E2 is measured on generated ratings (`make_data`), not on real ones.

## Curves

- **local DP**: every noisy contribution is seen on its own; R = number of visits of the target.
- **outsider**: sees only the K released sums (m = 0).
- **one participant**: one curious user, who sees the token each time it visits them (m = 1).
- **coalition of 10**: ten users pooling what they see; a shrinking share of the network as n grows.
- **coalition of x%**: m = max(1, round(x% of n)) users; for small n the real share is larger (column `fraction_actual`).
- **trusted server**: an operator sums the exact contributions and adds the same total noise once; assumes every user contributes exactly T/n times a round.

## Sanity checks

E[R per round], sampled against the formula (z = difference in standard errors):

| n | m | sampled | standard error | formula | z |
|---|---|---|---|---|---|
| 50 | 0 | 0.0395533 | 3.7e-05 | 0.0396 | -1.25 |
| 100 | 0 | 0.0198886 | 1.9e-05 | 0.0199 | -0.60 |
| 200 | 0 | 0.00997953 | 9.5e-06 | 0.009975 | +0.48 |
| 500 | 0 | 0.00399821 | 3.8e-06 | 0.003996 | +0.58 |
| 1000 | 0 | 0.0019979 | 1.9e-06 | 0.001999 | -0.58 |
| 2000 | 0 | 0.000998879 | 9.6e-07 | 0.00099975 | -0.91 |
| 5000 | 0 | 0.000399501 | 3.8e-07 | 0.00039996 | -1.20 |
| 10000 | 0 | 0.000200112 | 1.9e-07 | 0.00019999 | +0.63 |
| 20000 | 0 | 0.000100123 | 9.6e-08 | 9.99975e-05 | +1.30 |
| 50000 | 0 | 4.00678e-05 | 3.8e-08 | 3.99996e-05 | +1.78 |
| 100000 | 0 | 1.99919e-05 | 1.9e-08 | 1.99999e-05 | -0.42 |
| 50 | 1 | 0.0592867 | 5.9e-05 | 0.0592 | +1.47 |
| 50 | 2 | 0.0785843 | 7.7e-05 | 0.0788 | -2.81 |
| 50 | 5 | 0.137416 | 0.00012 | 0.1376 | -1.48 |
| 50 | 10 | 0.235548 | 0.00019 | 0.2356 | -0.27 |
| 100 | 1 | 0.0298498 | 3.1e-05 | 0.0298 | +1.61 |
| 100 | 5 | 0.0694265 | 6.9e-05 | 0.0694 | +0.38 |
| 100 | 10 | 0.118936 | 0.00011 | 0.1189 | +0.33 |
| 200 | 1 | 0.0149452 | 1.6e-05 | 0.01495 | -0.30 |
| 200 | 2 | 0.0199145 | 2.2e-05 | 0.019925 | -0.48 |
| 200 | 10 | 0.0597215 | 6e-05 | 0.059725 | -0.06 |
| 200 | 20 | 0.10938 | 0.0001 | 0.109475 | -0.94 |
| 500 | 1 | 0.00598705 | 6.8e-06 | 0.005992 | -0.73 |
| 500 | 5 | 0.0139846 | 1.6e-05 | 0.013976 | +0.53 |
| 500 | 10 | 0.023971 | 2.7e-05 | 0.023956 | +0.56 |
| 500 | 25 | 0.0539197 | 5.5e-05 | 0.053896 | +0.43 |
| 500 | 50 | 0.103871 | 9.6e-05 | 0.103796 | +0.78 |
| 1000 | 1 | 0.00299794 | 3.4e-06 | 0.002998 | -0.02 |
| 1000 | 10 | 0.0119999 | 1.4e-05 | 0.011989 | +0.75 |
| 1000 | 50 | 0.0519835 | 5.3e-05 | 0.051949 | +0.65 |
| 1000 | 100 | 0.101706 | 9.4e-05 | 0.101899 | -2.06 |
| 2000 | 1 | 0.00150019 | 1.8e-06 | 0.0014995 | +0.39 |
| 2000 | 2 | 0.00200136 | 2.7e-06 | 0.00199925 | +0.79 |
| 2000 | 10 | 0.00599903 | 7.7e-06 | 0.00599725 | +0.23 |
| 2000 | 20 | 0.0109896 | 1.3e-05 | 0.0109947 | -0.38 |
| 2000 | 100 | 0.0509938 | 5.2e-05 | 0.0509747 | +0.37 |
| 2000 | 200 | 0.101118 | 9.3e-05 | 0.10095 | +1.80 |
| 5000 | 1 | 0.000599565 | 7.9e-07 | 0.00059992 | -0.45 |
| 5000 | 5 | 0.00139822 | 2e-06 | 0.00139976 | -0.79 |
| 5000 | 10 | 0.00240066 | 3.3e-06 | 0.00239956 | +0.34 |
| 5000 | 50 | 0.0103958 | 1.3e-05 | 0.010398 | -0.17 |
| 5000 | 250 | 0.0503236 | 5.2e-05 | 0.05039 | -1.29 |
| 5000 | 500 | 0.10025 | 9.3e-05 | 0.10038 | -1.40 |
| 10000 | 1 | 0.000299741 | 3.4e-07 | 0.00029998 | -0.70 |
| 10000 | 10 | 0.00119739 | 1.6e-06 | 0.00119989 | -1.55 |
| 10000 | 100 | 0.0102019 | 1.3e-05 | 0.010199 | +0.23 |
| 10000 | 500 | 0.0501891 | 5.1e-05 | 0.050195 | -0.12 |
| 10000 | 1000 | 0.100176 | 9.3e-05 | 0.10019 | -0.16 |
| 20000 | 1 | 0.000149665 | 1.9e-07 | 0.000149995 | -1.77 |
| 20000 | 10 | 0.000600527 | 9.7e-07 | 0.000599973 | +0.57 |
| 20000 | 20 | 0.00110073 | 1.6e-06 | 0.00109995 | +0.50 |
| 20000 | 200 | 0.0100753 | 1.2e-05 | 0.0100995 | -1.95 |
| 20000 | 1000 | 0.0500069 | 5.1e-05 | 0.0500975 | -1.77 |
| 20000 | 2000 | 0.100161 | 9.3e-05 | 0.100095 | +0.71 |
| 50000 | 1 | 5.98848e-05 | 7e-08 | 5.99992e-05 | -1.64 |
| 50000 | 10 | 0.000240175 | 4e-07 | 0.000239996 | +0.45 |
| 50000 | 50 | 0.0010394 | 1.6e-06 | 0.00103998 | -0.37 |
| 50000 | 500 | 0.01006 | 1.3e-05 | 0.0100398 | +1.61 |
| 50000 | 2500 | 0.0499943 | 5.1e-05 | 0.050039 | -0.87 |
| 50000 | 5000 | 0.0999728 | 9.2e-05 | 0.100038 | -0.71 |
| 100000 | 1 | 3.00184e-05 | 3.5e-08 | 2.99998e-05 | +0.53 |
| 100000 | 10 | 0.000119657 | 1.7e-07 | 0.000119999 | -2.00 |
| 100000 | 100 | 0.00102253 | 1.6e-06 | 0.00101999 | +1.57 |
| 100000 | 1000 | 0.0100086 | 1.2e-05 | 0.0100199 | -0.91 |
| 100000 | 5000 | 0.0499987 | 5.1e-05 | 0.0500195 | -0.41 |
| 100000 | 10000 | 0.0999786 | 9.2e-05 | 0.100019 | -0.44 |

66 checks; largest |z| = 2.81; 0 beyond 3 standard errors.

Monte Carlo eps against the law computed without sampling by `sim/accountant.py` (only where that law was already cached):

| n | m | sigma | eps, Monte Carlo (low to high) | eps, accountant |
|---|---|---|---|---|
| 500 | 0 | 1 | 36 (35.9 to 36.2) | 36 |
| 500 | 0 | 2 | 14.2 (14.2 to 14.3) | 14.2 |
| 500 | 0 | 4 | 6.14 (6.13 to 6.15) | 6.14 |
| 500 | 0 | 8 | 2.79 (2.78 to 2.79) | 2.78 |
| 500 | 1 | 1 | 61.5 (59.9 to 62.5) | 65.1 |
| 500 | 1 | 2 | 21.6 (21.1 to 22) | 22.1 |
| 500 | 1 | 4 | 8.52 (8.36 to 8.65) | 8.61 |
| 500 | 1 | 8 | 3.69 (3.64 to 3.72) | 3.71 |
| 1000 | 0 | 1 | 22.4 (22.3 to 22.5) | 22.3 |
| 1000 | 0 | 2 | 9.28 (9.26 to 9.3) | 9.27 |
| 1000 | 0 | 4 | 4.12 (4.11 to 4.13) | 4.12 |
| 1000 | 0 | 8 | 1.9 (1.89 to 1.9) | 1.9 |
| 1000 | 1 | 1 | 45.5 (41.6 to 46.9) | 47.1 |
| 1000 | 1 | 2 | 15.9 (14.3 to 16.5) | 16.3 |
| 1000 | 1 | 4 | 6.13 (5.66 to 6.41) | 6.28 |
| 1000 | 1 | 8 | 2.6 (2.49 to 2.7) | 2.65 |
| 2000 | 0 | 1 | 14.2 (14.2 to 14.3) | 14.2 |
| 2000 | 0 | 2 | 6.13 (6.12 to 6.14) | 6.14 |
| 2000 | 0 | 4 | 2.78 (2.78 to 2.79) | 2.79 |
| 2000 | 0 | 8 | 1.3 (1.3 to 1.3) | 1.3 |
| 2000 | 1 | 1 | 34.1 (18.8 to 36.8) | 37.2 |
| 2000 | 1 | 2 | 11.5 (7.79 to 12.7) | 12.7 |
| 2000 | 1 | 4 | 4.33 (3.56 to 4.84) | 4.77 |
| 2000 | 1 | 8 | 1.81 (1.66 to 1.98) | 1.94 |

## E1: eps against n, sigma = 1

| n | local DP | outsider | one participant | coalition of 10 | coalition of 5% | trusted server |
|---|---|---|---|---|---|---|
| 50 | 3.85e+03 (3.6e+03 to 3.88e+03) | 223 (217 to 226) | 324 (316 to 328) | 1.08e+03 (991 to 1.1e+03) | 429 (393 to 437) | 103 (103 to 103) |
| 100 | 3.75e+03 (3.67e+03 to 3.78e+03) | 122 (121 to 123) | 197 (165 to 204) | 605 (572 to 614) | 368 (359 to 372) | 61.2 (61.2 to 61.2) |
| 200 | 3.75e+03 (3.65e+03 to 3.78e+03) | 71 (69.9 to 71.9) | 114 (101 to 118) | 337 (314 to 343) | 337 (314 to 343) | 37.5 (37.5 to 37.5) |
| 500 | 3.72e+03 (3.68e+03 to 3.74e+03) | 36 (35.9 to 36.2) | 61.5 (59.9 to 62.5) | 163 (158 to 166) | 301 (293 to 305) | 20.4 (20.4 to 20.4) |
| 1000 | 3.76e+03 (3.7e+03 to 3.78e+03) | 22.4 (22.3 to 22.5) | 45.5 (41.6 to 46.9) | 100 (96.1 to 102) | 301 (270 to 309) | 13.2 (13.2 to 13.2) |
| 2000 | 3.83e+03 (3.65e+03 to 3.87e+03) | 14.2 (14.2 to 14.3) | 34.1 (18.8 to 36.8) | 71 (58.7 to 74.8) | 299 (266 to 308) | 8.69 (8.69 to 8.69) |
| 5000 | 3.83e+03 (3.63e+03 to 3.86e+03) | 8.1 (8.09 to 8.12) | 31.8 (9.89 to 34.4) | 45.3 (40.1 to 47.2) | 288 (278 to 292) | 5.11 (5.11 to 5.11) |
| 10000 | 4.18e+03 (3.64e+03 to 4.22e+03) | 5.4 (5.39 to 5.41) | 7.93 (7.35 to 8.32) | 34.2 (18.4 to 37) | 279 (275 to 282) | 3.45 (3.45 to 3.45) |
| 20000 | 3.76e+03 (3.71e+03 to 3.77e+03) | 3.63 (3.63 to 3.64) | 7.99 (4.38 to 9.07) | 32.1 (13.9 to 34.8) | 281 (277 to 283) | 2.35 (2.35 to 2.35) |
| 50000 | 3.9e+03 (3.62e+03 to 3.94e+03) | 2.18 (2.17 to 2.18) | 3.19 (2.8 to 3.51) | 17.7 (6.72 to 19.6) | 286 (280 to 289) | 1.43 (1.43 to 1.43) |
| 100000 | 3.78e+03 (3.66e+03 to 3.81e+03) | 1.48 (1.48 to 1.49) | 2.02 (1.94 to 2.09) | 7.23 (4.26 to 8.11) | 283 (277 to 286) | 0.98 (0.98 to 0.98) |

## E1: eps against n, sigma = 2

| n | local DP | outsider | one participant | coalition of 10 | coalition of 5% | trusted server |
|---|---|---|---|---|---|---|
| 50 | 1.01e+03 (968 to 1.02e+03) | 70.5 (69.7 to 71.1) | 98.9 (97.7 to 99.7) | 299 (287 to 304) | 125 (121 to 128) | 37.5 (37.5 to 37.5) |
| 100 | 999 (990 to 1.01e+03) | 42 (41.8 to 42.1) | 59.9 (56.8 to 62.1) | 173 (169 to 176) | 111 (110 to 112) | 23.6 (23.6 to 23.6) |
| 200 | 997 (985 to 1e+03) | 25.9 (25.8 to 26) | 37.1 (35.9 to 38) | 101 (98.3 to 102) | 101 (98.3 to 102) | 15.2 (15.2 to 15.2) |
| 500 | 993 (985 to 998) | 14.2 (14.2 to 14.3) | 21.6 (21.1 to 22) | 52.5 (51.6 to 53.1) | 92.5 (91.4 to 93.3) | 8.69 (8.69 to 8.69) |
| 1000 | 1e+03 (993 to 1.01e+03) | 9.28 (9.26 to 9.3) | 15.9 (14.3 to 16.5) | 33.6 (32.9 to 34.2) | 90.3 (87.6 to 92.1) | 5.8 (5.8 to 5.8) |
| 2000 | 1.01e+03 (984 to 1.02e+03) | 6.13 (6.12 to 6.14) | 11.5 (7.79 to 12.7) | 23.7 (22 to 24.8) | 89.6 (86.7 to 91.6) | 3.91 (3.91 to 3.91) |
| 5000 | 1.01e+03 (981 to 1.02e+03) | 3.63 (3.62 to 3.63) | 10.6 (4.14 to 12) | 15.8 (14.3 to 16.5) | 88.2 (86.8 to 89.2) | 2.35 (2.35 to 2.35) |
| 10000 | 1.09e+03 (950 to 1.11e+03) | 2.46 (2.46 to 2.47) | 3.35 (3.23 to 3.45) | 11.5 (7.38 to 12.8) | 86.8 (86.1 to 87.4) | 1.61 (1.61 to 1.61) |
| 20000 | 1e+03 (993 to 1.01e+03) | 1.68 (1.68 to 1.68) | 3 (2.07 to 3.5) | 10.7 (5.35 to 12.1) | 87.1 (86.3 to 87.8) | 1.11 (1.11 to 1.11) |
| 50000 | 1.02e+03 (969 to 1.04e+03) | 1.02 (1.02 to 1.02) | 1.39 (1.31 to 1.48) | 6.19 (2.89 to 7.13) | 87.9 (86.7 to 88.7) | 0.675 (0.675 to 0.675) |
| 100000 | 1e+03 (990 to 1.01e+03) | 0.7 (0.699 to 0.701) | 0.92 (0.9 to 0.941) | 2.79 (1.98 to 3.18) | 87.5 (86.6 to 88.2) | 0.466 (0.466 to 0.466) |

## E1: eps against n, sigma = 4

| n | local DP | outsider | one participant | coalition of 10 | coalition of 5% | trusted server |
|---|---|---|---|---|---|---|
| 50 | 285 (282 to 287) | 25.7 (25.6 to 25.8) | 34.5 (34.3 to 34.7) | 92.4 (91.5 to 93.1) | 42.1 (41.7 to 42.5) | 15.2 (15.2 to 15.2) |
| 100 | 285 (284 to 286) | 16.3 (16.3 to 16.4) | 21.9 (21.6 to 22.1) | 56.4 (55.9 to 56.8) | 38.5 (38.3 to 38.7) | 9.93 (9.93 to 9.93) |
| 200 | 285 (283 to 286) | 10.6 (10.6 to 10.6) | 14.2 (14.1 to 14.3) | 34.9 (34.6 to 35.1) | 34.9 (34.6 to 35.1) | 6.6 (6.6 to 6.6) |
| 500 | 284 (283 to 285) | 6.14 (6.13 to 6.15) | 8.52 (8.36 to 8.65) | 19.4 (19.3 to 19.6) | 32.5 (32.4 to 32.7) | 3.91 (3.91 to 3.91) |
| 1000 | 286 (284 to 287) | 4.12 (4.11 to 4.13) | 6.13 (5.66 to 6.41) | 12.9 (12.8 to 13.1) | 31.7 (31.4 to 31.9) | 2.66 (2.66 to 2.66) |
| 2000 | 286 (284 to 288) | 2.78 (2.78 to 2.79) | 4.33 (3.56 to 4.84) | 9.16 (8.87 to 9.4) | 31.4 (31.2 to 31.7) | 1.82 (1.82 to 1.82) |
| 5000 | 286 (284 to 288) | 1.68 (1.68 to 1.68) | 3.83 (1.96 to 4.52) | 6.12 (5.61 to 6.4) | 31.1 (30.9 to 31.3) | 1.11 (1.11 to 1.11) |
| 10000 | 296 (276 to 304) | 1.15 (1.15 to 1.15) | 1.51 (1.48 to 1.54) | 4.29 (3.33 to 4.84) | 30.9 (30.7 to 31) | 0.761 (0.761 to 0.761) |
| 20000 | 286 (284 to 287) | 0.791 (0.79 to 0.792) | 1.21 (0.989 to 1.42) | 3.95 (2.4 to 4.57) | 30.9 (30.7 to 31) | 0.525 (0.525 to 0.525) |
| 50000 | 287 (283 to 290) | 0.483 (0.482 to 0.483) | 0.635 (0.614 to 0.658) | 2.33 (1.36 to 2.79) | 31 (30.8 to 31.1) | 0.322 (0.322 to 0.322) |
| 100000 | 286 (284 to 287) | 0.332 (0.332 to 0.333) | 0.43 (0.423 to 0.436) | 1.14 (0.927 to 1.31) | 31 (30.8 to 31.1) | 0.222 (0.222 to 0.222) |

## E1: eps against n, sigma = 8

| n | local DP | outsider | one participant | coalition of 10 | coalition of 5% | trusted server |
|---|---|---|---|---|---|---|
| 50 | 90.9 (90.7 to 91.1) | 10.5 (10.5 to 10.6) | 13.7 (13.6 to 13.7) | 33 (32.9 to 33.1) | 16.3 (16.3 to 16.4) | 6.6 (6.6 to 6.6) |
| 100 | 91.1 (90.9 to 91.2) | 6.97 (6.96 to 6.98) | 9.02 (8.98 to 9.06) | 21.2 (21.1 to 21.2) | 15.1 (15.1 to 15.1) | 4.44 (4.44 to 4.44) |
| 200 | 91 (90.8 to 91.1) | 4.67 (4.66 to 4.68) | 6.05 (6.02 to 6.08) | 13.8 (13.7 to 13.8) | 13.8 (13.7 to 13.8) | 3.01 (3.01 to 3.01) |
| 500 | 91 (90.8 to 91.1) | 2.79 (2.78 to 2.79) | 3.69 (3.64 to 3.72) | 8.07 (8.03 to 8.1) | 12.9 (12.9 to 13) | 1.82 (1.82 to 1.82) |
| 1000 | 91.2 (91 to 91.4) | 1.9 (1.89 to 1.9) | 2.6 (2.49 to 2.7) | 5.5 (5.47 to 5.54) | 12.6 (12.6 to 12.7) | 1.25 (1.25 to 1.25) |
| 2000 | 91.1 (90.8 to 91.3) | 1.3 (1.3 to 1.3) | 1.81 (1.66 to 1.98) | 3.9 (3.83 to 3.96) | 12.5 (12.5 to 12.6) | 0.858 (0.858 to 0.858) |
| 5000 | 91.1 (90.9 to 91.3) | 0.79 (0.789 to 0.791) | 1.46 (0.949 to 1.8) | 2.56 (2.39 to 2.67) | 12.4 (12.4 to 12.5) | 0.525 (0.525 to 0.525) |
| 10000 | 91.6 (90.7 to 92.4) | 0.544 (0.543 to 0.545) | 0.702 (0.694 to 0.71) | 1.77 (1.54 to 1.96) | 12.4 (12.3 to 12.4) | 0.362 (0.362 to 0.362) |
| 20000 | 91.2 (90.9 to 91.3) | 0.375 (0.375 to 0.376) | 0.522 (0.472 to 0.593) | 1.57 (1.11 to 1.84) | 12.4 (12.3 to 12.4) | 0.25 (0.25 to 0.25) |
| 50000 | 91 (90.7 to 91.3) | 0.229 (0.229 to 0.23) | 0.296 (0.29 to 0.303) | 0.929 (0.646 to 1.13) | 12.4 (12.3 to 12.4) | 0.153 (0.153 to 0.153) |
| 100000 | 91.1 (90.9 to 91.3) | 0.158 (0.158 to 0.158) | 0.202 (0.2 to 0.204) | 0.491 (0.436 to 0.552) | 12.4 (12.3 to 12.4) | 0.106 (0.106 to 0.106) |

## E2: sigma needed for eps = 1, and what it costs

Agreement = share of notes with the same shown / not shown decision as the noise-free run (mean of 3 noise seeds); chance = the agreement if nothing were shown. Relative RMSE of the sum = noise norm over the norm of the exact round sum, median over rounds.

| n | setting | sigma | agreement | chance | kept of shown | wrongly shown | relative RMSE of the sum |
|---|---|---|---|---|---|---|---|
| 50 | local DP | 315 | 0.828 | 0.833 | [0, 0, 0] of 10 | [0, 0, 1] | 1.19e+03 |
| 50 | one participant | 78.6 | 0.833 | 0.833 | [0, 0, 0] of 10 | [0, 0, 0] | 296 |
| 50 | trusted server | 43.9 | 0.828 | 0.833 | [0, 0, 0] of 10 | [1, 0, 0] | 166 |
| 100 | local DP | 315 | 0.806 | 0.817 | [0, 0, 0] of 11 | [0, 0, 2] | 863 |
| 100 | one participant | 56 | 0.806 | 0.817 | [0, 0, 0] of 11 | [1, 0, 1] | 154 |
| 100 | trusted server | 31 | 0.811 | 0.817 | [1, 0, 1] of 11 | [2, 1, 0] | 85.2 |
| 200 | local DP | 315 | 0.728 | 0.733 | [0, 0, 0] of 16 | [0, 0, 1] | 573 |
| 200 | one participant | 39.8 | 0.728 | 0.733 | [0, 1, 0] of 16 | [2, 0, 0] | 72.6 |
| 200 | trusted server | 22 | 0.700 | 0.733 | [1, 1, 0] of 16 | [1, 4, 3] | 40 |
| 500 | local DP | 315 | 0.683 | 0.683 | [0, 0, 0] of 19 | [0, 0, 0] | 377 |
| 500 | one participant | 25.6 | 0.661 | 0.683 | [1, 1, 1] of 19 | [3, 2, 2] | 30.6 |
| 500 | trusted server | 13.9 | 0.683 | 0.683 | [3, 0, 1] of 19 | [1, 1, 2] | 16.6 |
| 1000 | local DP | 315 | 0.800 | 0.800 | [0, 0, 0] of 12 | [0, 0, 0] | 281 |
| 1000 | one participant | 18.5 | 0.772 | 0.800 | [2, 0, 0] of 12 | [2, 2, 3] | 16.5 |
| 1000 | trusted server | 9.82 | 0.750 | 0.800 | [1, 0, 1] of 12 | [1, 5, 5] | 8.78 |
| 2000 | local DP | 315 | 0.794 | 0.800 | [0, 0, 0] of 12 | [1, 0, 0] | 215 |
| 2000 | one participant | 13.4 | 0.761 | 0.800 | [1, 1, 1] of 12 | [2, 6, 2] | 9.12 |
| 2000 | trusted server | 6.94 | 0.772 | 0.800 | [1, 1, 2] of 12 | [1, 5, 3] | 4.73 |
| 5000 | local DP | 315 | 0.700 | 0.717 | [1, 0, 0] of 17 | [1, 2, 1] | 128 |
| 5000 | one participant | 10.6 | 0.739 | 0.717 | [4, 1, 6] of 17 | [3, 1, 3] | 4.3 |
| 5000 | trusted server | 4.39 | 0.867 | 0.717 | [7, 11, 9] of 17 | [0, 0, 0] | 1.78 |
| 10000 | local DP | 315 | 0.761 | 0.767 | [1, 1, 0] of 14 | [2, 0, 1] | 90.7 |
| 10000 | one participant | 5.8 | 0.933 | 0.767 | [10, 10, 10] of 14 | [0, 0, 0] | 1.67 |
| 10000 | trusted server | 3.1 | 0.983 | 0.767 | [13, 14, 12] of 14 | [0, 0, 0] | 0.895 |
| 20000 | local DP | 315 | 0.733 | 0.750 | [0, 1, 0] of 15 | [1, 2, 1] | 65.5 |
| 20000 | one participant | 4.66 | 0.994 | 0.750 | [15, 14, 15] of 15 | [0, 0, 0] | 0.97 |
| 20000 | trusted server | 2.2 | 1.000 | 0.750 | [15, 15, 15] of 15 | [0, 0, 0] | 0.457 |
| 50000 | local DP | 314 | 0.694 | 0.733 | [0, 1, 0] of 16 | [2, 4, 2] | 38.9 |
| 50000 | one participant | 2.66 | 1.000 | 0.733 | [16, 16, 16] of 16 | [0, 0, 0] | 0.329 |
| 50000 | trusted server | 1.39 | 1.000 | 0.733 | [16, 16, 16] of 16 | [0, 0, 0] | 0.172 |
| 100000 | local DP | 315 | 0.733 | 0.750 | [1, 1, 0] of 15 | [3, 1, 1] | 27.6 |
| 100000 | one participant | 1.86 | 1.000 | 0.750 | [15, 15, 15] of 15 | [0, 0, 0] | 0.163 |
| 100000 | trusted server | 0.982 | 1.000 | 0.750 | [15, 15, 15] of 15 | [0, 0, 0] | 0.0861 |

## E3: collusion, sigma = 1

| n | coalition of 0.1% | coalition of 1.0% | coalition of 5.0% | coalition of 10.0% |
|---|---|---|---|---|
| 50 | 324 (316 to 328) | 324 (316 to 328) | 429 (393 to 437) | 681 (626 to 693) |
| 100 | 197 (165 to 204) | 197 (165 to 204) | 368 (359 to 372) | 605 (572 to 614) |
| 200 | 114 (101 to 118) | 142 (134 to 146) | 337 (314 to 343) | 540 (523 to 547) |
| 500 | 61.5 (59.9 to 62.5) | 110 (104 to 113) | 301 (293 to 305) | 519 (506 to 524) |
| 1000 | 45.5 (41.6 to 46.9) | 100 (96.1 to 102) | 301 (270 to 309) | 498 (491 to 502) |
| 2000 | 42.9 (40.6 to 44) | 99.5 (86.6 to 104) | 299 (266 to 308) | 535 (465 to 547) |
| 5000 | 39.7 (35.8 to 41) | 90.5 (85.8 to 92.8) | 288 (278 to 292) | 505 (484 to 512) |
| 10000 | 34.2 (18.4 to 37) | 94.6 (86.7 to 97.6) | 279 (275 to 282) | 502 (480 to 510) |
| 20000 | 35.6 (18.8 to 37.8) | 93.6 (78.1 to 98.3) | 281 (277 to 283) | 521 (463 to 533) |
| 50000 | 34.3 (20.3 to 36.3) | 95.3 (84.8 to 98.6) | 286 (280 to 289) | 508 (479 to 517) |
| 100000 | 36.7 (25.5 to 38.3) | 90 (85 to 92.5) | 283 (277 to 286) | 506 (487 to 513) |

## E3: collusion, sigma = 2

| n | coalition of 0.1% | coalition of 1.0% | coalition of 5.0% | coalition of 10.0% |
|---|---|---|---|---|
| 50 | 98.9 (97.7 to 99.7) | 98.9 (97.7 to 99.7) | 125 (121 to 128) | 193 (187 to 196) |
| 100 | 59.9 (56.8 to 62.1) | 59.9 (56.8 to 62.1) | 111 (110 to 112) | 173 (169 to 176) |
| 200 | 37.1 (35.9 to 38) | 46 (45.1 to 46.8) | 101 (98.3 to 102) | 158 (156 to 160) |
| 500 | 21.6 (21.1 to 22) | 36.6 (35.9 to 37.2) | 92.5 (91.4 to 93.3) | 152 (150 to 153) |
| 1000 | 15.9 (14.3 to 16.5) | 33.6 (32.9 to 34.2) | 90.3 (87.6 to 92.1) | 148 (147 to 149) |
| 2000 | 15.2 (14.2 to 15.7) | 32.6 (31.2 to 33.6) | 89.6 (86.7 to 91.6) | 152 (144 to 156) |
| 5000 | 14 (12.3 to 14.6) | 30.7 (30 to 31.2) | 88.2 (86.8 to 89.2) | 148 (146 to 150) |
| 10000 | 11.5 (7.38 to 12.8) | 31.4 (30.3 to 32.2) | 86.8 (86.1 to 87.4) | 147 (145 to 149) |
| 20000 | 12.2 (7.49 to 13.2) | 30.6 (28.9 to 31.8) | 87.1 (86.3 to 87.8) | 149 (143 to 152) |
| 50000 | 11.8 (8.17 to 12.8) | 31.4 (30.1 to 32.3) | 87.9 (86.7 to 88.7) | 148 (145 to 150) |
| 100000 | 12.8 (9.29 to 13.6) | 30.5 (29.8 to 31) | 87.5 (86.6 to 88.2) | 148 (146 to 150) |

## E3: collusion, sigma = 4

| n | coalition of 0.1% | coalition of 1.0% | coalition of 5.0% | coalition of 10.0% |
|---|---|---|---|---|
| 50 | 34.5 (34.3 to 34.7) | 34.5 (34.3 to 34.7) | 42.1 (41.7 to 42.5) | 62.3 (61.7 to 62.7) |
| 100 | 21.9 (21.6 to 22.1) | 21.9 (21.6 to 22.1) | 38.5 (38.3 to 38.7) | 56.4 (55.9 to 56.8) |
| 200 | 14.2 (14.1 to 14.3) | 17.3 (17.1 to 17.4) | 34.9 (34.6 to 35.1) | 52.7 (52.4 to 52.9) |
| 500 | 8.52 (8.36 to 8.65) | 14 (13.9 to 14.2) | 32.5 (32.4 to 32.7) | 50.6 (50.3 to 50.9) |
| 1000 | 6.13 (5.66 to 6.41) | 12.9 (12.8 to 13.1) | 31.7 (31.4 to 31.9) | 49.7 (49.5 to 49.9) |
| 2000 | 5.93 (5.46 to 6.17) | 12.5 (12.2 to 12.7) | 31.4 (31.2 to 31.7) | 50 (49.4 to 50.4) |
| 5000 | 5.39 (4.6 to 5.7) | 11.9 (11.8 to 12) | 31.1 (30.9 to 31.3) | 49.6 (49.4 to 49.9) |
| 10000 | 4.29 (3.33 to 4.84) | 12 (11.8 to 12.2) | 30.9 (30.7 to 31) | 49.4 (49.1 to 49.6) |
| 20000 | 4.57 (3.33 to 5.05) | 11.8 (11.5 to 12) | 30.9 (30.7 to 31) | 49.5 (49.1 to 49.9) |
| 50000 | 4.49 (3.54 to 4.92) | 12 (11.8 to 12.2) | 31 (30.8 to 31.1) | 49.3 (49 to 49.6) |
| 100000 | 4.89 (3.75 to 5.27) | 11.8 (11.7 to 11.9) | 31 (30.8 to 31.1) | 49.5 (49.2 to 49.7) |

## E3: collusion, sigma = 8

| n | coalition of 0.1% | coalition of 1.0% | coalition of 5.0% | coalition of 10.0% |
|---|---|---|---|---|
| 50 | 13.7 (13.6 to 13.7) | 13.7 (13.6 to 13.7) | 16.3 (16.3 to 16.4) | 23.2 (23.1 to 23.3) |
| 100 | 9.02 (8.98 to 9.06) | 9.02 (8.98 to 9.06) | 15.1 (15.1 to 15.1) | 21.2 (21.1 to 21.2) |
| 200 | 6.05 (6.02 to 6.08) | 7.23 (7.19 to 7.26) | 13.8 (13.7 to 13.8) | 20 (20 to 20.1) |
| 500 | 3.69 (3.64 to 3.72) | 5.96 (5.92 to 5.99) | 12.9 (12.9 to 13) | 19.3 (19.3 to 19.4) |
| 1000 | 2.6 (2.49 to 2.7) | 5.5 (5.47 to 5.54) | 12.6 (12.6 to 12.7) | 19 (19 to 19.1) |
| 2000 | 2.47 (2.27 to 2.59) | 5.29 (5.24 to 5.33) | 12.5 (12.5 to 12.6) | 19 (19 to 19.1) |
| 5000 | 2.21 (1.88 to 2.37) | 5.09 (5.06 to 5.13) | 12.4 (12.4 to 12.5) | 19 (18.9 to 19) |
| 10000 | 1.77 (1.54 to 1.96) | 5.1 (5.06 to 5.15) | 12.4 (12.3 to 12.4) | 18.9 (18.8 to 18.9) |
| 20000 | 1.85 (1.51 to 2.06) | 5.02 (4.97 to 5.06) | 12.4 (12.3 to 12.4) | 18.9 (18.8 to 19) |
| 50000 | 1.85 (1.57 to 2.02) | 5.09 (5.04 to 5.14) | 12.4 (12.3 to 12.4) | 18.9 (18.8 to 18.9) |
| 100000 | 1.99 (1.62 to 2.17) | 5.03 (4.99 to 5.07) | 12.4 (12.3 to 12.4) | 18.9 (18.8 to 18.9) |

Coalition sizes: n = 50: m = 1, 1, 2, 5; n = 100: m = 1, 1, 5, 10; n = 200: m = 1, 2, 10, 20; n = 500: m = 1, 5, 25, 50; n = 1000: m = 1, 10, 50, 100; n = 2000: m = 2, 20, 100, 200; n = 5000: m = 5, 50, 250, 500; n = 10000: m = 10, 100, 500, 1000; n = 20000: m = 20, 200, 1000, 2000; n = 50000: m = 50, 500, 2500, 5000; n = 100000: m = 100, 1000, 5000, 10000.

## E4: hidden-route gain, per block (Lemma B; not an end-to-end result)

eta = 1 - (1 - 1/n)^l, eps' = ln(1 + eta (exp(eps) - 1)). p = 1/n is our reading of the lemma. Blocks longer than the round (l > T) are left out.

| n | l = 1, eps = 1 | l = 10, eps = 1 | l = 100, eps = 1 | l = 1000, eps = 1 | l = 1, eps = 8 | l = 10, eps = 8 | l = 100, eps = 8 | l = 1000, eps = 8 |
|---|---|---|---|---|---|---|---|---|
| 50 | 0.0338 | 0.273 | n/a | n/a | 4.1 | 6.3 | n/a | n/a |
| 100 | 0.017 | 0.152 | 0.737 | n/a | 3.43 | 5.66 | 7.54 | n/a |
| 200 | 0.00855 | 0.0807 | 0.517 | n/a | 2.77 | 4.99 | 7.07 | n/a |
| 500 | 0.00343 | 0.0335 | 0.271 | n/a | 1.94 | 4.1 | 6.29 | n/a |
| 1000 | 0.00172 | 0.017 | 0.152 | 0.735 | 1.38 | 3.42 | 5.65 | 7.54 |
| 2000 | 0.000859 | 0.00854 | 0.0805 | 0.517 | 0.912 | 2.76 | 4.99 | 7.07 |
| 5000 | 0.000344 | 0.00343 | 0.0335 | 0.271 | 0.467 | 1.94 | 4.09 | 6.29 |
| 10000 | 0.000172 | 0.00172 | 0.017 | 0.151 | 0.261 | 1.38 | 3.42 | 5.65 |
| 20000 | 8.59e-05 | 0.000859 | 0.00853 | 0.0805 | 0.139 | 0.912 | 2.76 | 4.99 |
| 50000 | 3.44e-05 | 0.000344 | 0.00343 | 0.0335 | 0.0579 | 0.467 | 1.94 | 4.09 |
| 100000 | 1.72e-05 | 0.000172 | 0.00172 | 0.017 | 0.0294 | 0.261 | 1.38 | 3.42 |

## E5: timing attack on mailboxes (illustrative, not a guarantee)

Each other user is online at a step with probability p_on, independently; the holder is online. An observer who sees who is online keeps the users online at every visit to one mailbox. Median number of visits until only the true holder is left (20000 trials):

| n | p_on = 0.05 | p_on = 0.2 | p_on = 0.5 |
|---|---|---|---|
| 50 | 2 | 3 | 7 |
| 100 | 2 | 4 | 8 |
| 200 | 2 | 4 | 9 |
| 500 | 3 | 5 | 10 |
| 1000 | 3 | 5 | 11 |
| 2000 | 3 | 5 | 12 |
| 5000 | 3 | 6 | 13 |
| 10000 | 4 | 6 | 14 |
| 20000 | 4 | 7 | 15 |
| 50000 | 4 | 7 | 17 |
| 100000 | 4 | 8 | 18 |

## What did not behave as expected, and other notes

- **The Monte Carlo eps is too low for small coalitions, and more so as n grows.** Against accountant.py (table above) the outsider matches to three digits, but one participant comes out 1% to 10% lower (n = 2000, sigma = 1: 34.1 against 37.2), and the accountant's value sits at or above the upper end of the Monte Carlo interval. The walks that matter at delta = 1e-6 (the target visited inside a very short block) are rarer than 1 in 20000 and were not sampled. Beyond n = 2000 there is no accountant value to compare with, so the curves for one participant and for the coalition of 10 at large n are optimistic by an unknown amount. Quote accountant.py for n up to 8000; treat the larger n as a trend, not as a guarantee.
- The same weakness shows as jumps: one participant at sigma = 4 goes 4.33 (n = 2000), 3.83 (5000), 1.51 (10000); the coalition of 10 goes 4.29 (10000), 3.95 (20000). These are sampling noise, not a property of the method.
- For the same reason the sigma that E2 gives one participant is too small at large n, and its accuracy there (agreement 1.000 from n = 50000) is better than a correct sigma would give.
- E3 confirms the expectation: against a coalition of a fixed fraction, eps does not improve with n. At sigma = 4 it settles near 12 (1%), 31 (5%) and 50 (10%) from about n = 1000. More users do not help against a fixed share of colluding users; only more noise does. The 0.1% curve falls until the coalition stops being a single user (n = 2000) and then stays near 4.5 to 6.
- Local DP does not improve with n either (eps near 286 at sigma = 4; the 296 at n = 10000 is one sampled walk with more visits). For eps = 1 it needs sigma near 315 at every n, and the model then never does better than showing nothing.
- Outsider, one participant, coalition of 10 and trusted server all fall roughly like 1 / sqrt(n).
- At eps = 1 nothing works for small n: up to n = 2000 every setting, the trusted server included, stays at the chance level. One participant keeps 10 of 14 notes at n = 10000 and nearly all from n = 20000 (see the caveat above); the trusted server gets there at about half the user count.
- Coalition sizes are whole users: 'coalition of 0.1%' is one user up to n = 1000, and 'coalition of 5%' at n = 50 is 2 users (4%). The column `fraction_actual` has the real share.
- E4 leaves out blocks longer than the round (l = 100 at n = 50, l = 1000 below n = 1000).
- No setting was reduced: every Monte Carlo setting used 20000 walks. The full run took about 25 minutes, most of it the E2 training at n = 50000 and 100000.

## Figures

One PNG per experiment, drawn with matplotlib in the colours of `brand/concorde-tokens.json` (dark theme; the red line is our setting, one curious participant; E3 to E5 have no red line). Both axes are logarithmic except where the axis label says otherwise. The CSV files hold the same data.

- `e1_eps_vs_n.png`
- `e2_fixed_eps.png`
- `e3_collusion.png`
- `e4_per_block.png`
- `e5_timing_illustrative.png`
