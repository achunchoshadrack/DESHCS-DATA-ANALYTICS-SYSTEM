import json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python_engine"))
from phase49_stream import summarize

class Phase49StreamTests(unittest.TestCase):
    def test_empty_stream(self):
        with tempfile.TemporaryDirectory() as d:
            r=summarize(Path(d)/'missing.jsonl'); self.assertEqual(r['total_events'],0)
    def test_event_counts_and_metric_aggregates(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'
            rows=[{'event_type':'sale','timestamp':'2026-01-01T00:00:00+00:00','metrics':{'amount':10}}, {'event_type':'sale','timestamp':'2026-01-02T00:00:00+00:00','metrics':{'amount':20}}, {'event_type':'visit','metrics':{'duration':4}}]
            p.write_text(''.join(json.dumps(x)+'\n' for x in rows),encoding='utf-8')
            r=summarize(p); self.assertEqual(r['total_events'],3); self.assertEqual(r['types']['sale'],2); self.assertEqual(r['metrics']['amount']['average'],15); self.assertEqual(r['metrics']['amount']['min'],10); self.assertEqual(r['metrics']['amount']['max'],20)
    def test_malformed_lines_are_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'; p.write_text('{bad json}\n'+json.dumps({'event_type':'ok','metrics':{}})+'\n',encoding='utf-8')
            r=summarize(p); self.assertEqual(r['total_events'],1); self.assertEqual(r['malformed_lines'],1)
    def test_non_finite_values_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.jsonl'; p.write_text(json.dumps({'metrics':{'good':3,'bad':float('nan')}})+'\n',encoding='utf-8')
            r=summarize(p); self.assertEqual(r['metrics']['good']['average'],3); self.assertNotIn('bad',r['metrics'])

if __name__=='__main__': unittest.main()
