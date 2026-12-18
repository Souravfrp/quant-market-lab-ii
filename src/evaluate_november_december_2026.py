"""I evaluate the preserved November and December forecasts without fitting models."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import csv
import hashlib
import json
import math
import platform
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/yahoo_2026-12-18"
OCTOBER = ROOT / "results/october_2026_yahoo_reconciliation"
ASSETS = ["SPY", "QQQ", "IWM", "TLT", "GLD", "USO", "EEM", "VNQ"]
METHODS = ["ridge_expanding", "constant", "rolling_20d_rms", "ewma", "ridge_ewma"]
WINDOWS = {
    "2026-10": ["2026-09-30", "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07"],
    "2026-11": ["2026-10-30", "2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"],
    "2026-12": ["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"],
}
FOLDERS = {"2026-11": "november_2026", "2026-12": "december_2026"}
OUTPUTS = {"2026-11": "november_2026_yahoo_reconciliation",
           "2026-12": "december_2026_yahoo_evaluation"}
ARCHIVES = {
    "original": ("2026-09-30-v0.1", "2026-08-31", METHODS[:3], [21, 43, 63],
                 "d25b13a24f4c6ce3c75cfba2aa5aff20c3ef40ac", "2026-09-30T00:22:10Z"),
    "august_ewma": ("2026-10-08-ewma-august-original-verified", "2026-08-31", METHODS, [21, 43, 63],
                    "26116f5cb2af3939b90ae5ffb2b8e991c22b8024", "2026-10-08T05:36:50Z"),
    "october_ewma": ("2026-10-08-ewma-october", "2026-10-07", METHODS, [None, 17, 37],
                     "4d6c8efdc3a3739f645e654e1acd701f48de90b2", "2026-10-08T05:18:22Z"),
}
TARGET = "five_day_daily_log_return_rms"

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check_hash(path, expected):
    if sha256(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path.name}")

def read_json(path):
    return json.loads(path.read_text())

def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def write_rows(path, data):
    if not data:
        raise ValueError(f"No rows for {path.name}")
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")

def validate_prices(data, dates):
    if len(data) != 6 or [r["Date"] for r in data] != dates:
        raise ValueError("I require exactly the six chronological price dates, including the anchor.")
    if any(list(r) != ["Date"] + ASSETS for r in data):
        raise ValueError("Unexpected ETF schema.")
    for row in data:
        for asset in ASSETS:
            value = float(row[asset])
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Adjusted prices must be finite and positive.")
    return data

def calculate_measures(data, dates):
    validate_prices(data, dates)
    daily = [{"Date": d} for d in dates[1:]]
    profile = []
    for a in ASSETS:
        prices = [float(r[a]) for r in data]
        ret = [math.log(q / p) for p, q in zip(prices, prices[1:])]
        mean = math.fsum(ret) / 5
        rms = math.sqrt(math.fsum(x*x for x in ret) / 5)
        for r, value in zip(daily, ret):
            r[a] = value
        profile.append({
            "asset": a, "five_return_rms_decimal": rms,
            "mean_daily_log_return_decimal": mean,
            "population_daily_log_return_sd_decimal": math.sqrt(math.fsum((x-mean)**2 for x in ret)/5),
            "window_simple_return_decimal": prices[-1]/prices[0]-1,
        })
    return daily, profile

def load_snapshot(month):
    dates, folder = WINDOWS[month], FOLDERS[month]
    manifest = read_json(SOURCE / "manifest.json")
    if not manifest["complete"] or manifest["assets"] != ASSETS:
        raise ValueError("Incomplete source manifest.")
    if manifest["provider"] != "Yahoo Finance" or manifest["interval"] != "1d":
        raise ValueError("Unexpected provider or frequency.")
    win = manifest["windows"][folder]
    if win["expected_dates"] != dates or win["verified_assets"] != ASSETS or win["observations"] != 48:
        raise ValueError("Wrong snapshot metadata.")
    panel = SOURCE / folder / "adjusted_close.csv"
    if win["panel"] != f"{folder}/adjusted_close.csv":
        raise ValueError("Wrong panel path.")
    check_hash(panel, win["panel_sha256"])
    data = validate_prices(rows(panel), dates)
    records = [r for r in manifest["records"] if r["window"] == folder]
    if len(records) != 8 or {r["symbol"] for r in records} != set(ASSETS):
        raise ValueError("Expected one provider response per asset.")
    audit = []
    for rec in records:
        asset = rec["symbol"]
        expected_path = f"{folder}/raw/{asset}.json"
        if (rec["file"] != expected_path or rec["dates"] != dates or rec["count"] != 6
            or rec["status"] != "verified" or rec["http_status"] != 200 or rec["currency"] != "USD"):
            raise ValueError("Invalid response provenance.")
        path = SOURCE / expected_path
        check_hash(path, rec["sha256"])
        result = read_json(path)["chart"]["result"][0]
        meta = result["meta"]
        if meta["symbol"] != asset or meta["currency"] != "USD":
            raise ValueError("Provider symbol/currency mismatch.")
        tz = ZoneInfo(meta["exchangeTimezoneName"])
        actual_dates = [datetime.fromtimestamp(t, tz).date().isoformat() for t in result["timestamp"]]
        values = result["indicators"]["adjclose"][0]["adjclose"]
        if actual_dates != dates or len(values) != 6:
            raise ValueError("Wrong response dates.")
        for d, row, value in zip(dates, data, values):
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError("Invalid raw adjusted close.")
            if float(row[asset]) != value:
                raise ValueError("Panel does not reproduce the raw response.")
            audit.append({"Date": d, "asset": asset, "raw_adjusted_close_usd": value,
                          "panel_adjusted_close_usd": float(row[asset]), "raw_matches_panel": True,
                          "raw_sha256": rec["sha256"], "raw_file": expected_path})
    return panel, data, audit

def prior_november_prices():
    old = ROOT / "results/november_2026"
    prior = {(r["Date"], "SPY"): float(r["SPY"]) for r in rows(old / "adjusted_close.csv")}
    prior.update({(r["date"], r["etf"]): float(r["adjusted_close_usd"])
                  for r in rows(old / "uso_adjusted_close_displayed_2026-11-23.csv")})
    if set(prior) != {(d, a) for d in WINDOWS["2026-11"] for a in ("SPY", "USO")}:
        raise ValueError("Prior rounded comparison requires six SPY and six USO values.")
    return prior

def compare_rounded(data, prior):
    output = []
    for row in data:
        for asset in ASSETS:
            key = (row["Date"], asset)
            current = float(row[asset])
            earlier = prior.get(key)
            output.append({"Date": key[0], "asset": asset, "yahoo_adjusted_close_usd": current,
                           "prior_displayed_adjusted_close_usd": earlier if earlier is not None else "",
                           "difference_usd": current-earlier if earlier is not None else "",
                           "matches_when_rounded_to_cents": round(current, 2) == earlier if earlier is not None else "",
                           "prior_record_status": "archived" if earlier is not None else "not archived"})
    return output

def load_forecast(archive):
    path = ROOT / "forecasts" / ARCHIVES[archive][0]
    manifest = read_json(path / "manifest.json")
    check_hash(path / "forecasts.csv", manifest["output_sha256"]["forecasts.csv"])
    return rows(path / "forecasts.csv"), manifest["output_sha256"]["forecasts.csv"]

def score_forecasts(frame, month, archive, actual):
    if not math.isfinite(actual) or actual < 0:
        raise ValueError("Invalid observed RMS.")
    folder, cutoff, methods, gaps, commit, commit_date = ARCHIVES[archive]
    dates = WINDOWS[month]
    gap = gaps[list(WINDOWS).index(month)]
    if gap is None or (month == "2026-10" and archive != "original"):
        raise ValueError("Only the original archive is prospective for October.")
    selected = [r for r in frame if r["target_month"] == month]
    if len(selected) != len(methods) or {r["method"] for r in selected} != set(methods):
        raise ValueError("Incorrect or duplicate forecast methods.")
    expected = {"asset": "SPY", "information_cutoff": cutoff, "gap_sessions": str(gap),
                "target_start": dates[1], "target_end": dates[-1],
                "return_anchor_date": dates[0], "horizon_sessions": "5"}
    output = []
    for method in methods:
        r = next(x for x in selected if x["method"] == method)
        if any(r.get(k) != v for k, v in expected.items()):
            raise ValueError("Frozen target mismatch.")
        status = r.get("evaluation_status", r.get("status"))
        if status not in ("prospective", "prospective_pending_publication"):
            raise ValueError("The archive row is not prospective.")
        if r.get("target", TARGET) != TARGET:
            raise ValueError("Incorrect forecast target.")
        anchor_close = datetime.fromisoformat(dates[0] + "T16:00:00").replace(tzinfo=ZoneInfo("America/New_York"))
        if datetime.fromisoformat(r["created_at_utc"]) >= anchor_close or datetime.fromisoformat(commit_date) >= anchor_close:
            raise ValueError("Forecast record is not dated before its anchor close.")
        value = float(r["forecast_decimal"])
        if not math.isfinite(value) or value < 0:
            raise ValueError("Forecast RMS must be finite and nonnegative.")
        error = value - actual
        output.append({"archive": archive, "archive_path": f"forecasts/{folder}/forecasts.csv",
                       "archive_commit": commit, "archive_commit_date_utc": commit_date,
                       "target_month": month, "method": method, "asset": "SPY",
                       "information_cutoff": cutoff, "gap_sessions": gap,
                       "return_anchor_date": dates[0], "target_start": dates[1], "target_end": dates[-1],
                       "horizon_sessions": 5, "target": TARGET, "archive_row_status": status,
                       "forecast_decimal": value, "actual_decimal": actual, "error_decimal": error,
                       "absolute_error_decimal": abs(error), "squared_error_decimal": error**2})
    return output

def october_reference():
    summary = read_json(OCTOBER / "summary.json")
    for name, h in summary["output_sha256"].items():
        check_hash(OCTOBER / name, h)
    raw = ROOT / "data/raw/yahoo_2026-10-08/october_adjusted_close.csv"
    check_hash(raw, summary["input_sha256"])
    d, p = calculate_measures(rows(OCTOBER / "adjusted_close.csv"), WINDOWS["2026-10"])
    actual = p[0]["five_return_rms_decimal"]
    if not math.isclose(actual, summary["actual_rms_decimal"], abs_tol=1e-14):
        raise ValueError("October reference differs from saved reconciliation.")
    return d, p, actual

def build(output_root):
    output_root = Path(output_root)
    target_dirs = {m: output_root / v for m, v in OUTPUTS.items()}
    comparison = output_root / "october_december_2026_comparison"
    for p in list(target_dirs.values()) + [comparison]:
        if p.exists():
            raise FileExistsError(f"Refusing to overwrite {p}")
    inputs = {k: load_forecast(k) for k in ARCHIVES}
    profiles, base_scores, all_scores, window_rows = [], [], [], []
    _, profile, actual = october_reference()
    profiles.extend({"target_month": "2026-10", **r} for r in profile)
    october_scores = score_forecasts(inputs["original"][0], "2026-10", "original", actual)
    preserved = {r["method"]: r for r in rows(OCTOBER / "forecast_errors.csv")}
    for r in october_scores:
        if not math.isclose(r["absolute_error_decimal"], float(preserved[r["method"]]["absolute_error_decimal"]), abs_tol=1e-14):
            raise ValueError("October original score mismatch.")
    base_scores.extend(october_scores)
    all_scores.extend(october_scores)
    best = min(october_scores, key=lambda r:r["absolute_error_decimal"])
    window_rows.append({"target_month":"2026-10","actual_decimal":actual,
                        "closest_original_method":best["method"],
                        "smallest_absolute_error_decimal":best["absolute_error_decimal"]})
    for month, out in target_dirs.items():
        panel, data, audit = load_snapshot(month)
        daily, profile = calculate_measures(data, WINDOWS[month])
        actual = profile[0]["five_return_rms_decimal"]
        scores = [r for key, (frame, _) in inputs.items() for r in score_forecasts(frame, month, key, actual)]
        original = [r for r in scores if r["archive"] == "original"]
        best = min(original, key=lambda r:r["absolute_error_decimal"])
        profiles.extend({"target_month": month, **r} for r in profile)
        all_scores.extend(scores)
        base_scores.extend(original)
        window_rows.append({"target_month":month,"actual_decimal":actual,
                            "closest_original_method":best["method"],
                            "smallest_absolute_error_decimal":best["absolute_error_decimal"]})
        out.mkdir(parents=True)
        shutil.copyfile(panel, out / "adjusted_close.csv")
        write_rows(out / "daily_log_returns.csv", daily)
        write_rows(out / "etf_observed_profile.csv", profile)
        write_rows(out / "forecast_errors.csv", scores)
        write_rows(out / "source_audit.csv", audit)
        summary = {"target_month":month, "source":"Yahoo Finance saved chart API adjusted close",
                   "return_dates":WINDOWS[month][1:], "return_anchor_date":WINDOWS[month][0],
                   "price_count":48, "n_returns":5, "asset":"SPY", "actual_rms_decimal":actual,
                   "closest_original_method":best["method"], "original_absolute_error_decimal":best["absolute_error_decimal"],
                   "closest_by_archive":{k:min((r for r in scores if r["archive"] == k),
                       key=lambda r:r["absolute_error_decimal"])["method"] for k in ARCHIVES},
                   "largest_squared_return_share":max(r["SPY"]**2 for r in daily)/(5*actual**2),
                   "largest_squared_return_date":max(daily,key=lambda r:r["SPY"]**2)["Date"],
                   "input_sha256":sha256(panel), "source_manifest_sha256":sha256(SOURCE/"manifest.json"),
                   "forecast_sha256":{k:h for k,(_,h) in inputs.items()},
                   "code_sha256":sha256(Path(__file__)),
                   "raw_provider_rows_verified":len(audit), "python_version":platform.python_version()}
        if month == "2026-11":
            comparison_rows = compare_rounded(data, prior_november_prices())
            write_rows(out/"source_comparison.csv", comparison_rows)
            archived = [r for r in comparison_rows if r["prior_record_status"] == "archived"]
            old_spy = [float(r["prior_displayed_adjusted_close_usd"]) for r in archived if r["asset"]=="SPY"]
            old_actual = math.sqrt(math.fsum(math.log(q/p)**2 for p,q in zip(old_spy,old_spy[1:]))/5)
            summary.update({"earlier_rounded_source_sha256":{name:sha256(ROOT/"results/november_2026"/name) for name in
                                ["adjusted_close.csv","uso_adjusted_close_displayed_2026-11-23.csv"]},
                            "earlier_rounded_price_count":len(archived),
                            "earlier_rounded_matches":sum(r["matches_when_rounded_to_cents"] for r in archived),
                            "earlier_rounded_not_archived_count":48-len(archived),
                            "prior_rounded_spy_rms_decimal":old_actual,
                            "rms_difference_decimal":actual-old_actual})
        summary["output_sha256"]={p.name:sha256(p) for p in sorted(out.iterdir())}
        write_json(out/"summary.json",summary)
    comparison.mkdir(parents=True)
    write_rows(comparison/"observed_windows.csv",window_rows)
    write_rows(comparison/"original_forecast_errors.csv",base_scores)
    write_rows(comparison/"all_forecast_errors.csv",all_scores)
    write_rows(comparison/"etf_observed_profiles.csv",profiles)
    aggregates=[]
    for archive in ARCHIVES:
        for method in ARCHIVES[archive][2]:
            group=[r for r in all_scores if r["archive"]==archive and r["method"]==method]
            aggregates.append({"archive":archive,"method":method,"n_windows":len(group),
                "target_months":";".join(r["target_month"] for r in group),
                "mean_absolute_error_decimal":math.fsum(r["absolute_error_decimal"] for r in group)/len(group),
                "root_mean_squared_error_decimal":math.sqrt(math.fsum(r["squared_error_decimal"] for r in group)/len(group))})
    write_rows(comparison/"descriptive_aggregate_errors.csv",aggregates)
    write_json(comparison/"summary.json",{
        "source":"October archived Yahoo reconciliation and December 18 Yahoo snapshots",
        "scope":"Original 3 methods, 3 five-session windows; separate EWMA archives, 2 matched windows each.",
        "source_sha256":{str(p.relative_to(ROOT)):sha256(p) for p in
            [OCTOBER/"summary.json",OCTOBER/"adjusted_close.csv",SOURCE/"manifest.json",
             SOURCE/FOLDERS["2026-11"]/"adjusted_close.csv",SOURCE/FOLDERS["2026-12"]/"adjusted_close.csv"]},
        "forecast_sha256":{k:h for k,(_,h) in inputs.items()},
        "code_sha256":sha256(Path(__file__)),
        "output_sha256":{p.name:sha256(p) for p in sorted(comparison.iterdir())}})
    return window_rows

if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root",type=Path,default=ROOT/"results"/"rebuilt_nov_dec_2026",
                        help="New output directory; existing results are never overwritten.")
    args=parser.parse_args()
    for r in build(args.output_root):
        print(r)
