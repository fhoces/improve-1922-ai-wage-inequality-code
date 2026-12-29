"""Made-up input files shaped like the real ones, for the tests. They give no evidence about AI and wages.

Usage: python3 test/make_fake.py <folder>

Design. Each country-occupation-year cell holds seven blocks of records whose weight shares are fixed
(0.04, 0.12, 0.30, 0.08, 0.30, 0.12, 0.04); the second, fourth and sixth blocks each hold one wage value, so the
weighted P10, P50 and P90 are those values under any weighted percentile rule. Every block has the same number of
records, so unweighted percentiles land elsewhere. A planted log change in P90/P50 and P50/P10 is linear in exposure.
Some 2014 cells of countries with a minimum wage, and some 2014 cells of Germany (no national minimum in 2014), have
their lowest blocks below the lower bound of note 7, so their P10 is the bound. Planted slopes are made-up values.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ISO2 = {"BEL": "BE", "CZE": "CZ", "DNK": "DK", "EST": "EE", "FIN": "FI", "FRA": "FR", "DEU": "DE", "GRC": "EL",
        "HUN": "HU", "ITA": "IT", "LTU": "LT", "NLD": "NL", "NOR": "NO", "POL": "PL", "SVN": "SI", "SVK": "SK",
        "ESP": "ES", "SWE": "SE", "USA": "US"}
GROUPS = [1, 2, 3, 11, 12, 13, 14, 21, 22, 23, 24, 25, 26, 31, 32, 33, 34, 35, 41, 42, 43, 44, 51, 52, 53, 54,
          61, 62, 63, 71, 72, 73, 74, 75, 81, 82, 83, 91, 92, 93, 94, 95, 96]
EXCL = {1, 2, 3, 25, 35, 63, 95}
NO_MW = {"DNK": (2014, 2018), "FIN": (2014, 2018), "ITA": (2014, 2018), "NOR": (2014, 2018), "SWE": (2014, 2018),
         "DEU": (2014,)}
SHARES = np.array([0.04, 0.12, 0.30, 0.08, 0.30, 0.12, 0.04])
PER_BLOCK = 6
B_9050, B_5010 = -0.12, -0.08            # made-up slopes; the P90/P10 slope is their sum


def seed(c, g, yr):
    return list(ISO2).index(c) * 100000 + g * 10 + (yr - 2014)


def wmedian(x, w):
    o = np.argsort(x)
    c = np.cumsum(w[o])
    return x[o][np.searchsorted(c, c[-1] / 2, side="right")]


def cell_records(rng, v10, v50, v90, total, below=None):
    """Wages and weights of one cell-year. below: raw wages of blocks 1 and 2 when the lower bound binds."""
    vals, wts = [], []
    for b, sh in enumerate(SHARES):
        if b == 0:
            v = rng.uniform(0.9, 0.99, PER_BLOCK) * v10 if below is None else rng.uniform(0.5, 0.97, PER_BLOCK) * below
        elif b == 1:
            draw = rng.uniform(0.5, 0.97, PER_BLOCK)       # drawn in both cases, so later blocks do not move
            v = np.full(PER_BLOCK, v10) if below is None else draw * below
        elif b == 2:
            v = rng.uniform(0.75, 0.99, PER_BLOCK) * v50
        elif b == 3:
            v = np.full(PER_BLOCK, v50)
        elif b == 4:
            v = v50 + rng.uniform(0.01, 0.99, PER_BLOCK) * (v90 - v50)
        elif b == 5:
            v = np.full(PER_BLOCK, v90)
        else:
            v = rng.uniform(1.01, 2.5, PER_BLOCK) * v90
        w = rng.uniform(0.5, 1.5, PER_BLOCK)
        vals.append(v)
        wts.append(w / w.sum() * sh * total)
    return np.concatenate(vals), np.concatenate(wts)


def main(folder):
    rng = np.random.default_rng(1922)
    out = Path(folder)
    for sub in ("ses", "cps", "crosswalks"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    countries = list(ISO2)
    level = {c: rng.uniform(8, 30) for c in countries}
    level["USA"] = 22.0
    occ_rel = {g: rng.uniform(1.0, 1.8) for g in GROUPS}
    cells = [(c, g) for c in countries for g in GROUPS]
    # exposure: raw values; sample cells span exactly 0.1 to 0.9
    expo = {(c, g): rng.uniform(0.15, 0.85) for c, g in cells}
    sample = [(c, g) for c, g in cells if g not in EXCL]
    expo[sample[0]], expo[sample[1]] = 0.1, 0.9
    for g in (25, 35):
        for c in countries:
            expo[(c, g)] = rng.uniform(0.85, 1.4)
    idx = rng.permutation(len(sample))
    no_2018 = {sample[i] for i in idx[:10] if sample[i] not in (sample[0], sample[1])}
    no_expo = {sample[i] for i in idx[10:21] if sample[i] not in (sample[0], sample[1])} - no_2018
    no_expo = set(sorted(no_expo)[:10])
    no_2018 = set(sorted(no_2018)[:10])
    a_c = {c: rng.uniform(-0.08, 0.04) for c in countries}
    # 2014 values
    v = {}
    for c, g in cells:
        v50 = level[c] * occ_rel[g]
        v[(c, g, 2014)] = [v50 * rng.uniform(0.55, 0.68), v50, v50 * rng.uniform(1.6, 2.2)]
    bound_cells = {}
    low_groups = [91, 94, 51, 52, 53, 96, 92, 41]
    for c in ("CZE", "EST", "GRC", "HUN", "LTU", "POL", "SVK", "DEU", "FRA", "ESP"):
        for g in rng.choice(low_groups, 3, replace=False):
            bound_cells[(c, int(g))] = True
    # minimum wage 2014 and the bound
    mw, bound14 = {}, {}
    for c in countries:
        normal = [v[(c, g, 2014)][0] * 0.9 for g in GROUPS if (c, g) not in bound_cells]
        if 2014 in NO_MW.get(c, ()):
            mw[(c, 2014)] = None
        else:
            mw[(c, 2014)] = 7.25 if c == "USA" else round(0.95 * min(normal) / 0.8, 2)
    if any(mw[("USA", 2014)] * 0.8 >= v[("USA", g, 2014)][0] * 0.9 for g in GROUPS):
        raise SystemExit("design: US wages too low for the federal minimum")
    # build 2014 records with placeholders for bound cells, then the median rule
    def round_us(c, vals):
        return [round(x, 2) for x in vals] if c == "USA" else vals
    recs = {}
    for yr in (2014, 2018):
        if yr == 2018:
            for c, g in cells:
                v10, v50, v90 = v[(c, g, 2014)]
                e = (expo[(c, g)] - 0.1) / 0.8
                n50 = v50 * rng.uniform(1.0, 1.25)
                n90 = n50 * (v90 / v50) * np.exp(a_c[c] / 2 + B_9050 * e)
                n10 = n50 / (v50 / v10) / np.exp(a_c[c] / 2 + B_5010 * e)
                v[(c, g, 2018)] = round_us(c, [n10, n50, n90])
        for c in countries:
            totals = {g: rng.uniform(50, 5000) for g in GROUPS}
            if yr == 2014:
                v.update({(c, g, 2014): round_us(c, v[(c, g, 2014)]) for g in GROUPS})
                if mw[(c, 2014)] is None:
                    allx, allw = [], []
                    for g in GROUPS:
                        x, w = cell_records(np.random.default_rng(seed(c, g, 2014)), *v[(c, g, 2014)], totals[g])
                        if (c, g) in bound_cells:
                            x[: 2 * PER_BLOCK] = 0.0
                        allx.append(x), allw.append(w)
                    bnd = 0.25 * wmedian(np.concatenate(allx), np.concatenate(allw))
                else:
                    bnd = 0.8 * mw[(c, 2014)]
                bound14[c] = bnd
                for g in GROUPS:
                    if (c, g) in bound_cells:
                        v[(c, g, 2014)][0] = bnd
                for g in GROUPS:
                    if (c, g) in bound_cells:
                        x, w = cell_records(np.random.default_rng(seed(c, g, 2014)), *v[(c, g, 2014)], totals[g], below=bnd)
                    else:
                        x, w = cell_records(np.random.default_rng(seed(c, g, 2014)), *v[(c, g, 2014)], totals[g])
                    recs[(c, g, 2014)] = (x, w)
            else:
                for g in GROUPS:
                    if (c, g) in no_2018:
                        continue
                    recs[(c, g, 2018)] = cell_records(np.random.default_rng(seed(c, g, 2018)), *v[(c, g, 2018)], totals[g])
                lows = [recs[(c, g, 2018)][0].min() for g in GROUPS if (c, g, 2018) in recs]
                if 2018 in NO_MW.get(c, ()):
                    mw[(c, 2018)] = None
                else:
                    mw[(c, 2018)] = 7.25 if c == "USA" else round(0.95 * min(lows) / 0.8, 2)
    # design checks: outside the planned bound cells, no raw wage lies below the lower bound
    for (c, g, yr), (x, w) in recs.items():
        if mw[(c, yr)] is not None:
            b = 0.8 * mw[(c, yr)]
        elif yr == 2014:
            b = bound14[c]
        else:
            xs = [recs[k] for k in recs if k[0] == c and k[2] == yr]
            b = 0.25 * wmedian(np.concatenate([a for a, _ in xs]), np.concatenate([q for _, q in xs]))
        if not (yr == 2014 and (c, g) in bound_cells) and x.min() <= b:
            raise SystemExit(f"design: bound binds outside a planned cell {c} {g} {yr}")
    # write SES files, one per country and wave
    cid = 0
    for c in countries[:-1]:
        for yr in (2014, 2018):
            rows = []
            for g in GROUPS:
                if (c, g, yr) not in recs:
                    continue
                x, w = recs[(c, g, yr)]
                hours = rng.choice([160.0, 168.0, 80.0, 120.0], len(x))
                for xi, wi, hi in zip(x, w, hours):
                    cid += 1
                    rows.append({"COUNTRY": ISO2[c], "YEAR": yr, "A11": ISO2[c] + str(rng.integers(1, 4)),
                                 "B21": int(rng.integers(1, 3)), "B22": int(rng.integers(18, 65)),
                                 "B23": f"{g:02d}", "B32": hi, "B42": repr(xi * hi), "B43": f"{xi:.2f}",
                                 "B52": repr(wi)})
            for k in range(25):          # records with a blank occupation or blank hours: dropped
                rows.append({"COUNTRY": ISO2[c], "YEAR": yr, "A11": "", "B21": 1, "B22": 40,
                             "B23": "" if k % 2 else "52", "B32": "" if not k % 2 else 160.0,
                             "B42": "2500.0", "B43": "", "B52": "3.0"})
            pd.DataFrame(rows).to_csv(out / "ses" / f"SES_{yr}_{ISO2[c]}.csv", index=False)
    # CPS: crosswalks census 2010 -> SOC 2010 -> ISCO-08 (codes in one two-digit group, split over two links)
    cen_soc, soc_isco, cen_of = [], [], {}
    for g in GROUPS:
        cens = [f"{g * 40 + k:04d}" for k in range(2)]
        cen_of[g] = cens
        for k, ce in enumerate(cens):
            socs = [f"{g:02d}-{k}0{j}0" for j in range(2)]
            for s in socs:
                cen_soc.append((ce, s))
                for j in range(2):
                    soc_isco.append((s, f"{g:02d}{k}{j}"))
    pd.DataFrame(cen_soc, columns=["census2010", "soc2010"]).to_csv(out / "crosswalks" / "census2010_soc2010.csv", index=False)
    pd.DataFrame(soc_isco, columns=["soc2010", "isco08"]).to_csv(out / "crosswalks" / "soc2010_isco08.csv", index=False)
    for yr in (2014, 2018):
        rows = []
        for g in GROUPS:
            if ("USA", g, yr) not in recs:
                continue
            x, w = recs[("USA", g, yr)]
            for xi, wi in zip(x, w):
                hourly = rng.random() < 0.55
                cents = int(round(xi * 100))
                rows.append({"HRYEAR4": yr, "HRMONTH": int(rng.integers(1, 13)), "PRERELG": 1,
                             "PEIO1COW": int(rng.integers(1, 6)), "PEERNHRY": 1 if hourly else 2,
                             "PRERNHLY": cents if hourly else -1, "PRERNWA": cents * 40,
                             "PEHRUSL1": 40, "PWORWGT": int(round(wi * 1e4)),
                             "PTIO1OCD": cen_of[g][int(rng.integers(0, 2))]})
            for k in range(8):           # not in the earnings sample, self-employed, hours vary
                rows.append({"HRYEAR4": yr, "HRMONTH": 3, "PRERELG": 0 if k < 3 else 1,
                             "PEIO1COW": 7 if 3 <= k < 6 else 4, "PEERNHRY": 2, "PRERNHLY": -1,
                             "PRERNWA": 10, "PEHRUSL1": -4 if k >= 6 else 40, "PWORWGT": 25000,
                             "PTIO1OCD": cen_of[g][0]})
        df = pd.DataFrame(rows)
        for m in range(1, 13):
            df[df["HRMONTH"] == m].to_csv(out / "cps" / f"cpsb_{yr}_{m:02d}.csv", index=False)
    pd.DataFrame([{"country": ISO2[c], "year": yr, "hourly_min_wage": "" if mw[(c, yr)] is None else mw[(c, yr)]}
                  for c in countries for yr in (2014, 2018)]).to_csv(out / "min_wage.csv", index=False)
    pd.DataFrame([{"country": c, "isco2": g, "exposure_raw": "" if (c, g) in no_expo else repr(expo[(c, g)])}
                  for c, g in cells]).to_csv(out / "exposure.csv", index=False)
    pd.DataFrame([{"country": c, "isco2": g, "e": (expo[(c, g)] - 0.1) / 0.8, "a_c": a_c[c],
                   "bound_cell": (c, g) in bound_cells, "no_2018": (c, g) in no_2018, "no_expo": (c, g) in no_expo}
                  for c, g in cells]).to_csv(out / "design.csv", index=False)
    pd.DataFrame([{"country": c, "bound2014": b} for c, b in bound14.items()]).to_csv(out / "design_bounds.csv", index=False)
    print(f"made-up files in {out}: {len(sample) - len(no_2018) - len(no_expo)} sample cells planned")


if __name__ == "__main__":
    main(sys.argv[1])
