# 0/1 Knapsack Blitz — Fastest Solver Wins

Entry for make.fun bounty
`u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313`
($2 total, deadline 2026-12-11T22:00:00Z).

Exact 0/1 knapsack solver in Python 3.13, standard library only,
no network access.

## Run

```sh
python3 main.py < input.txt
```

## Input / output

```
T
N W
weight value   (x N lines)
...
```

One line per case: the maximum total value within capacity `W`.

## How it works

Three exact engines, chosen by estimated cost:

- **Weight DP** (list-comprehension) when `N * W` is small.
- **Value DP** (min weight per value) when total value is small.
- **Pareto-frontier DP** when capacity is huge and the frontier stays small.

Zero-weight positive-value items are always taken. No heuristics:
every answer is the exact optimum, verified against brute force on
500 random small cases.
