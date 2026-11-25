"""Solve the location instance with spopt (CBC) and compare with our models.

Runs in its own environment, not the project's (docs/metodologia.md, 3.3):

    uv venv .venv --python 3.13
    uv pip install --python .venv spopt
    .venv/Scripts/python contrast.py instance.npz mclp --src ../../backend/src
    KS="1 3 5 10" .venv/Scripts/python contrast.py instance.npz pmed \
        --candidates 200 --seed 0 --src ../../backend/src

The existing network enters as ONE predefined facility whose cost to unit i is
D_i (distance to its nearest existing centre): for both models only the
nearest existing centre matters, so this is equivalent to fixing them all.

spopt builds every assignment variable (n x m), about 6 million on the full
instance, so the p-median is compared on random subsets of candidates.
"""

import argparse
import os
import sys
import time

import numpy as np
import pulp
from spopt.locate import MCLP, PMedian

parser = argparse.ArgumentParser()
parser.add_argument("instance")
parser.add_argument("model", choices=["mclp", "pmed"])
parser.add_argument("--candidates", type=int, help="random subset of candidates")
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--src", required=True, help="path to backend/src")
parser.add_argument("--d0", type=float, default=1500.0)
args = parser.parse_args()

sys.path.insert(0, args.src)
from city_resources.models.location import (
    coverage_gain,
    distance_gain,
    max_coverage,
    p_median,
)

inst = np.load(args.instance, allow_pickle=True)
p, big_d, d = inst["p"], inst["big_d"], inst["d"]
subset = None
if args.candidates:
    rng = np.random.default_rng(args.seed)
    subset = np.sort(rng.choice(d.shape[1], args.candidates, replace=False))
    d = d[:, subset]
cost = np.hstack([big_d[:, None], d])  # column 0 = existing network
solver = pulp.PULP_CBC_CMD(msg=False, gapRel=1e-6)
d0 = args.d0


def covered(sites):
    return set(np.flatnonzero((big_d > d0) & (d[:, sites] <= d0).any(axis=1)).tolist())


for k in [int(x) for x in os.environ.get("KS", "1 2 3 4 5 6 7 8 9 10").split()]:
    t0 = time.perf_counter()
    if args.model == "mclp":
        m = MCLP.from_cost_matrix(cost, p, d0, k + 1, predefined_facilities_arr=np.array([0]))
    else:
        m = PMedian.from_cost_matrix(cost, p, k + 1, predefined_facilities_arr=np.array([0]))
    m = m.solve(solver, results=False)
    seconds = time.perf_counter() - t0
    status = pulp.LpStatus[m.problem.status]
    opened = np.array([j - 1 for j, v in enumerate(m.fac_vars) if j > 0 and v.value() > 0.5])

    if args.model == "mclp":
        gain = coverage_gain(p, big_d, d, opened, d0)
        ours = max_coverage(p, big_d, d, k, d0) if subset is not None else None
    else:
        gain = distance_gain(p, big_d, d, opened)
        ours = p_median(p, big_d, d, k) if subset is not None else None
    if ours is None:  # full instance: use the solutions exported with the project
        ours_sites, ours_gain = inst[f"{args.model}_{k}"], float(inst[f"{args.model}_{k}_gain"])
    else:
        ours_sites, ours_gain = ours.opened, ours.gain

    extra = ""
    if args.model == "mclp":
        extra = f"same covered sections {covered(opened) == covered(ours_sites)}  "
    if subset is None and len(opened) == len(ours_sites):
        # Candidates are the sections, so d is section x section: network
        # distance from each of our sites to the nearest spopt site.
        gap = d[np.ix_(ours_sites, opened)].min(axis=1)
        extra += f"site distance median {np.median(gap):5.0f} m max {gap.max():5.0f} m  "
    shared = len(set(opened.tolist()) & set(ours_sites.tolist()))
    print(
        f"{args.model} k={k:2d} {status} spopt gain {gain:14.1f}  ours {ours_gain:14.1f}  "
        f"rel diff {(ours_gain - gain) / max(gain, 1):+.2e}  shared sites {shared}/{k}  "
        f"{extra}spopt {seconds:6.1f} s",
        flush=True,
    )
