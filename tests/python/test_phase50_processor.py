import json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'python_engine'))
from phase50_processor import process_stream

class Phase50ProcessorTests(unittest.TestCase):
    def setup_files(self, root):
        events=root/'events.jsonl'; rules=root/'rules.json'; state=root/'state.json'; alerts=root/'alerts.jsonl'; dead=root/'dead.jsonl'
        rules.write_text(json.dumps({'rules':[{'id':'r1','name':'Revenue threshold','metric':'revenue','event_type':'sale','operator':'gt','threshold':100,'cooldown_seconds':0,'severity':'critical','enabled':True}]}),encoding='utf-8')
        return events,rules,state,alerts,dead
    def test_threshold_event_creates_alert(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); events,rules,state,alerts,dead=self.setup_files(p)
            events.write_text(json.dumps({'event_id':'e1','event_type':'sale','metrics':{'revenue':150}})+'\n',encoding='utf-8')
            result=process_stream(events,rules,state,alerts,dead)
            self.assertEqual(result['processed'],1); self.assertEqual(result['alerts'],1)
            alert=json.loads(alerts.read_text().splitlines()[0]); self.assertEqual(alert['severity'],'critical'); self.assertEqual(alert['value'],150)
    def test_nonmatching_event_does_not_alert(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); events,rules,state,alerts,dead=self.setup_files(p)
            events.write_text(json.dumps({'event_type':'visit','metrics':{'revenue':250}})+'\n',encoding='utf-8')
            self.assertEqual(process_stream(events,rules,state,alerts,dead)['alerts'],0)
    def test_cursor_prevents_duplicate_processing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); events,rules,state,alerts,dead=self.setup_files(p)
            events.write_text(json.dumps({'event_type':'sale','metrics':{'revenue':250}})+'\n',encoding='utf-8')
            process_stream(events,rules,state,alerts,dead); second=process_stream(events,rules,state,alerts,dead)
            self.assertEqual(second['processed'],0); self.assertEqual(len(alerts.read_text().splitlines()),1)
    def test_malformed_event_goes_to_deadletter_and_advances_cursor(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); events,rules,state,alerts,dead=self.setup_files(p)
            events.write_text('{bad json}\n'+json.dumps({'event_type':'sale','metrics':{'revenue':2}})+'\n',encoding='utf-8')
            result=process_stream(events,rules,state,alerts,dead)
            self.assertEqual(result['failed'],1); self.assertEqual(result['processed'],1); self.assertEqual(len(dead.read_text().splitlines()),1)
    def test_disabled_rule_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); events,rules,state,alerts,dead=self.setup_files(p)
            cfg=json.loads(rules.read_text());cfg['rules'][0]['enabled']=False;rules.write_text(json.dumps(cfg))
            events.write_text(json.dumps({'event_type':'sale','metrics':{'revenue':999}})+'\n')
            self.assertEqual(process_stream(events,rules,state,alerts,dead)['alerts'],0)

if __name__=='__main__': unittest.main()
