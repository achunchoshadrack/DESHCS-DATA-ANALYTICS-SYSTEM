import json
import tempfile
import unittest
from pathlib import Path
from phase53_stream import (aggregate_windows, compact_partitions, read_dead_letters,
    replay_dead_letter, retry_delay, transform_event, validate_schema, broker_status)

class Phase53Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def event(self, eid='e1', epoch=120, metrics=None):
        return {'event_id':eid,'event_type':'orders.created','epoch':epoch,'metrics':metrics or {'amount':10}}
    def test_schema_required_and_types(self):
        self.assertTrue(validate_schema(self.event()))
        with self.assertRaises(ValueError): validate_schema({'event_type':'x'})
        with self.assertRaises(ValueError): validate_schema(self.event(metrics={'amount':'bad'}))
        self.assertTrue(validate_schema(self.event(metrics={'region':'west'}), {'metric_types':{'region':'string'}}))
    def test_transform_rename_scale_and_drop(self):
        ev=self.event();ev['secret']='x'
        out=transform_event(ev, {'rename_metrics':{'amount':'revenue'},'multiply_metrics':{'revenue':2},'drop_fields':['secret']})
        self.assertEqual(out['metrics']['revenue'],20);self.assertNotIn('secret',out);self.assertTrue(out['phase53_transformed'])
        self.assertEqual(ev['metrics']['amount'],10)
    def test_rolling_windows(self):
        rows=[self.event('a',61,{'x':2}),self.event('b',62,{'x':4}),self.event('c',121,{'x':8})]
        out=aggregate_windows(rows,60)
        self.assertEqual(out['60']['x']['count'],2);self.assertEqual(out['60']['x']['average'],3);self.assertEqual(out['120']['x']['max'],8)
    def test_retry_backoff_is_capped(self):
        self.assertEqual(retry_delay(1),2);self.assertEqual(retry_delay(4),16);self.assertEqual(retry_delay(30),300)
    def test_dlq_replay_appends_and_audits(self):
        ev=self.event();(self.base/'dead-letter.jsonl').write_text(json.dumps({'partition':2,'raw':json.dumps(ev),'error':'bad'})+'\n')
        result=replay_dead_letter(self.base,1)
        self.assertEqual(result['partition'],2);self.assertEqual(json.loads((self.base/'partition-02.jsonl').read_text())['event_id'],'e1')
        self.assertTrue((self.base/'phase53-replay-audit.jsonl').exists());self.assertEqual(len(read_dead_letters(self.base/'dead-letter.jsonl')),1)
    def test_dlq_replay_rejects_invalid_event(self):
        (self.base/'dead-letter.jsonl').write_text(json.dumps({'partition':0,'raw':'{}'})+'\n')
        with self.assertRaises(ValueError): replay_dead_letter(self.base,1)
    def test_compaction_dry_run_then_commit_resets_offsets(self):
        p=self.base/'partition-00.jsonl';p.write_text(json.dumps(self.event('old',10))+'\n'+json.dumps(self.event('new',990))+'\n')
        state=self.base/'groups'/'analytics'/'partition-00.json';state.parent.mkdir(parents=True);state.write_text(json.dumps({'offset':99,'processed':2,'seen_ids':['x'],'metrics':{'a':1}}))
        preview=compact_partitions(self.base,100,now=1000,dry_run=True)
        self.assertEqual(preview['removed'],1);self.assertEqual(len(p.read_text().splitlines()),2)
        done=compact_partitions(self.base,100,now=1000,dry_run=False)
        self.assertEqual(done['removed'],1);self.assertEqual(len(p.read_text().splitlines()),1)
        state2=json.loads(state.read_text());self.assertEqual(state2['offset'],0);self.assertEqual(state2['seen_ids'],[])
    def test_status_reports_lag_and_groups(self):
        p=self.base/'partition-00.jsonl';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}\n{}\n')
        state=self.base/'groups'/'analytics'/'partition-00.json';state.parent.mkdir(parents=True);state.write_text(json.dumps({'processed':1,'offset':3}))
        status=broker_status(self.base);self.assertEqual(status['total_events'],2);self.assertEqual(status['total_pending'],1)

if __name__=='__main__': unittest.main()
