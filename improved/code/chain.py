"""Chain of Georgieff (OECD Artificial Intelligence Papers No. 13, 2024), Table 4.3 column 1, written from the paper.

Our code, never run on the author's data. Each step names its place in the paper. Every open choice is a key of
settings.json. Exposure to AI by country and occupation is an input: the output of the census project's code for the
companion study (Georgieff and Hyee 2021), which the paper takes its measure from (Section 2.1, p. 15).
The crosswalk helper follows the census project's code for study 5377.
"""
import numpy as np
import pandas as pd

GEO2 = {"BE": "BEL", "CZ": "CZE", "DK": "DNK", "EE": "EST", "FI": "FIN", "FR": "FRA", "DE": "DEU", "EL": "GRC",
        "GR": "GRC", "HU": "HUN", "IT": "ITA", "LT": "LTU", "NL": "NLD", "NO": "NOR", "PL": "POL", "SI": "SVN",
        "SK": "SVK", "ES": "ESP", "SE": "SWE", "US": "USA"}


def _num(s):
    return pd.to_numeric(s.astype(str).str.strip(), errors="coerce")


def _iso3(s):
    s = s.astype(str).str.strip().str.upper()
    return s.map(lambda v: GEO2.get(v, v))


def _isco2(s):
    d = s.astype(str).str.replace(r"[^0-9]", "", regex=True)
    return pd.to_numeric(d.str[:2].where(d.str.len() >= 2), errors="coerce")


# W1. SES records (Section 2.2, p. 15): gross hourly wage of employees = earnings / paid hours of the reference month.
def wages_ses(rec, cfg):
    c = cfg["ses"]
    earn, hours = _num(rec[c["earnings_month"]]), _num(rec[c["hours_month"]])
    out = pd.DataFrame({"country": _iso3(rec[c["country"]]), "year": _num(rec[c["year"]]),
                        "isco2": _isco2(rec[c["occ"]]), "wage": earn / hours, "w": _num(rec[c["weight"]])})
    ok = (hours > 0) & (earn > 0) & out["w"].gt(0) & out["isco2"].notna()
    return out[ok].reset_index(drop=True)


def _through_crosswalks(codes, crosswalks, cfg):
    """codes: Series of source codes indexed by row. Returns row, target code, share of the row's weight."""
    cur = pd.DataFrame({"row": codes.index, "code": codes.astype(str).str.strip().values, "share": 1.0})
    for cw in crosswalks:
        cw = cw.astype(str).iloc[:, :2]
        cw.columns = ["code", "target"]
        cw = cw.assign(code=cw["code"].str.strip(), target=cw["target"].str.strip()).drop_duplicates()
        if cfg["crosswalk_split"] == "first":
            cw = cw.drop_duplicates("code")
        cw = cw.assign(k=1.0 / cw.groupby("code")["target"].transform("size"))
        cur = cur.merge(cw, on="code", how="inner")
        cur = cur.assign(share=cur["share"] * cur["k"])[["row", "target", "share"]].rename(columns={"target": "code"})
    return cur


# W2. CPS records (Section 2.2, p. 15): outgoing rotation groups, wage and salary workers, hourly wage.
def wages_cps(rec, crosswalks, cfg):
    c = cfg["cps"]
    e10, w10 = 10.0 ** c["earnings_decimals"], 10.0 ** c["weight_decimals"]
    keep = (_num(rec[c["eligible"]]) == c["eligible_value"]) & _num(rec[c["class_of_worker"]]).isin(c["wage_salary_values"])
    r = rec[keep]
    hourly = _num(r[c["paid_hourly"]]) == c["paid_hourly_value"]
    hly, wk, hrs = _num(r[c["hourly_earnings"]]) / e10, _num(r[c["weekly_earnings"]]) / e10, _num(r[c["usual_hours"]])
    wage = pd.Series(np.where(hourly & (hly > 0), hly, wk / hrs.where(hrs > 0)), index=r.index)
    if not c["drop_hours_vary"]:
        raise SystemExit("STOP: no rule for hours that vary other than dropping them")
    base = pd.DataFrame({"year": _num(r[c["year"]]), "wage": wage, "w": _num(r[c["weight"]]) / w10}, index=r.index)
    base = base[(base["wage"] > 0) & (base["w"] > 0)]
    links = _through_crosswalks(r.loc[base.index, c["occ"]], crosswalks, cfg)
    out = links.merge(base, left_on="row", right_index=True)
    out = out.assign(country="USA", isco2=_isco2(out["code"]), w=out["w"] * out["share"])
    return out[["country", "year", "isco2", "wage", "w"]].dropna().reset_index(drop=True)


# W4. Weighted percentile.
def pctile(x, w, p, method):
    x, w = np.asarray(x, float), np.asarray(w, float)
    if method == "numpy_unweighted":
        return float(np.percentile(x, p * 100))
    o = np.argsort(x, kind="mergesort")
    x, W = x[o], np.cumsum(w[o])
    P = p * W[-1]
    i = int(np.searchsorted(W, P, side="left"))      # first index with W_i >= P
    if i < len(x) - 1 and np.isclose(W[i], P, rtol=1e-12, atol=0):
        return float((x[i] + x[i + 1]) / 2)          # Stata: W_i = P gives the mean of x_i and x_(i+1)
    return float(x[i])


# W3. Lower bound (note 7, p. 16): 4/5 of the minimum wage, or 1/4 of the median where there is no national minimum.
def lower_bound(rec, minwage, cfg):
    mw = minwage.assign(country=_iso3(minwage["country"]), year=_num(minwage["year"]),
                        hourly_min_wage=_num(minwage["hourly_min_wage"]))
    out = []
    for (cty, yr), g in rec.groupby(["country", "year"], sort=True):
        row = mw[(mw["country"] == cty) & (mw["year"] == yr)]
        if row.empty:
            raise SystemExit(f"STOP: no line for {cty} {int(yr)} in the minimum wage file (blank value = no national minimum)")
        m = row["hourly_min_wage"].iloc[0]
        wts = g["w"] if cfg["use_weights"] else pd.Series(1.0, index=g.index)
        if pd.notna(m):
            bound = cfg["mw_share"] * m
        else:
            bound = cfg["median_share"] * pctile(g["wage"], wts, 0.5, cfg["pctile_method"])
        g = g.copy()
        if cfg["lower_bound"] == "bottom_code":
            g["wage"] = g["wage"].clip(lower=bound)
        elif cfg["lower_bound"] == "drop":
            g = g[g["wage"] >= bound]
        elif cfg["lower_bound"] != "none":
            raise SystemExit("STOP: unknown lower_bound setting")
        g["bound"] = bound
        out.append(g)
    return pd.concat(out, ignore_index=True)


# W4, W5. Deciles by cell and year; log change 2014-18 of each ratio (Equation 2, p. 26).
def cell_changes(rec, cfg):
    y0, y1 = cfg["years"]
    rows = []
    for (cty, occ, yr), g in rec.groupby(["country", "isco2", "year"], sort=True):
        if len(g) < cfg["min_records_cell"]:
            continue
        wts = g["w"] if cfg["use_weights"] else np.ones(len(g))
        q = {k: pctile(g["wage"], wts, p, cfg["pctile_method"]) for k, p in (("p10", .1), ("p50", .5), ("p90", .9))}
        rows.append({"country": cty, "isco2": int(occ), "year": int(yr), "n": len(g), **q})
    d = pd.DataFrame(rows)
    w = d.pivot_table(index=["country", "isco2"], columns="year", values=["p10", "p50", "p90", "n"])
    w = w.dropna()
    out = pd.DataFrame(index=w.index)
    for a, b, name in (("p90", "p10", "d_9010"), ("p90", "p50", "d_9050"), ("p50", "p10", "d_5010")):
        out[name] = np.log(w[(a, y1)] / w[(b, y1)]) - np.log(w[(a, y0)] / w[(b, y0)])
    hi, lo = cfg["inequality"]
    out["y"] = np.log(w[(hi, y1)] / w[(lo, y1)]) - np.log(w[(hi, y0)] / w[(lo, y0)])
    return out.reset_index()


# S1, E1. Sample of 19 countries x 36 groups; exposure scaled 0 to 1.
def assemble(chg, expo, cfg):
    expo = expo.assign(country=_iso3(expo["country"]), isco2=_num(expo["isco2"]), exposure_raw=_num(expo["exposure_raw"]))
    bad = sorted(set(chg["isco2"].astype(int)) - set(cfg["isco08_groups"]))
    if bad:
        raise SystemExit("STOP: codes that are not ISCO-08 sub-major groups: " + ", ".join(map(str, bad)))
    if cfg["expo_merge"] == "country_occ":
        s = chg.merge(expo[["country", "isco2", "exposure_raw"]], on=["country", "isco2"], how="left")
    else:
        e = expo.drop_duplicates("isco2")[["isco2", "exposure_raw"]]
        s = chg.merge(e, on="isco2", how="left")
    s = s[s["country"].isin(cfg["countries"]) & ~s["isco2"].isin(cfg["excluded_isco2"])]
    grid = pd.MultiIndex.from_product([cfg["countries"], [g for g in cfg["isco08_groups"] if g not in cfg["excluded_isco2"]]],
                                      names=["country", "isco2"]).to_frame(index=False)
    grid = grid.merge(s[["country", "isco2", "y", "exposure_raw"]], on=["country", "isco2"], how="left", indicator=True)
    grid["reason"] = np.where(grid["_merge"] == "left_only", "no wage cell in both years",
                              np.where(grid["exposure_raw"].isna(), "no exposure value", ""))
    dropped = grid[grid["reason"] != ""][["country", "isco2", "reason"]].reset_index(drop=True)
    s = s.dropna(subset=["y", "exposure_raw"]).copy()
    base = s if cfg["scale_over"] == "sample" else expo.dropna(subset=["exposure_raw"])
    lo, hi = base["exposure_raw"].min(), base["exposure_raw"].max()
    s["exposure"] = (s["exposure_raw"] - lo) / (hi - lo)
    return s.sort_values(["country", "isco2"]).reset_index(drop=True), dropped


# R1. Equation 2 (p. 26), Table 4.3: OLS, country fixed effects, robust standard errors, unweighted.
def regress(s, y, cfg):
    X = pd.concat([s[["exposure"]].astype(float), pd.get_dummies(s["country"], dtype=float)], axis=1).values
    yv = s[y].values.astype(float)
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ yv
    u = yv - X @ b
    if cfg["se_type"] == "HC1":
        V = XtX_inv @ ((X * u[:, None] ** 2).T @ X) @ XtX_inv * n / (n - k)
    else:
        V = XtX_inv * (u @ u) / (n - k)
    r2 = 1 - (u @ u) / ((yv - yv.mean()) @ (yv - yv.mean()))
    return {"coef": float(b[0]), "se": float(np.sqrt(V[0, 0])), "n": int(n), "r2": float(r2)}


# R2. Table 4.3 columns 1, 3, 5 and the conversion of p. 30-31.
def table_43(s, cfg):
    out = {"col1": regress(s, "y", cfg), "col3": regress(s, "d_9050", cfg), "col5": regress(s, "d_5010", cfg)}
    out["sd_exposure"] = float(s["exposure"].std(ddof=cfg["sd_ddof"]))
    out["one_sd_pp"] = 100 * out["sd_exposure"] * out["col1"]["coef"]
    out["mean_y_pct"] = 100 * float(s["y"].mean())
    return out
