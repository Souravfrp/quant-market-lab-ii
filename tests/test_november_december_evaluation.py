"""I test the completed windows, archive guards and source reconciliation."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src import evaluate_november_december_2026 as e

class CompletedWindowTests(unittest.TestCase):
    def test_raw_and_panel_audit_all_96(self):
        for month in e.FOLDERS:
            _, data, audit = e.load_snapshot(month)
            self.assertEqual(len(data), 6)
            self.assertEqual(len(audit), 48)
            self.assertTrue(all(a["raw_matches_panel"] for a in audit))

    def test_known_rms_and_standard_deviation(self):
        dates = e.WINDOWS["2026-11"]
        prices = [100*math.exp(i*0.01) for i in range(6)]
        data = [{"Date":d, **{a:p for a in e.ASSETS}} for d,p in zip(dates, prices)]
        _, profile = e.calculate_measures(data, dates)
        self.assertAlmostEqual(profile[0]["five_return_rms_decimal"], 0.01)
        self.assertAlmostEqual(profile[0]["population_daily_log_return_sd_decimal"], 0)

    def test_price_schema_and_invalid_dates(self):
        _, data, _ = e.load_snapshot("2026-11")
        for bad in [data[:-1], data[::-1], [data[0]]*6]:
            with self.assertRaises(ValueError):
                e.validate_prices(bad, e.WINDOWS["2026-11"])
        for value in [0, -1, float("nan"), float("inf")]:
            bad = copy.deepcopy(data)
            bad[0]["SPY"] = value
            with self.assertRaises(ValueError):
                e.validate_prices(bad,e.WINDOWS["2026-11"])

    def test_actuals_and_prior_prices(self):
        expected = {"2026-11":0.021649522255435316,"2026-12":0.008835038669067765}
        for month, actual in expected.items():
            _, data, _ = e.load_snapshot(month)
            _, profile = e.calculate_measures(data,e.WINDOWS[month])
            self.assertAlmostEqual(profile[0]["five_return_rms_decimal"],actual,places=14)
        _, data, _ = e.load_snapshot("2026-11")
        audit=e.compare_rounded(data,e.prior_november_prices())
        self.assertEqual(sum(r["matches_when_rounded_to_cents"] is True for r in audit),12)
        self.assertEqual(sum(r["prior_record_status"]=="not archived" for r in audit),36)

    def test_rescaling_and_rms_identity(self):
        _, data, _=e.load_snapshot("2026-12")
        d,p=e.calculate_measures(data,e.WINDOWS["2026-12"])
        scaled=[{"Date":r["Date"], **{a:17*float(r[a]) for a in e.ASSETS}} for r in data]
        _, p2=e.calculate_measures(scaled,e.WINDOWS["2026-12"])
        for r,s in zip(p,p2):
            self.assertAlmostEqual(r["five_return_rms_decimal"],s["five_return_rms_decimal"])
            self.assertAlmostEqual(r["five_return_rms_decimal"]**2,
                r["mean_daily_log_return_decimal"]**2+r["population_daily_log_return_sd_decimal"]**2)

    def test_archive_count_cutoff_and_error(self):
        for month in e.FOLDERS:
            actual = 0.01
            for key, v in e.ARCHIVES.items():
                frame,_=e.load_forecast(key)
                scores=e.score_forecasts(frame,month,key,actual)
                self.assertEqual(len(scores),len(v[2]))
                for r in scores:
                    self.assertEqual(r["absolute_error_decimal"],abs(r["forecast_decimal"]-actual))
                    self.assertEqual(r["error_decimal"],r["forecast_decimal"]-actual)
                    self.assertEqual(r["squared_error_decimal"],r["error_decimal"]**2)

    def test_frozen_window_guards(self):
        frame,_=e.load_forecast("original")
        for field,value in [("gap_sessions","0"),("target_end","2026-12-08"),
            ("information_cutoff","2026-11-30"),("created_at_utc","2026-12-01T00:00:00+00:00"),
            ("forecast_decimal","nan"),("method","unknown"),("target","direction")]:
            bad=copy.deepcopy(frame)
            next(r for r in bad if r["target_month"]=="2026-12")[field]=value
            with self.assertRaises(ValueError):
                e.score_forecasts(bad,"2026-12","original",0.01)
        frame,_=e.load_forecast("august_ewma")
        with self.assertRaises(ValueError):
            e.score_forecasts(frame,"2026-10","august_ewma",0.01)

    def test_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"test.txt"
            path.write_text("original")
            h=e.sha256(path)
            path.write_text("modified")
            with self.assertRaises(ValueError):
                e.check_hash(path,h)

    def test_build_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            result=e.build(d)
            self.assertEqual([r["closest_original_method"] for r in result],
                             ["rolling_20d_rms","constant","constant"])
            comparison=Path(d)/"october_december_2026_comparison"
            self.assertEqual(len(e.rows(comparison/"all_forecast_errors.csv")),29)
            self.assertEqual(len(e.rows(comparison/"original_forecast_errors.csv")),9)
            self.assertEqual(len(e.rows(comparison/"etf_observed_profiles.csv")),24)
            with self.assertRaises(FileExistsError):
                e.build(d)

if __name__=="__main__":
    unittest.main()
