"""I test my retrospective research protocol independently of the reported metrics."""
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from src import robustness_study as r

class RobustnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = r.read_config(r.DEFAULT_CONFIG)
        cls.px = r.load_input(cls.c)
        cls.returns = np.log(cls.px / cls.px.shift()).iloc[1:]
        cls.features = r.build_features(cls.returns, cls.c)

    def test_source_and_calendar(self):
        self.assertEqual(self.px.shape, (2932, 8))
        self.assertEqual(str(self.px.index[-1].date()), '2026-08-31')

    def test_source_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/self.c['data']
            p.parent.mkdir(parents=True)
            p.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                r.load_input(self.c, d)

    def test_nonoverlap_and_split(self):
        w=r.make_window_design(self.px,self.c)
        self.assertEqual(len(w),92)
        self.assertEqual(w[0][0],'2019-01')
        self.assertEqual(w[36][0],'2022-01')
        self.assertEqual(w[-1][0],'2026-08')
        self.assertTrue(all(b-a==5 for _,a,b in w))
        self.assertTrue(all(a[2]<b[1]+1 for a,b in zip(w,w[1:])))

    def test_future_invariance(self):
        origin=pd.Timestamp('2021-12-31')
        expected,n,end=r.predictions_at_origin(self.returns,self.features,origin,self.c,'SPY')
        changed=self.returns.copy()
        changed.loc[changed.index>origin] *= 12
        actual,n2,end2=r.predictions_at_origin(changed,r.build_features(changed,self.c),origin,self.c,'SPY')
        np.testing.assert_allclose(list(expected.values()),list(actual.values()),rtol=0,atol=1e-14)
        self.assertEqual(n,n2)
        self.assertEqual(end,end2)
        self.assertLessEqual(end,origin)

    def test_prefix_invariance(self):
        origin=pd.Timestamp('2024-01-31')
        expected,n,end=r.predictions_at_origin(self.returns,self.features,origin,self.c,'QQQ')
        p=self.returns.loc[:origin]
        actual,n2,end2=r.predictions_at_origin(p,r.build_features(p,self.c),origin,self.c,'QQQ')
        np.testing.assert_allclose(list(expected.values()),list(actual.values()),rtol=0,atol=1e-14)
        self.assertEqual((n,end),(n2,end2))

    def test_target_hand_calculation(self):
        vals=pd.Series([.01,-.02,.03,-.04,.05])
        self.assertAlmostEqual(r.target_end_rms(vals,5).iloc[-1], np.sqrt(.0055/5))

    def test_calibration_order_statistic(self):
        self.assertEqual(r.conformal_radius(np.arange(36),.9),33)
        with self.assertRaises(ValueError):
            r.conformal_radius([0,1],.9)

    def test_interval_score(self):
        self.assertAlmostEqual(r.interval_score(.02,.01,.03,.9),.02)
        self.assertAlmostEqual(r.interval_score(.04,.01,.03,.9),.22)

    def test_block_bootstrap(self):
        first=r.circular_block_indices(56,6,500,2871)
        second=r.circular_block_indices(56,6,500,2871)
        np.testing.assert_array_equal(first,second)
        self.assertEqual(first.shape,(500,56))
        for j in range(56-1):
            if (j+1)%6:
                np.testing.assert_array_equal(first[:,j+1],(first[:,j]+1)%56)

    def test_saved_window_integrity(self):
        path=r.ROOT/'results/robustness_2026'
        frame=pd.concat([pd.read_csv(p) for p in sorted(path.glob('windows_*.csv'))])
        self.assertEqual(len(frame),3680)
        t=frame.loc[frame.phase.eq('assessment')]
        self.assertEqual(len(t),2240)
        self.assertFalse(t.duplicated(['month','asset','method']).any())
        self.assertTrue((t.last_training_target_end<=t.origin).all())
        self.assertTrue((t.calibration_last_end<=t.origin).all())
        self.assertTrue((t.calibration_n==36).all())
        self.assertTrue((t.interval_lower_decimal>=0).all())
        self.assertTrue((t.interval_upper_decimal>=t.interval_lower_decimal).all())
        np.testing.assert_allclose(t.covered,((t.actual_decimal>=t.interval_lower_decimal)&(t.actual_decimal<=t.interval_upper_decimal)).astype(int))
        for row in t[t.asset.eq('SPY') & t.method.eq('constant')].itertuples():
            actual=np.sqrt((self.returns.loc[row.target_start:row.target_end,'SPY']**2).mean())
            self.assertAlmostEqual(actual,row.actual_decimal,places=12)
        summary=r.summarize(frame,['asset','method']).sort_values(['asset','method']).reset_index(drop=True)
        archived=pd.read_csv(path/'asset_metrics.csv').sort_values(['asset','method']).reset_index(drop=True)
        pd.testing.assert_frame_equal(summary,archived,check_exact=False,rtol=1e-9,atol=1e-12)

    def test_output_hashes(self):
        r.verify_output(r.ROOT/'results/robustness_2026')

if __name__=='__main__':
    unittest.main()
