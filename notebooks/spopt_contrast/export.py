"""Export the location instance and our exact and greedy solutions.

Runs in the project environment, after the pipeline (from backend/):

    uv run python ../notebooks/spopt_contrast/export.py \
        ../data/processed/madrid ../notebooks/spopt_contrast/instance.npz

Rows and candidates are the city's sections, as in the pipeline's
optimization; D_i is the distance to the nearest existing centre, neighbouring
municipalities included.
"""

import sys
import time

import numpy as np
import pandas as pd

from city_resources.models.location import (
    greedy_max_coverage,
    greedy_p_median,
    max_coverage,
    p_median,
)

D0 = 1500.0
processed, out = sys.argv[1], sys.argv[2]
sections = pd.read_parquet(f"{processed}/accessibility_health_centres_sections.parquet")
candidates = pd.read_parquet(f"{processed}/distances_health_centres_candidates.parquet")
ids = sections["section_id"]
p = sections["population"].to_numpy(float)
big_d = sections["nearest_centre_m"].to_numpy(float)
d = candidates.loc[ids, ids].to_numpy(float)
print(f"instance {d.shape}, {(big_d > D0).sum()} sections without a centre within {D0:.0f} m")

solutions = {}
for k in range(1, 11):
    for name, solve, extra in (
        ("mclp", max_coverage, {"d0": D0}),
        ("pmed", p_median, {}),
        ("mclp_greedy", greedy_max_coverage, {"d0": D0}),
        ("pmed_greedy", greedy_p_median, {}),
    ):
        t0 = time.perf_counter()
        result = solve(p, big_d, d, k, **extra)
        solutions[f"{name}_{k}"] = result.opened
        solutions[f"{name}_{k}_gain"] = result.gain
        solutions[f"{name}_{k}_s"] = time.perf_counter() - t0
np.savez(out, p=p, big_d=big_d, d=d, ids=ids.to_numpy(), **solutions)
print(f"saved {out}")
