import tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python_engine"))
import pandas as pd
from phase45_predictive import analyse

class Phase45Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'sample.csv'
        pd.DataFrame({'sales':[10,12,13,15,16,18,19,22,24,25,27,29], 'visits':[2,3,4,5,6,7,8,9,10,11,12,13], 'segment':['A','A','B','B']*3}).to_csv(self.path,index=False)
    def tearDown(self): self.tmp.cleanup()
    def test_output_contains_forecast_and_metrics(self):
        r=analyse(self.path,'sales',4); self.assertEqual(r['target'],'sales'); self.assertEqual(len(r['trend']['forecast']),4); self.assertIn('mae',r['model'])
    def test_feature_association_detected(self):
        r=analyse(self.path,'sales'); self.assertTrue(any(x['feature']=='visits' for x in r['feature_associations']))
    def test_default_target_selected(self): self.assertEqual(analyse(self.path)['target'],'sales')
    def test_horizon_is_capped(self): self.assertEqual(len(analyse(self.path,'sales',100)['trend']['forecast']),30)
    def test_requires_numeric_target(self):
        p=Path(self.tmp.name)/'text.csv'; pd.DataFrame({'name':['a','b','c','d','e','f']}).to_csv(p,index=False)
        with self.assertRaises(ValueError): analyse(p)
    def test_requires_six_observations(self):
        p=Path(self.tmp.name)/'short.csv'; pd.DataFrame({'x':[1,2,3,4,5]}).to_csv(p,index=False)
        with self.assertRaises(ValueError): analyse(p)

if __name__=='__main__': unittest.main()
