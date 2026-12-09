import importlib.util, tempfile, unittest
from pathlib import Path
import pandas as pd
MOD=Path(__file__).resolve().parents[2]/'python_engine'/'phase43_intelligence.py'
spec=importlib.util.spec_from_file_location('phase43',MOD); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class Phase43Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.file=Path(self.tmp.name)/'sample.csv'
  pd.DataFrame({'Revenue':[10,20,30,40,40],'Units':[1,2,3,4,4],'Region':['N','S','N',None,None]}).to_csv(self.file,index=False)
 def tearDown(self): self.tmp.cleanup()
 def test_profile_and_correlations(self):
  r=mod.analyse(self.file); self.assertEqual(r['rows'],5); self.assertEqual(r['duplicates'],1); self.assertTrue(any(i['kind']=='relationship' for i in r['insights']))
 def test_numeric_question_and_sql(self):
  r=mod.analyse(self.file,'What is the average Revenue and show SQL?'); self.assertIn('28',r['answer']); self.assertIn('AVG',r['sql_suggestion'])
 def test_missing_question(self):
  r=mod.analyse(self.file,'How many missing values?'); self.assertIn('2 missing cells',r['answer'])
 def test_chart_recommendation(self):
  r=mod.analyse(self.file); self.assertIn(r['chart']['type'],{'bar','scatter','histogram'})
if __name__=='__main__': unittest.main()
