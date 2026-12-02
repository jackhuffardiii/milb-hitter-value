"""S41 choice grids: per-component hitter regression (config.REGRESS_PA), scored on bases 2008-2016 only.

Each config projects every base with curves fit only on seasons <= base (project() does this), for horizons h = 1..6
(capped at base - 2007, the horizons the curves can reach). Metric per h: RMSE of projected vs actual total WAR, hitters
with PT in the base season, actual 0 if absent (the C23 convention).
Report only: h = 1 rate bias by position group (C, SS, 1B/DH), WAR per 600 PA among hitters who play in base + 1.

Grids (each committed before it was run; the choice rule `select` is shared):
- s41 (2026-12-01): pos_repl unregressed (0) x fld 1200-9600 x bsr 600-2400. Null: all lost at every h.
- s41b (2026-12-01, after code review): the untested half of the S41 hypothesis, harder fielding regression alone
  (fld 2400 / 4800 / 9600, everything else at the shipped 1200).
Run: PYTHONPATH=. .venv/bin/python docs/b29_component_grid.py <grid> [--smoke]  -> data/b29_component_grid_<grid>.json
"""
import json
import sys

import numpy as np
import pandas as pd

from pipeline import b29_projections as b29
from pipeline import config
from pipeline.common import DATA

BASES = range(2008, 2017)
SHIPPED = dict.fromkeys(b29.COMPS, 1200)
GRIDS = {
    "s41": [{**SHIPPED, "pos_repl": 0, "fld": fld, "bsr": bsr} for fld in (1200, 2400, 4800, 9600) for bsr in (600, 1200, 2400)],
    "s41b": [{**SHIPPED, "fld": fld} for fld in (2400, 4800, 9600)],
}
POS_GROUP = {"C": "C", "SS": "SS", "1B": "1B/DH", "DH": "1B/DH"}


def evaluate(reg, hist, birth, bases):
    """RMSE by horizon and h = 1 position bias for one REGRESS_PA setting (restored afterwards)."""
    shipped, config.REGRESS_PA = config.REGRESS_PA, reg
    try:
        marcel_cache, rows = {}, []
        pos = pd.read_parquet(DATA / "mlb_war.parquet")[["player_id", "season", "primary_pos"]]
        for base in bases:
            n_h = min(config.PROJ_YEARS, base - b29.CURVE_FIRST)
            proj = b29.project(hist, base, birth, n_years=n_h, mt=marcel_cache).query("kind == 'hitter'")
            played = hist[(hist.season == base) & (hist.pt > 0) & (hist.kind == "hitter")][["player_id"]]
            proj = proj.merge(played, on="player_id").merge(pos[pos.season == base].drop(columns="season"), on="player_id", how="left")
            for h in range(1, n_h + 1):
                if base + h == 2020:
                    continue
                actual = hist[(hist.season == base + h) & (hist.kind == "hitter")][["player_id", "war", "pt"]]
                both = proj.merge(actual, on="player_id", how="left").fillna({"war": 0, "pt": 0})
                rows.append(pd.DataFrame({"h": h, "proj": both[f"war_{h}"], "pt_h": both[f"pt_{h}"], "actual": both.war,
                                          "actual_pt": both.pt, "pos": both.primary_pos.map(POS_GROUP)}))
    finally:
        config.REGRESS_PA = shipped
    res = pd.concat(rows, ignore_index=True)
    rmse = {int(h): float(np.sqrt(((v.proj - v.actual) ** 2).mean())) for h, v in res.groupby("h")}
    h1 = res[(res.h == 1) & (res.actual_pt > 0)]
    bias = {g: float(((v.proj / v.pt_h * v.actual_pt).sum() - v.actual.sum()) / v.actual_pt.sum() * 600) for g, v in h1.groupby("pos")}
    return {"reg": reg, "n_h1": int((res.h == 1).sum()), "nan": int(res.proj.isna().sum()), "rmse": rmse, "pos_bias_h1": bias}


def select(results):
    """Pre-registered choice rule (S41). `results[0]` is the shipped model; the rest are grid configs.
    Audit #2 precedent: RMSE not worse than shipped at any h, then lowest mean RMSE; none qualify -> keep shipped."""
    ok = [r for r in results[1:] if all(r["rmse"][h] <= results[0]["rmse"][h] for h in r["rmse"])]
    return min(ok, key=lambda r: np.mean(list(r["rmse"].values())), default=results[0])


if __name__ == "__main__":
    grid, smoke = sys.argv[1], "--smoke" in sys.argv
    hist, birth = b29.load_hist(), b29.load_birth()
    configs, bases = ([SHIPPED] + GRIDS[grid][:1], [2012]) if smoke else ([SHIPPED] + GRIDS[grid], BASES)
    results = [evaluate(r, hist, birth, bases) for r in configs]
    if smoke:
        print(json.dumps([{k: r[k] for k in ("reg", "n_h1", "nan")} for r in results]))
    else:
        with open(DATA / f"b29_component_grid_{grid}.json", "w") as f:
            json.dump({"results": results, "chosen": select(results)["reg"]}, f, indent=1)
