import json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'python_engine'))
from phase51_monitor import process_stream

class Phase51MonitorTests(unittest.TestCase):
    def setup(self, root):
        events=root/'events.jsonl'; state=root/'state.json'; anomalies=root/'anomalies.json'; snapshot=root/'snapshot.json'; config=root/'config.json'
        config.write_text(json.dumps({'enabled':True,'window_size':20,'min_samples':5,'z_threshold':2.5,'correlation_window_seconds':300}),encoding='utf-8')
        return events,state,anomalies,snapshot,config
    def test_detects_spike_after_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); files=self.setup(p); events=files[0]
            rows=[{'event_id':str(i),'event_type':'sale','epoch':100+i,'metrics':{'revenue':10+i%2}} for i in range(10)]
            rows.append({'event_id':'spike','event_type':'sale','epoch':120,'metrics':{'revenue':100}})
            events.write_text('\n'.join(json.dumps(x) for x in rows)+'\n',encoding='utf-8')
            result=process_stream(*files)
            self.assertEqual(result['processed'],11); self.assertGreaterEqual(result['anomalies'],1)
            data=json.loads(files[2].read_text()); self.assertTrue(any(x.get('metric')=='revenue' and x.get('record_type')=='anomaly' for x in data))
    def test_no_anomaly_during_stable_values(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); files=self.setup(p)
            files[0].write_text('\n'.join(json.dumps({'event_type':'view','epoch':i+1,'metrics':{'count':5}}) for i in range(12))+'\n')
            result=process_stream(*files); self.assertEqual(result['anomalies'],0)
    def test_correlates_event_types_in_window(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); files=self.setup(p)
            rows=[{'event_type':'login','epoch':100,'metrics':{}},{'event_type':'purchase','epoch':110,'metrics':{}}]
            files[0].write_text('\n'.join(json.dumps(x) for x in rows)+'\n')
            result=process_stream(*files); self.assertEqual(result['correlations'],1)
            data=json.loads(files[2].read_text()); self.assertTrue(any(x.get('record_type')=='correlation' for x in data))
    def test_cursor_avoids_duplicate_processing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); files=self.setup(p)
            files[0].write_text(json.dumps({'event_type':'view','epoch':1,'metrics':{'count':2}})+'\n')
            process_stream(*files); second=process_stream(*files); self.assertEqual(second['processed'],0)
    def test_bad_json_is_counted_and_cursor_advances(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); files=self.setup(p)
            files[0].write_text('{bad}\n'+json.dumps({'event_type':'view','epoch':2,'metrics':{'count':1}})+'\n')
            result=process_stream(*files); self.assertEqual(result['failed'],1); self.assertEqual(result['processed'],1)
    def test_empty_or_nonfinite_metrics_are_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); files=self.setup(p)
            files[0].write_text(json.dumps({'event_type':'x','metrics':{'bad':'NaN','ok':2}})+'\n')
            result=process_stream(*files); self.assertEqual(result['metrics'],1)

if __name__=='__main__': unittest.main()
