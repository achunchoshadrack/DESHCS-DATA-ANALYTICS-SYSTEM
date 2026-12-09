import importlib.util, unittest
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('analysis',ROOT/'python_engine'/'analyze_dataset.py')
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class Phase3Tests(unittest.TestCase):
 def setUp(self): self.df=pd.DataFrame({'score':[1,2,3,4,5,6], 'hours':[2,4,6,8,10,12], 'group':['A','A','A','B','B','B'], 'category':['x','y','x','y','x','y']})
 def test_descriptive(self): self.assertEqual(mod.run(self.df,'descriptive')['rows'],6)
 def test_correlation(self): self.assertIn('score',mod.run(self.df,'correlation')['matrix'])
 def test_ttest(self): self.assertIn('p_value',mod.run(self.df,'ttest','score',group='group'))
 def test_chi_square(self): self.assertIn('degrees_freedom',mod.run(self.df,'chi_square','group','category'))
 def test_regression(self): self.assertAlmostEqual(mod.run(self.df,'regression','hours','score')['r_squared'],1.0)
 def test_anova(self): self.assertIn('statistic_F',mod.run(self.df,'anova','score',group='group'))
 def test_frequency(self): self.assertEqual(mod.run(self.df,'frequency','group')['total'],6)
if __name__=='__main__': unittest.main()
