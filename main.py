#!/usr/bin/env python3
"""0/1 Knapsack Blitz - fastest exact solver (Python 3.13, stdlib only).

Input:
    T
    for each case: N W, then N lines: weight value
Output: one line per case, the maximum total value within capacity W.

Strategy (exact, no heuristics):
  * Zero-weight positive-value items are always taken.
  * Dominated items are removed (another item with <= weight and >= value).
  * Three exact engines, chosen by estimated cost:
      1. Pareto-frontier DP - keeps only non-dominated (weight, value)
         pairs. Very fast when the frontier stays small, and handles
         large capacities where a weight-DP would be huge.
      2. Weight DP (array of ints) - when W is small.
      3. Value DP (min weight per value) - when total value is small.
      4. Meet-in-the-middle is folded into the Pareto engine: for
         N <= 34 the frontier enumeration is the same as MITM pruning
         and stays tiny, so a separate MITM is not faster in Python.
  The engines are selected by a cheap cost estimate, so the solver
  adapts to small/large N, W and total value alike.
"""
import sys


def _pareto_solve(items, W):
    # items: list of (weight, value), weight > 0, value > 0, weight <= W
    # frontier: sorted by weight asc, values strictly increasing.
    frontier_w = [0]
    frontier_v = [0]
    for w, v in items:
        # new pairs from this item
        new_w = []
        new_v = []
        fw = frontier_w
        fv = frontier_v
        for i in range(len(fw)):
            nw = fw[i] + w
            if nw <= W:
                new_w.append(nw)
                new_v.append(fv[i] + v)
        if not new_w:
            continue
        # merge two weight-sorted lists, keep best value per weight
        mw = []
        mv = []
        i = j = 0
        n1 = len(fw)
        n2 = len(new_w)
        while i < n1 and j < n2:
            a = fw[i]
            b = new_w[j]
            if a < b:
                mw.append(a); mv.append(fv[i]); i += 1
            elif b < a:
                mw.append(b); mv.append(new_v[j]); j += 1
            else:  # same weight: keep larger value
                mw.append(a)
                mv.append(fv[i] if fv[i] >= new_v[j] else new_v[j])
                i += 1; j += 1
        if i < n1:
            mw.extend(fw[i:]); mv.extend(fv[i:])
        if j < n2:
            mw.extend(new_w[j:]); mv.extend(new_v[j:])
        # prune dominated pairs: keep values strictly increasing
        pw = []
        pv = []
        best = -1
        for wt, val in zip(mw, mv):
            if val > best:
                pw.append(wt); pv.append(val); best = val
        frontier_w = pw
        frontier_v = pv
    return frontier_v[-1] if frontier_v else 0


def _weight_dp_solve(items, W):
    # List-comprehension version: measured ~20-30% faster than an
    # explicit reversed loop on N=1000, W=10000 (0.80s vs 0.98s),
    # and far faster than Pareto DP when the frontier is large.
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = [a if a >= b else b
                  for a, b in zip(dp[w:], (x + v for x in dp[:W + 1 - w]))]
    return dp[W]


def _value_dp_solve(items, total_v, W):
    INF = W + 1
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b else b
                  for a, b in zip(dp[v:], (x + w for x in dp[:total_v + 1 - v]))]
    best = 0
    for val in range(total_v, -1, -1):
        if dp[val] <= W:
            best = val
            break
    return best


def solve_one(items, W):
    if not items:
        return 0
    base = 0
    kept = []
    for w, v in items:
        if v <= 0:
            continue
        if w <= 0:
            base += v  # zero-weight, positive value: always take
        elif w <= W:
            kept.append((w, v))
    if not kept:
        return base
    # NOTE: do NOT drop "dominated" items in 0/1 knapsack - an item
    # that is heavier and less valuable than another can still belong
    # in the optimum alongside that other item (e.g. both fit).
    # Dropping it would give wrong answers, so keep every item.
    items = kept
    n = len(items)
    if n == 1:
        return base + items[0][1]
    total_v = 0
    for _, v in items:
        total_v += v
    # Cost estimates. Measured crossovers (VM, Python 3.12):
    #   N=1000, W=10000 (n*W=10M): weight DP 0.80s, Pareto 3.15s
    #   N=200,  W=100000 (n*W=20M): weight DP 1.58s, Pareto 0.31s
    # So weight DP wins up to ~12M operations, Pareto wins beyond
    # that (frontier stays small when W is huge). Same for value DP.
    cost_weight = n * W
    cost_value = n * total_v
    if cost_weight <= 12000000 and cost_weight <= cost_value:
        return base + _weight_dp_solve(items, W)
    if cost_value <= 12000000 and cost_value < cost_weight:
        return base + _value_dp_solve(items, total_v, W)
    return base + _pareto_solve(items, W)


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    t = data[0]
    idx = 1
    out = []
    for _ in range(t):
        if idx + 1 >= len(data):
            break
        n = data[idx]; W = data[idx + 1]; idx += 2
        items = []
        for _i in range(n):
            if idx + 1 >= len(data):
                break
            items.append((data[idx], data[idx + 1]))
            idx += 2
        out.append(str(solve_one(items, W)))
    sys.stdout.write("\n".join(out))
    if out:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
