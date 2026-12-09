import csv, json, os, subprocess, sys, tempfile, unittest
ENGINE=os.path.join(os.path.dirname(__file__),'phase46_visualization.py')
class Phase46Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.path=os.path.join(self.tmp.name,'sample.csv')
  with open(self.path,'w',newline='',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=['Region','Revenue','Units']);w.writeheader();w.writerows([
    {'Region':'North','Revenue':'100','Units':'2'},{'Region':'South','Revenue':'200','Units':'3'},
    {'Region':'North','Revenue':'150','Units':'4'},{'Region':'West','Revenue':'50','Units':'1'}])
 def tearDown(self): self.tmp.cleanup()
 def run_engine(self,mode,payload=None):
  p=subprocess.run([sys.executable,ENGINE,'--file',self.path,'--mode',mode],input=json.dumps(payload or {}),text=True,capture_output=True)
  return p
 def test_profile_columns(self):
  p=self.run_engine('profile');self.assertEqual(p.returncode,0);r=json.loads(p.stdout)['result'];self.assertEqual(r['rows'],4);self.assertEqual(r['columns'][1]['type'],'numeric')
 def test_bar_sum(self):
  p=self.run_engine('render',{'type':'bar','x':'Region','y':'Revenue','aggregation':'sum'});r=json.loads(p.stdout)['result'];self.assertEqual(r['labels'][0],'North');self.assertEqual(r['values'][0],250)
 def test_count(self):
  p=self.run_engine('render',{'type':'bar','x':'Region','aggregation':'count'});r=json.loads(p.stdout)['result'];self.assertEqual(r['values'][0],2)
 def test_histogram(self):
  p=self.run_engine('render',{'type':'histogram','x':'Revenue'});self.assertEqual(p.returncode,0);self.assertEqual(sum(json.loads(p.stdout)['result']['values']),4)
 def test_scatter(self):
  p=self.run_engine('render',{'type':'scatter','x':'Revenue','y':'Units'});self.assertEqual(len(json.loads(p.stdout)['result']['points']),4)
 def test_invalid_column_rejected(self):
  p=self.run_engine('render',{'type':'bar','x':'password'});self.assertNotEqual(p.returncode,0);self.assertFalse(json.loads(p.stdout)['ok'])
if __name__=='__main__':unittest.main(verbosity=2)
