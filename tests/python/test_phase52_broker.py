import json, tempfile, unittest
from pathlib import Path
from python_engine.phase52_broker import PARTITIONS, partition_for, process_partition, replay, run_once

class Phase52BrokerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.base=Path(self.tmp.name)/'storage'/'phase52'/'7'/('a'*24); self.base.mkdir(parents=True)
    def tearDown(self): self.tmp.cleanup()
    def write_event(self, event, partition=None):
        p=partition if partition is not None else partition_for(str(event.get('event_type','event'))+'|'+str(event.get('partition_key','')))
        with (self.base/f'partition-{p:02d}.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(event)+'\n')
        return p
    def test_partition_is_stable_and_bounded(self):
        self.assertEqual(partition_for('orders|x'),partition_for('orders|x'));self.assertTrue(0<=partition_for('orders|x')<PARTITIONS)
    def test_worker_aggregates_metrics(self):
        p=self.write_event({'event_id':'e1','event_type':'orders','metrics':{'amount':10}})
        result=process_partition(self.base,p)
        self.assertEqual(result['processed'],1)
        state=json.loads((self.base/'groups/analytics'/f'partition-{p:02d}.json').read_text())
        self.assertEqual(state['metrics']['amount']['sum'],10)
    def test_duplicate_event_id_is_idempotent(self):
        event={'event_id':'same','event_type':'orders','metrics':{'amount':10}};p=self.write_event(event);self.write_event(event,p)
        process_partition(self.base,p)
        state=json.loads((self.base/'groups/analytics'/f'partition-{p:02d}.json').read_text())
        self.assertEqual(state['metrics']['amount']['count'],1)
    def test_malformed_event_goes_to_dead_letter(self):
        p=2
        with (self.base/f'partition-{p:02d}.jsonl').open('a') as f:f.write('{bad json}\n')
        result=process_partition(self.base,p)
        self.assertEqual(result['dead_lettered'],1);self.assertTrue((self.base/'dead-letter.jsonl').exists())
    def test_replay_resets_offsets_and_rebuilds(self):
        p=self.write_event({'event_id':'e1','event_type':'orders','metrics':{'amount':3}});process_partition(self.base,p);replay(self.base);process_partition(self.base,p)
        state=json.loads((self.base/'groups/analytics'/f'partition-{p:02d}.json').read_text())
        self.assertEqual(state['metrics']['amount']['count'],1)
    def test_incomplete_tail_is_not_consumed(self):
        p=1
        with (self.base/f'partition-{p:02d}.jsonl').open('a') as f:f.write('{"event_id":"partial"')
        result=process_partition(self.base,p);self.assertEqual(result['processed'],0);self.assertEqual(result['offset'],0)
    def test_run_once_scans_all_partitions(self):
        result=run_once(self.base);self.assertEqual(len(result['partitions']),PARTITIONS)

if __name__=='__main__':unittest.main()
