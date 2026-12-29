"""Run the chain of Table 4.3 from one folder of inputs.

Usage: python3 code/run_all.py <inputs folder> <output folder> [settings.json]

Inputs folder layout:
  ses/*.csv                       SES person records, 2014 and 2018, the 18 European countries (Eurostat, on application)
  cps/*.csv                       CPS basic monthly records, all months of 2014 and 2018 (Census Bureau, public)
  crosswalks/census2010_soc2010.csv, crosswalks/soc2010_isco08.csv   (first two columns: source code, target code)
  min_wage.csv                    country,year,hourly_min_wage (blank = no national minimum wage that year)
  exposure.csv                    country,isco2,exposure_raw (output of the census code for the companion study)
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chain  # noqa: E402


def need(p):
    if not p.exists():
        raise SystemExit(f"STOP: input missing: {p}")
    return p


def read_folder(p):
    files = sorted(need(p).glob("*.csv"))
    if not files:
        raise SystemExit(f"STOP: no .csv file in {p}")
    return pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files], ignore_index=True)


def main(inp, out, settings=None):
    inp, out = Path(inp), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(Path(settings or Path(__file__).resolve().parent / "settings.json").read_text())
    ses = chain.wages_ses(read_folder(inp / "ses"), cfg)
    cw = [pd.read_csv(need(inp / "crosswalks" / f), dtype=str, keep_default_na=False) for f in cfg["cps"]["crosswalk"]]
    cps = chain.wages_cps(read_folder(inp / "cps"), cw, cfg)
    rec = pd.concat([ses, cps], ignore_index=True)
    rec = rec[rec["year"].isin(cfg["years"]) & rec["country"].isin(cfg["countries"])]
    minwage = pd.read_csv(need(inp / "min_wage.csv"), dtype=str, keep_default_na=False)
    rec = chain.lower_bound(rec, minwage, cfg)
    chg = chain.cell_changes(rec, cfg)
    expo = pd.read_csv(need(inp / "exposure.csv"), dtype=str, keep_default_na=False)
    s, dropped = chain.assemble(chg, expo, cfg)
    t = chain.table_43(s, cfg)
    s.to_csv(out / "cells.csv", index=False)
    dropped.to_csv(out / "cells_dropped.csv", index=False)
    bounds = rec.groupby(["country", "year"])["bound"].first().reset_index()
    bounds.to_csv(out / "lower_bounds.csv", index=False)
    (out / "table43.json").write_text(json.dumps(t, indent=1))
    lines = [f"cells in the sample: {len(s)} ({s['country'].nunique()} countries, {s['isco2'].nunique()} groups); "
             f"cells dropped for a missing value: {len(dropped)}"]
    for col, lab in (("col1", "P90/P10"), ("col3", "P90/P50"), ("col5", "P50/P10")):
        r = t[col]
        lines.append(f"Table 4.3 {col} ({lab}): coef {r['coef']:.6f} (robust s.e. {r['se']:.6f}), N {r['n']}, R2 {r['r2']:.4f}")
    lines.append(f"s.d. of exposure {t['sd_exposure']:.6f}; one s.d. times col1 = {t['one_sd_pp']:.4f} percentage points")
    lines.append(f"mean 2014-18 log change of P90/P10 over the cells: {t['mean_y_pct']:.4f} percent")
    (out / "table43.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return t


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:4])
