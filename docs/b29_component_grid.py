"""S41 choice grid: per-component hitter regression (config.REGRESS_PA), scored on bases 2008-2016 only.

Each config projects every base b with curves fit only on seasons <= b (project() does this), for horizons h = 1..6.
Metric per h: RMSE of projected vs actual total WAR, hitters with PT in b, actual 0 if absent (the C23 convention).
Report only: h = 1 rate bias by position group (C, SS, 1B/DH), WAR per 600 PA among hitters who play in b + 1.
Run: PYTHONPATH=. .venv/bin/python docs/b29_component_grid.py [--smoke]
"""
import json
import sys

import numpy as np
import pandas as pd

from pipeline import b29_projections as b
from pipeline import config
from pipeline.common import DATA

BASES = range(2008, 2017)
OLD = {"bat": 1200, "bsr": 1200, "fld": 1200, "fix": 1200}  # the shipped single regression
GRID = [OLD] + [{"bat": 1200, "bsr": bsr, "fld": fld, "fix": 0} for fld in (1200, 2400, 4800, 9600) for bsr in (600, 1200, 2400)]
POS = {"C": "C", "SS": "SS", "1B": "1B/DH", "DH": "1B/DH"}


def evaluate(reg, hist, birth, bases):
    config.REGRESS_PA = reg
    mt, rows = {}, []
    pos = pd.read_parquet(DATA / "mlb_war.parquet")[["player_id", "season", "primary_pos"]]
    for base in bases:
        n = min(config.PROJ_YEARS, base - b.CURVE_FIRST)  # curves at base b only reach h <= b - 2007
        p = b.project(hist, base, birth, n_years=n, mt=mt).query("kind == 'hitter'")
        p = p.merge(hist[(hist.season == base) & (hist.pt > 0) & (hist.kind == "hitter")][["player_id"]], on="player_id")
        p = p.merge(pos[pos.season == base].drop(columns="season"), on="player_id", how="left")
        for h in range(1, n + 1):
            if base + h == 2020:
                continue
            a = hist[(hist.season == base + h) & (hist.kind == "hitter")][["player_id", "war", "pt"]]
            x = p.merge(a, on="player_id", how="left").fillna({"war": 0, "pt": 0})
            rows.append(pd.DataFrame({"h": h, "proj": x[f"war_{h}"], "pt_h": x[f"pt_{h}"], "actual": x.war, "actual_pt": x.pt,
                                      "pos": x.primary_pos.map(POS)}))
    d = pd.concat(rows, ignore_index=True)
    rmse = {int(h): float(np.sqrt(((v.proj - v.actual) ** 2).mean())) for h, v in d.groupby("h")}
    pl = d[(d.h == 1) & (d.actual_pt > 0)]
    bias = {g: float(((v.proj / v.pt_h * v.actual_pt).sum() - v.actual.sum()) / v.actual_pt.sum() * 600) for g, v in pl.groupby("pos")}
    return {"reg": reg, "n_h1": int((d.h == 1).sum()), "nan": int(d.proj.isna().sum()), "rmse": rmse, "pos_bias_h1": bias}


def select(results):
    """Pre-registered choice rule (S41). `results[0]` is the shipped model (OLD); the rest are grid configs.
    Each result: {"reg": {...}, "rmse": {h: RMSE}, "pos_bias_h1": {...}}. Return the chosen result."""
    # Audit #2 precedent: RMSE not worse than the shipped model at any h, then lowest mean RMSE; none qualify -> keep shipped.
    ok = [r for r in results[1:] if all(r["rmse"][h] <= results[0]["rmse"][h] for h in r["rmse"])]
    return min(ok, key=lambda r: np.mean(list(r["rmse"].values())), default=results[0])


if __name__ == "__main__":
    hist, birth = b.load_hist(), b.load_birth()
    smoke = "--smoke" in sys.argv
    configs, bases = (GRID[:2], [2012]) if smoke else (GRID, BASES)
    res = [evaluate(r, hist, birth, bases) for r in configs]
    if smoke:
        print(json.dumps([{k: r[k] for k in ("reg", "n_h1", "nan")} for r in res]))
    else:
        json.dump({"results": res, "chosen": select(res)["reg"]}, open(DATA / "b29_component_grid.json", "w"), indent=1)
