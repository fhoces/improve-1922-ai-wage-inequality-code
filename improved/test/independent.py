"""A separate implementation of Table 4.3 column 1 (and 3, 5), written from log/frozen.txt without code/chain.py.

Plain loops over records, its own weighted percentile and statsmodels for the regression.
Usage (as a module): cells(folder) -> DataFrame; table(cells) -> dict
"""
import csv
import glob
import math
import os
from collections import defaultdict

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

C2 = {"BE": "BEL", "CZ": "CZE", "DK": "DNK", "EE": "EST", "FI": "FIN", "FR": "FRA", "DE": "DEU", "EL": "GRC",
      "HU": "HUN", "IT": "ITA", "LT": "LTU", "NL": "NLD", "NO": "NOR", "PL": "POL", "SI": "SVN", "SK": "SVK",
      "ES": "ESP", "SE": "SWE", "US": "USA", "USA": "USA"}
DROP = {1, 2, 3, 25, 35, 63, 95}


def wq(pairs, p):
    """Stata weighted percentile: sort; P = p*W; first cumulative weight above P, mean of two at equality."""
    pairs = sorted(pairs)
    tot = sum(w for _, w in pairs)
    P, cum = p * tot, 0.0
    for i, (x, w) in enumerate(pairs):
        cum += w
        if abs(cum - P) <= 1e-12 * tot and i + 1 < len(pairs):
            return (x + pairs[i + 1][0]) / 2
        if cum > P:
            return x
    return pairs[-1][0]


def records(folder):
    recs = defaultdict(list)          # (country, year) -> [(isco2, wage, weight)]
    for f in glob.glob(os.path.join(folder, "ses", "*.csv")):
        for r in csv.DictReader(open(f)):
            try:
                e, h, w, g = float(r["B42"]), float(r["B32"]), float(r["B52"]), int(r["B23"][:2])
            except ValueError:
                continue
            if h > 0 and e > 0 and w > 0:
                recs[(C2[r["COUNTRY"]], int(r["YEAR"]))].append((g, e / h, w))
    links1 = defaultdict(list)
    for r in csv.reader(open(os.path.join(folder, "crosswalks", "census2010_soc2010.csv"))):
        links1[r[0]].append(r[1])
    links2 = defaultdict(list)
    for r in csv.reader(open(os.path.join(folder, "crosswalks", "soc2010_isco08.csv"))):
        links2[r[0]].append(r[1])
    for f in glob.glob(os.path.join(folder, "cps", "*.csv")):
        for r in csv.DictReader(open(f)):
            if r["PRERELG"] != "1" or int(r["PEIO1COW"]) not in (1, 2, 3, 4, 5):
                continue
            hours = int(r["PEHRUSL1"])
            if r["PEERNHRY"] == "1" and int(r["PRERNHLY"]) > 0:
                wage = int(r["PRERNHLY"]) / 100
            elif hours > 0:
                wage = int(r["PRERNWA"]) / 100 / hours
            else:
                continue
            w = int(r["PWORWGT"]) / 1e4
            socs = links1[r["PTIO1OCD"]]
            for s in socs:
                iscos = links2[s]
                for i in iscos:
                    recs[("USA", int(r["HRYEAR4"]))].append((int(i[:2]), wage, w / len(socs) / len(iscos)))
    return recs


def cells(folder):
    recs = records(folder)
    mw = {}
    for r in csv.DictReader(open(os.path.join(folder, "min_wage.csv"))):
        mw[(C2[r["country"]], int(r["year"]))] = float(r["hourly_min_wage"]) if r["hourly_min_wage"] else None
    q = {}
    for (c, y), lst in recs.items():
        if mw[(c, y)] is not None:
            lb = 0.8 * mw[(c, y)]
        else:
            lb = 0.25 * wq([(x, w) for _, x, w in lst], 0.5)
        by = defaultdict(list)
        for g, x, w in lst:
            by[g].append((max(x, lb), w))
        for g, pairs in by.items():
            q[(c, g, y)] = (wq(pairs, .1), wq(pairs, .5), wq(pairs, .9))
    ex = {}
    for r in csv.DictReader(open(os.path.join(folder, "exposure.csv"))):
        if r["exposure_raw"]:
            ex[(r["country"], int(r["isco2"]))] = float(r["exposure_raw"])
    rows = []
    for (c, g, y), v in q.items():
        if y != 2014 or g in DROP or (c, g, 2018) not in q or (c, g) not in ex:
            continue
        a, b = v, q[(c, g, 2018)]
        rows.append({"country": c, "isco2": g, "raw": ex[(c, g)],
                     "y": math.log(b[2] / b[0]) - math.log(a[2] / a[0]),
                     "d9050": math.log(b[2] / b[1]) - math.log(a[2] / a[1]),
                     "d5010": math.log(b[1] / b[0]) - math.log(a[1] / a[0])})
    d = pd.DataFrame(rows)
    d["exposure"] = (d["raw"] - d["raw"].min()) / (d["raw"].max() - d["raw"].min())
    return d.sort_values(["country", "isco2"]).reset_index(drop=True)


def table(d):
    out = {}
    for col, y in (("col1", "y"), ("col3", "d9050"), ("col5", "d5010")):
        m = smf.ols(f"{y} ~ exposure + C(country)", data=d).fit(cov_type="HC1")
        out[col] = {"coef": float(m.params["exposure"]), "se": float(m.bse["exposure"]), "n": int(m.nobs)}
    out["sd"] = float(np.std(d["exposure"], ddof=1))
    return out
