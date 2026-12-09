import json, tempfile, unittest
from pathlib import Path
from python_engine.phase56_reliability import (DeliveryError, enqueue, save_routes, process_batch, stats, replay_dead_letter)

WS='a'*24
B1='1'*16
B2='2'*16
R1='a'*16

class Phase56Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        b=self.root/'storage'/'phase55'/'7'/WS; b.mkdir(parents=True)
        (b/'brokers.json').write_text(json.dumps({'brokers':[{'id':B1,'enabled':True},{'id':B2,'enabled':True}]}))
        save_routes(self.root,7,WS,[{'id':R1,'name':'primary-fallback','event_type':'*','topic':'events','brokers':[B1,B2],'max_attempts':3,'base_delay':5}])
    def tearDown(self): self.tmp.cleanup()
    def test_enqueue_and_duplicate_idempotency(self):
        did='f'*32
        self.assertEqual(enqueue(self.root,7,WS,{'value':1},R1,did),did)
        self.assertEqual(enqueue(self.root,7,WS,{'value':1},R1,did),did)
        self.assertEqual(stats(self.root,7,WS)['total'],1)
    def test_primary_failure_uses_fallback(self):
        enqueue(self.root,7,WS,{'value':2},R1)
        attempts=[]
        def pub(b,e):
            attempts.append(b)
            if b==B1: raise RuntimeError('primary down')
        result=process_batch(self.root,7,WS,now=100,publisher=pub)
        self.assertEqual(attempts,[B1,B2]); self.assertEqual(result['delivered'],1)
        self.assertEqual(stats(self.root,7,WS)['delivered'],1)
    def test_all_brokers_failure_schedules_backoff(self):
        enqueue(self.root,7,WS,{'value':3},R1)
        result=process_batch(self.root,7,WS,now=100,publisher=lambda b,e: (_ for _ in ()).throw(RuntimeError('offline')))
        self.assertEqual(result['retry_scheduled'],1)
        rows=[json.loads(x) for x in (self.root/'storage'/'phase56'/'7'/WS/'outbox.jsonl').read_text().splitlines()]
        self.assertEqual(rows[0]['next_attempt_at'],105)
    def test_max_attempts_dead_letters(self):
        enqueue(self.root,7,WS,{'value':4},R1)
        pub=lambda b,e: (_ for _ in ()).throw(RuntimeError('offline'))
        process_batch(self.root,7,WS,now=100,publisher=pub)
        process_batch(self.root,7,WS,now=110,publisher=pub)
        result=process_batch(self.root,7,WS,now=130,publisher=pub)
        self.assertEqual(result['dead_lettered'],1)
        self.assertEqual(stats(self.root,7,WS)['dead'],1)
    def test_dead_letter_replay(self):
        enqueue(self.root,7,WS,{'value':5},R1)
        pub=lambda b,e: (_ for _ in ()).throw(RuntimeError('offline'))
        for t in (100,110,130): process_batch(self.root,7,WS,now=t,publisher=pub)
        dead=[json.loads(x) for x in (self.root/'storage'/'phase56'/'7'/WS/'dead-letter.jsonl').read_text().splitlines()]
        self.assertTrue(replay_dead_letter(self.root,7,WS,dead[0]['delivery_id']))
        self.assertEqual(stats(self.root,7,WS)['pending'],1)
    def test_invalid_route_rejected(self):
        with self.assertRaises(DeliveryError): save_routes(self.root,7,WS,[{'id':'bad','brokers':[B1]}])
    def test_invalid_workspace_rejected(self):
        with self.assertRaises(DeliveryError): enqueue(self.root,7,'../../etc',{'x':1})
    def test_invalid_event_rejected(self):
        with self.assertRaises(DeliveryError): enqueue(self.root,7,WS,['not','object'])

if __name__=='__main__': unittest.main()
