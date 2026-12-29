"""Tests of the chain on made-up files. Usage: python3 test/test_all.py <made-up folder> <output folder>

Writes <output folder>/checks.txt, one line per check with its pair of numbers and PASS or FAIL.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
sys.path.insert(0, str(HERE))
import chain  # noqa: E402
import independent  # noqa: E402
import run_all  # noqa: E402

PLANTED = {"col1": -0.20, "col3": -0.12, "col5": -0.08}   # slopes of test/make_fake.py, made-up values
PRINTED = {"coef": -0.0850, "pp": 1.5}                     # Table 4.3 col. 1 and the text of p. 30-31


def cfg_default():
    return json.loads((HERE.parent / "code" / "settings.json").read_text())


def run_chain(folder, out, cfg):
    p = Path(out) / "settings_used.json"
    Path(out).mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg))
    t = run_all.main(folder, out, p)
    return t, pd.read_csv(Path(out) / "cells.csv"), pd.read_csv(Path(out) / "cells_dropped.csv"), \
        pd.read_csv(Path(out) / "lower_bounds.csv")


def checks(folder, out, cfg=None, ind=None):
    folder = Path(folder)
    cfg = cfg or cfg_default()
    t, s, dropped, bounds = run_chain(folder, out, cfg)
    res = []

    def add(name, a, b, ok):
        res.append((name, a, b, bool(ok)))

    add("T1 cells in the sample", len(s), 664, len(s) == 664)
    add("T1 groups and countries", f"{s['isco2'].nunique()} x {s['country'].nunique()}", "36 x 19",
        s["isco2"].nunique() == 36 and s["country"].nunique() == 19)
    add("T1 cells dropped, by reason", dict(dropped["reason"].value_counts()),
        "10 no wage cell, 10 no exposure", len(dropped) == 20)
    for col, b in PLANTED.items():
        add(f"T2 planted slope {col}", round(t[col]["coef"], 6), b, abs(t[col]["coef"] - b) < 1e-4)
    ind = ind if ind is not None else independent.cells(str(folder))
    m = s.merge(ind, on=["country", "isco2"], how="outer", indicator=True)
    add("T3 same cells as the separate implementation", int((m["_merge"] == "both").sum()), len(ind),
        (m["_merge"] == "both").all())
    both = m[m["_merge"] == "both"]
    for a, b in (("y", "y_y"), ("d_9050", "d9050"), ("d_5010", "d5010"), ("exposure_x", "exposure_y")):
        a_ = a if a in both else a + "_x"
        gap = float(np.max(np.abs(both[a_] - both[b]))) if len(both) else np.inf
        add(f"T3 largest gap in {a.replace('_x', '')} per cell", f"{gap:.2e}", "< 1e-9", gap < 1e-9)
    it = independent.table(ind)
    for col in ("col1", "col3", "col5"):
        add(f"T4 {col} coefficient vs statsmodels", round(t[col]["coef"], 9), round(it[col]["coef"], 9),
            abs(t[col]["coef"] - it[col]["coef"]) < 1e-9)
        add(f"T4 {col} robust s.e. vs statsmodels HC1", f"{t[col]['se']:.6e}", f"{it[col]['se']:.6e}",
            abs(t[col]["se"] - it[col]["se"]) < 1e-9 * max(1, it[col]["se"]) + 1e-12)
    add("T4 s.d. of exposure", round(t["sd_exposure"], 9), round(it["sd"], 9), abs(t["sd_exposure"] - it["sd"]) < 1e-9)
    # T5 lower bounds against the design of the made-up files and the minimum wage file
    mw = pd.read_csv(folder / "min_wage.csv", dtype=str, keep_default_na=False)
    db = pd.read_csv(folder / "design_bounds.csv")
    b = bounds.set_index(["country", "year"])["bound"]
    de = float(db.set_index("country").loc["DEU", "bound2014"])
    add("T5 Germany 2014 bound = 1/4 of the median (design)", round(b[("DEU", 2014)], 6), round(de, 6),
        abs(b[("DEU", 2014)] - de) < 1e-9)
    gaps = []
    for _, r in mw[mw["hourly_min_wage"] != ""].iterrows():
        k = (chain.GEO2.get(r["country"], r["country"]), int(r["year"]))
        gaps.append(abs(b[k] - 0.8 * float(r["hourly_min_wage"])))
    add("T5 bound = 4/5 of the minimum wage, largest gap", f"{max(gaps):.1e}", "< 1e-9", max(gaps) < 1e-9)
    # T6 hand cases
    hc = cfg_default()
    add("T6 percentile, equal weights at a tie", chain.pctile([1, 2, 3, 4], [1, 1, 1, 1], .5, "stata"), 2.5,
        chain.pctile([1, 2, 3, 4], [1, 1, 1, 1], .5, "stata") == 2.5)
    add("T6 percentile, weighted", chain.pctile([3, 1, 2], [1, 1, 2], .5, "stata"), 2,
        chain.pctile([3, 1, 2], [1, 1, 2], .5, "stata") == 2)
    add("T6 percentile, P10 of ten", chain.pctile(list(range(1, 11)), [1] * 10, .1, "stata"), 1.5,
        chain.pctile(list(range(1, 11)), [1] * 10, .1, "stata") == 1.5)
    cw = [pd.DataFrame({"a": ["0100", "0100"], "b": ["11-1", "21-1"]}),
          pd.DataFrame({"a": ["11-1", "21-1", "21-1"], "b": ["1120", "2411", "3311"]})]
    rec = pd.DataFrame({"HRYEAR4": ["2014", "2014"], "HRMONTH": ["1", "1"], "PRERELG": ["1", "1"],
                        "PEIO1COW": ["4", "6"], "PEERNHRY": ["2", "2"], "PRERNHLY": ["-1", "-1"],
                        "PRERNWA": ["80000", "80000"], "PEHRUSL1": ["40", "40"], "PWORWGT": ["40000", "40000"],
                        "PTIO1OCD": ["0100", "0100"]})
    w = chain.wages_cps(rec, cw, hc).groupby("isco2")["w"].sum().to_dict()
    add("T6 CPS crosswalk split of weight 4 (11: 2, 24: 1, 33: 1)", w, {11: 2.0, 24: 1.0, 33: 1.0},
        w == {11: 2.0, 24: 1.0, 33: 1.0})
    wg = chain.wages_cps(rec, cw, hc)["wage"].unique().tolist()
    add("T6 CPS weekly 800.00 dollars over 40 hours, self-employed out", wg, [20.0], wg == [20.0])
    # T7 the conversion of p. 30-31 on printed values (s.d. 0.176 is implied, not printed)
    add("T7 0.176 x 0.0850 in percentage points rounds to the printed 1.5", round(0.176 * -PRINTED["coef"] * 100, 3),
        PRINTED["pp"], round(0.176 * -PRINTED["coef"] * 100, 1) == PRINTED["pp"])
    add("T7 one s.d. conversion in the output", round(t["one_sd_pp"], 9), round(100 * t["sd_exposure"] * t["col1"]["coef"], 9),
        abs(t["one_sd_pp"] - 100 * t["sd_exposure"] * t["col1"]["coef"]) < 1e-12)
    return res


def write(res, path):
    lines = [f"{'PASS' if ok else 'FAIL'}\t{n}\tours: {a}\ttarget: {b}" for n, a, b, ok in res]
    Path(path).write_text("\n".join(lines) + f"\n{sum(ok for *_, ok in res)} of {len(res)} pass\n")
    return lines


if __name__ == "__main__":
    folder, out = sys.argv[1], Path(sys.argv[2])
    res = checks(folder, out / "test_run")
    print("\n".join(write(res, out / "checks.txt")))
    print(f"{sum(ok for *_, ok in res)} of {len(res)} pass")
