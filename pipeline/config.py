"""Methodology knobs, in one place. Change a value here, then rerun from the earliest step in its `rerun` note:
`.venv/bin/python run.py --from b4` reruns b4 and every step after it in run.py's ORDER. docs/CHANGING.md has the full map.
Dollar parameters ($/WAR, inflation, minimum salary, arbitration shares, discount rate) live in data/manual/dollar_params.csv.
Values here are the pre-registered v2 choices; a change is a methodology change, so log it in docs/handoff.md.
"""
from pathlib import Path

# ---- WAR scale (S17, Q20). rerun: --from b2 (hitters) / --from b17 (pitchers); both feed the board.
POS_WAR_PER_2430 = 590  # position-player WAR per 2,430 MLB games (Baseball-Reference split)
PITCH_WAR_PER_2430 = 410  # pitcher WAR per 2,430 games
SP_RP_GAP = 0.09  # wins per 9 IP between starter (.380) and reliever (.470) replacement

# ---- Translations (S5, S6, S20, Q25). rerun: --from b18 (pitchers) / --from b4 (hitters).
MIN_PAIR = 50  # same-season matched pairs need >= this many PA/BF at both levels
MIN_PAIR_CROSS = 300  # cross-season pairs (L in s -> L+1 in s+1)
K_STAB_HIT = {"K": 60, "BB": 120, "ISO": 160, "BABIP": 820}  # regression constants (PA/AB/BIP), hitters
K_STAB_PITCH = {"K": 70, "BB": 170, "HBP": 640, "HR": 1320, "GB": 70, "XB": 1450, "R": 1000}  # Carleton (2012) points, pitchers

# ---- Snapshot eligibility (Q7, S25, S29). rerun: --from b20 (pitchers) / --from b5 (hitters).
STAT_MIN_PA = 150  # hitter stat group: A..AAA PA over s and s-1
STAT_MIN_BF = 150  # pitcher stat group: A..AAA BF over s and s-1 (and s-2 if under STAT_SHORT_OUTS in s)
STAT_SHORT_OUTS = 60
PITCHER_MIN_BF = 150  # a non-pitcher by bio enters the pitcher population at this many BF in s
ROOKIE_MAX_MLB_OUTS = 150  # pitcher snapshots require career MLB outs through s below this (50 IP)
BLEND_WEIGHTS = (3, 2)  # Marcel weights for season s and s-1 in the blend_* features

# ---- Training windows (A12, A13). rerun: --from b22 (pitchers) / --from b6 (hitters).
SELECT_CUTOFF = 2012  # every model choice uses s <= this (GroupKFold CV)
FIT2017_CUTOFF = 2017  # the 'fit2017' fit trains through this and predicts 2018-19
FINAL_CUTOFF = 2025  # the 'final' hazard trains through this (censored rows included)
WAR_CUTOFF_HIT = 2015  # last snapshot season in the WAR model (under 2% censored)
WAR_CUTOFF_PITCH = 2014

# ---- Tracking contact (S28, C17). rerun: --from b21.
CONTACT_XWOBA_ONLY = True  # True: tracked contact term = f(xwOBAcon) (Jack 2026-10-10); False: the C17 sample-size blend
CONTACT_MIN_AAA_BIP = 100  # B22 swaps reg_XB only for seasons with this many AAA balls in play
CONTACT_RATIO_WEIGHT = 0.0  # audit #5: B22 scales reg_XB by ratio ** this. 1 = full S28 (6.3x the untracked spread), .25 = spread-matched (C17 .05707 vs .05640 at 1), 0 = off (.05725). Off per Jack 2026-11-19: shrink not better than full on C17

# ---- Two-way players (S29). rerun: --from b24.
TWO_WAY_MIN_PA = 150
TWO_WAY_MIN_BF = 150

# ==== v3: MLB players and the trade simulator (DRAFT defaults, each [review] in docs/v3-spec.md) ====
# ---- Projection (S33, C23). rerun: --from b29.
PROJ_FIRST, PROJ_YEARS = 2027, 6  # project 2027-2032
MARCEL_WEIGHTS = (5, 4, 3)  # last three seasons, most recent first
# hitters: Marcel-style regression in PA toward the league rate, per WAR component (S41, S42). bat = batting + park runs,
# bsr = baserunning, fld = fielding (bWAR runs_defense), frm = catcher framing (Savant, 2018+), pos_repl = positional +
# replacement. All equal = the old single regression on total WAR (tests/test_b29.py identity test).
# S41 null result (2026-12-01, docs/b29_component_grid.py, bases 2008-16): fix = 0 lost at every h for every fld/bsr setting (pos_repl = 0 there)
# (h1 RMSE 1.304 -> 1.334+; C/SS +.3/+.4 WAR per 600 PA too high, 1B/DH -.3 too low), so all stay 1200.
REGRESS_PA = {"bat": 1200, "bsr": 1200, "fld": 1200, "frm": 1200, "pos_repl": 1200}
REGRESS_OUTS = 450  # pitchers: same, in outs (150 IP), on total WAR
REGRESS_GROW_HIT, REGRESS_GROW_PITCH = 0.5, 1.0  # audit #2: regression at horizon h = base x (1 + grow x (h - 1)); largest tier-bias cut with RMSE not worse at any h, bases 2008-16 grid (0-3), 2026-11-19
PT_HIT = (0.5, 0.1, 200)  # projected PA = .5 x PA(s) + .1 x PA(s-1) + 200 (Marcel)
PT_PITCH = (0.5, 0.1, 75, 180)  # projected outs = .5 x outs(s) + .1 x outs(s-1) + 75 (relievers) or 180 (starters)
STARTER_SHARE = 0.5  # starter = 5/4/3-weighted GS / G over the last three seasons > this; one rule for b29, b30, b31 (audit #1, 2026-11-19)
C23_MAX_RATE_BIAS = 0.25  # C23 gate: |projected - actual WAR rate| per 600 PA / 450 outs, players who play, at every h = 1..6 (set 2026-10-19 before the run)
# ---- Arbitration salaries (S35, C24). rerun: --from b30.
ARB_HOLDOUT_FIRST = 2021  # arb model is chosen on 2011-2020 grouped CV; 2021-2026 is its one holdout look
# ---- MLB surplus and trades (S36, S39). rerun: --from b31.
ROSTER_MAX = 40  # 40-man limit checked on each side of a trade
CBT_THRESHOLD_2027 = 244e6  # competitive balance tax threshold assumed for 2027 (2026: $244M; CBA expires Dec 2026)
# ---- Publishing (trade-web-merge-spec A2). rerun: b34. The Trade Web checkout b34 writes the site data into.
TRADE_WEB = Path.home() / "Projects" / "mlb-trade-web"
