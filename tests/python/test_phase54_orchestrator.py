import json, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'python_engine'))
from phase54_orchestrator import validate_pipeline, apply_stages, save_pipeline, run_pipeline_partition

class Phase54Tests(unittest.TestCase):
    def setUp(self): self.tmp=Path(tempfile.mkdtemp())
    def pipeline(self, stages=None): return {'id':'a1b2c3d4e5f6','name':'Test pipeline','enabled':True,'stages':stages or []}
    def test_pipeline_validation(self):
        p=validate_pipeline(self.pipeline([{'type':'filter','metric':'amount','op':'gte','value':10}]))
        self.assertEqual(p['id'],'a1b2c3d4e5f6')
        with self.assertRaises(ValueError): validate_pipeline({'id':'bad','name':'x','stages':[]})
    def test_stage_transformations(self):
        ev={'event_id':'e1','event_type':'sale','epoch':10,'metrics':{'amount':20}}
        stages=[{'type':'multiply_metric','source':'amount','factor':2},{'type':'derive_metric','source':'amount','target':'net','operation':'subtract','operand':5},{'type':'rename_metric','source':'net','target':'revenue'},{'type':'tag','key':'pipeline','value':'gold'}]
        out=apply_stages(ev,stages)
        self.assertEqual(out['metrics'],{'amount':40.0,'revenue':35.0})
        self.assertEqual(out['tags']['pipeline'],'gold')
        self.assertEqual(ev['metrics']['amount'],20)
    def test_filter_drops_nonmatching(self):
        ev={'metrics':{'amount':4}}
        self.assertIsNone(apply_stages(ev,[{'type':'filter','metric':'amount','op':'gte','value':5}]))
        self.assertIsNotNone(apply_stages(ev,[{'type':'filter','metric':'amount','op':'lt','value':5}]))
    def test_divide_by_zero_fails(self):
        with self.assertRaises(ValueError): apply_stages({'metrics':{'x':2}},[{'type':'derive_metric','source':'x','target':'y','operation':'divide','operand':0}])
    def test_worker_transforms_and_offsets(self):
        p=self.pipeline([{'type':'multiply_metric','source':'amount','factor':3}]);save_pipeline(self.tmp,p)
        src=self.tmp/'partition-00.jsonl';src.write_text(json.dumps({'event_id':'e1','event_type':'sale','epoch':1,'metrics':{'amount':4}})+'\n',encoding='utf-8')
        r=run_pipeline_partition(self.tmp,p,0)
        self.assertEqual(r['processed'],1);self.assertEqual(r['failed'],0)
        out=json.loads((self.tmp/'pipelines'/p['id']/'output'/'partition-00.jsonl').read_text())
        self.assertEqual(out['metrics']['amount'],12.0);self.assertEqual(len(out['_phase54']['pipeline_event_id']),64)
        r2=run_pipeline_partition(self.tmp,p,0);self.assertEqual(r2['processed'],0)
    def test_worker_filters_and_deadletters(self):
        p=self.pipeline([{'type':'filter','metric':'amount','op':'gt','value':5}]);save_pipeline(self.tmp,p)
        src=self.tmp/'partition-01.jsonl';src.write_text(json.dumps({'event_id':'e1','event_type':'sale','epoch':1,'metrics':{'amount':2}})+'\n'+'not-json\n',encoding='utf-8')
        r=run_pipeline_partition(self.tmp,p,1)
        self.assertEqual(r['filtered'],1);self.assertEqual(r['failed'],1)
        self.assertEqual((self.tmp/'pipelines'/p['id']/'output'/'partition-01.jsonl').read_text(), '')
        dlq=self.tmp/'pipelines'/p['id']/'dead-letter'/'partition-01.jsonl'
        self.assertEqual(len(dlq.read_text().splitlines()),1)
    def test_disabled_pipeline_does_not_process(self):
        p=self.pipeline();p['enabled']=False
        self.assertTrue(run_pipeline_partition(self.tmp,p,0)['disabled'])
    def test_stage_limit(self):
        with self.assertRaises(ValueError): validate_pipeline(self.pipeline([{'type':'tag','key':'x','value':'y'}]*21))

if __name__=='__main__': unittest.main()
