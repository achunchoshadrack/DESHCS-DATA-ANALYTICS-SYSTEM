import csv, importlib.util, tempfile, unittest
from pathlib import Path
P=Path(__file__).resolve().parents[2]/'python_engine'/'phase48_reporting.py'
spec=importlib.util.spec_from_file_location('phase48_reporting',P); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class Phase48Tests(unittest.TestCase):
 def test_summary_numeric_and_categorical(self):
  s=mod.summarize(['Sales','Region'],[{'Sales':'10','Region':'North'},{'Sales':'20','Region':'South'},{'Sales':'','Region':'North'}])
  self.assertEqual(s['rows'],3); self.assertEqual(s['missing_cells'],1); self.assertEqual(s['column_summary'][0]['average'],15); self.assertEqual(s['column_summary'][1]['distinct_values'],2)
 def test_duplicate_rows(self):
  s=mod.summarize(['x'],[{'x':'a'},{'x':'a'},{'x':'b'}]); self.assertEqual(s['duplicate_rows'],1)
 def test_load_csv(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'x.csv'; f.write_text('a,b\n1,z\n',encoding='utf-8'); fields,rows=mod.load_rows(f); self.assertEqual(fields,['a','b']); self.assertEqual(rows[0]['a'],'1')
if __name__=='__main__': unittest.main()
