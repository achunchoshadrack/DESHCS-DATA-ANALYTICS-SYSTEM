import tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd
from phase44_query import query_dataset

class Phase44Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=str(Path(self.tmp.name)/'sample.csv')
        pd.DataFrame({'Region':['North','South','North','West'],'Revenue':[100,200,300,50],'Score':[80,90,70,60]}).to_csv(self.path,index=False)
    def tearDown(self): self.tmp.cleanup()
    def test_average(self):
        r=query_dataset(self.path,'average Revenue')
        self.assertIn('162.5000',r['answer'])
    def test_group_average(self):
        r=query_dataset(self.path,'average Revenue by Region')
        self.assertEqual(r['group_by'],'Region'); self.assertEqual(len(r['table']),3)
    def test_numeric_filter(self):
        r=query_dataset(self.path,'how many rows have Revenue greater than 100')
        self.assertEqual(r['rows_matched'],2)
    def test_missing_summary(self):
        r=query_dataset(self.path,'show missing values')
        self.assertIn('0 missing',r['answer'])
    def test_correlation(self):
        r=query_dataset(self.path,'show correlations')
        self.assertTrue(any('correlation' in x for x in r['table']))
    def test_sql_is_preview(self):
        r=query_dataset(self.path,'average Revenue where Revenue greater than 100')
        self.assertIn('AVG(`Revenue`)',r['sql_preview'])

if __name__=='__main__': unittest.main(verbosity=2)
