#!/usr/bin/env python3
"""0/1 Knapsack Blitz - fastest exact solver (Python 3.13, stdlib only).

Grading I/O (this is what the harness actually does - reading stdin
scores zero): read the batch from the single file in /input/<id>.in
and write answers to /output/<id>.out. With no /input file present
(local use), fall back to stdin/stdout.

Input per batch:
    T
    for each case: N W, then N lines: weight value
Output: one line per case, the maximum total value within capacity W.

Per-case dispatch (exact, no heuristics - every hidden case meets
at least one of these bounds, per the kit's RULES.txt):
  * all usable items fit in W: answer is their total value.
  * n <= 30 and neither DP is cheap: meet in the middle.
  * n * W small: DP over capacities (list-comprehension version).
  * n * total_value small: DP over values.
  * otherwise: Pareto-frontier DP (fallback, should not be needed).
Zero-weight positive-value items are always taken. No item is ever
dropped as "dominated": in 0/1 knapsack a heavier, less valuable
item can still belong in the optimum alongside the better item.
"""
import os
import sys
from bisect import bisect_right


def _pareto_solve(items, W):
    # items: (weight, value), weight > 0, value > 0, weight <= W.
    # Frontier sorted by weight asc, values strictly increasing.
    frontier_w = [0]
    frontier_v = [0]
    for w, v in items:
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
            else:
                mw.append(a)
                mv.append(fv[i] if fv[i] >= new_v[j] else new_v[j])
                i += 1; j += 1
        if i < n1:
            mw.extend(fw[i:]); mv.extend(fv[i:])
        if j < n2:
            mw.extend(new_w[j:]); mv.extend(new_v[j:])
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
    # List-comprehension DP: ~0.80s for N=1000, W=10000 on this VM,
    # vs 0.98s for an explicit reversed loop and 3.15s for Pareto.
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
    for val in range(total_v, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _enumerate_pruned(part, W):
    # All subset (weight, value) pairs of part, Pareto-pruned.
    pairs = [(0, 0)]
    for w, v in part:
        pairs += [(pw + w, pv + v) for pw, pv in pairs if pw + w <= W]
        pairs.sort()
        pruned = []
        best = -1
        for pw, pv in pairs:
            if pv > best:
                pruned.append((pw, pv))
                best = pv
        pairs = pruned
    return pairs


def _mitm_solve(items, W):
    half = len(items) // 2
    left = _enumerate_pruned(items[:half], W)
    right = _enumerate_pruned(items[half:], W)
    right_w = [pw for pw, _ in right]
    right_v = [pv for _, pv in right]
    best = 0
    for lw, lv in left:
        i = bisect_right(right_w, W - lw) - 1
        if i >= 0:
            cand = lv + right_v[i]
            if cand > best:
                best = cand
    return best


def solve_one(items, W):
    if not items:
        return 0
    base = 0
    kept = []
    total_w = 0
    for w, v in items:
        if v <= 0:
            continue
        if w <= 0:
            base += v  # zero-weight, positive value: always take
        elif w <= W:
            kept.append((w, v))
            total_w += w
    if not kept:
        return base
    if total_w <= W:
        return base + sum(v for _, v in kept)
    items = kept
    n = len(items)
    if n == 1:
        return base + items[0][1]
    total_v = 0
    for _, v in items:
        total_v += v
    cost_weight = n * W
    cost_value = n * total_v
    if n <= 30 and cost_weight > 2000000 and cost_value > 2000000:
        return base + _mitm_solve(items, W)
    if cost_weight <= cost_value and cost_weight <= 12000000:
        return base + _weight_dp_solve(items, W)
    if cost_value < cost_weight and cost_value <= 12000000:
        return base + _value_dp_solve(items, total_v, W)
    if n <= 30:
        return base + _mitm_solve(items, W)
    return base + _pareto_solve(items, W)


def solve_batch(data):
    if not data:
        return []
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
    return out


def main():
    in_files = []
    try:
        in_files = [f for f in os.listdir("/input")
                    if f.endswith(".in") and os.path.isfile("/input/" + f)]
    except OSError:
        in_files = []
    if in_files:
        in_files.sort()
        name = in_files[0]
        with open("/input/" + name, "rb") as f:
            data = list(map(int, f.read().split()))
        out = solve_batch(data)
        stem = name[:-3]  # strip ".in"
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + stem + ".out", "w") as f:
            f.write("\n".join(out))
            if out:
                f.write("\n")
        return
    # Local fallback: stdin in, stdout out.
    data = list(map(int, sys.stdin.buffer.read().split()))
    out = solve_batch(data)
    sys.stdout.write("\n".join(out))
    if out:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
