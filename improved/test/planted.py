"""Planted errors: each must make at least one test of test_all.py fail.

Usage: python3 test/planted.py <made-up folder> <output folder>
"""
import shutil
import sys
import tempfile
import types
import inspect
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_all  # noqa: E402
import independent  # noqa: E402

chain = test_all.chain


def with_settings(**kw):
    def f(folder, out, ind):
        cfg = test_all.cfg_default()
        cfg.update(kw)
        return test_all.checks(folder, out, cfg, ind)
    return f


def de_2014_gets_2018_minimum(folder, out, ind):
    tmp = Path(tempfile.mkdtemp(dir=out))
    shutil.copytree(folder, tmp / "in")
    p = tmp / "in" / "min_wage.csv"
    mw = pd.read_csv(p, dtype=str, keep_default_na=False)
    v18 = mw[(mw["country"] == "DE") & (mw["year"] == "2018")]["hourly_min_wage"].iloc[0]
    mw.loc[(mw["country"] == "DE") & (mw["year"] == "2014"), "hourly_min_wage"] = v18
    mw.to_csv(p, index=False)
    return test_all.checks(tmp / "in", out, None, ind)


def weekly_not_divided(folder, out, ind):
    src = inspect.getsource(chain).replace("wk / hrs.where(hrs > 0)", "wk")
    mod = types.ModuleType("chain_bad")
    exec(compile(src, "chain_bad", "exec"), mod.__dict__)
    keep = chain.wages_cps
    chain.wages_cps = mod.wages_cps
    try:
        return test_all.checks(folder, out, None, ind)
    finally:
        chain.wages_cps = keep


PLANTS = [
    ("P1 no lower bound", with_settings(lower_bound="none")),
    ("P2 Germany 2014 given its 2018 minimum wage", de_2014_gets_2018_minimum),
    ("P3 unweighted percentiles", with_settings(use_weights=False)),
    ("P4 IT occupations kept", with_settings(excluded_isco2=[1, 2, 3, 63, 95])),
    ("P5 classical standard errors", with_settings(se_type="classical")),
    ("P6 P90/P50 in place of P90/P10", with_settings(inequality=["p90", "p50"])),
    ("P7 exposure merged on occupation only", with_settings(expo_merge="occ_only")),
    ("P8 CPS weekly earnings not divided by hours", weekly_not_divided),
]

if __name__ == "__main__":
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    ind = independent.cells(str(folder))
    lines, allcaught = [], True
    for name, f in PLANTS:
        res = f(folder, out / "planted_run", ind)
        failed = [n for n, a, b, ok in res if not ok]
        caught = len(failed) > 0
        allcaught &= caught
        lines.append(f"{'CAUGHT' if caught else 'MISSED'}\t{name}\t{len(failed)} tests fail: " + "; ".join(failed))
    lines.append(f"{sum(l.startswith('CAUGHT') for l in lines)} of {len(PLANTS)} planted errors caught")
    (out / "planted.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    shutil.rmtree(out / "planted_run", ignore_errors=True)
    sys.exit(0 if allcaught else 1)
