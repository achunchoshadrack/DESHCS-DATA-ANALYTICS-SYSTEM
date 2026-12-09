import json, tempfile, unittest
from pathlib import Path
from python_engine.phase57_observability import configure_alerts, collect_metrics, run_once, history, record_broker_health
from python_engine.phase56_reliability import DeliveryError

WS='b'*24
class Phase57Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.base=self.root/'storage'/'phase56'/'9'/WS; self.base.mkdir(parents=True)
    def tearDown(self): self.tmp.cleanup()
    def test_queue_and_delivery_metrics(self):
        (self.base/'outbox.jsonl').write_text('\n'.join(json.dumps(x) for x in [
            {'status':'pending','created_at':90},{'status':'delivered','created_at':80,'delivered_at':83},{'status':'dead','created_at':70}]))
        (self.base/'delivery-audit.jsonl').write_text(json.dumps({'status':'delivered','at':100})+'\n'+json.dumps({'status':'retry_scheduled','at':101})+'\n')
        m=collect_metrics(self.root,9,WS,now=110)
        self.assertEqual(m['queue']['pending'],1); self.assertEqual(m['queue']['delivered'],1); self.assertEqual(m['queue']['dead'],1)
        self.assertEqual(m['throughput']['delivered_last_hour'],1); self.assertEqual(m['latency']['average_ms'],3000)
    def test_threshold_alerts(self):
        (self.base/'outbox.jsonl').write_text('\n'.join(json.dumps({'status':'pending'}) for _ in range(3)))
        configure_alerts(self.root,9,WS,{'pending_warning':2,'pending_critical':3,'dead_warning':2,'failure_rate_warning':50,'latency_warning_ms':500,'worker_stale_seconds':20})
        m=collect_metrics(self.root,9,WS,now=100)
        codes=[x['code'] for x in m['alerts']]
        self.assertIn('queue_depth_critical',codes); self.assertIn('observability_worker_stale',codes)
    def test_invalid_workspace_is_rejected(self):
        with self.assertRaises(DeliveryError): collect_metrics(self.root,9,'../escape')
    def test_worker_writes_heartbeat_and_history(self):
        m=run_once(self.root,9,WS,now=100)
        self.assertEqual(m['worker']['status'],'online')
        self.assertEqual(len(history(self.root,9,WS)),1)
        self.assertEqual(history(self.root,9,WS)[0]['at'],100)
    def test_broker_health_latest_record(self):
        record_broker_health(self.root,9,WS,'1'*16,'healthy',12,'ok')
        m=collect_metrics(self.root,9,WS)
        self.assertEqual(m['brokers'][0]['status'],'healthy'); self.assertEqual(m['brokers'][0]['latency_ms'],12)
    def test_invalid_broker_id(self):
        with self.assertRaises(ValueError): record_broker_health(self.root,9,WS,'bad','healthy')
    def test_alert_rule_bounds_and_order(self):
        rules=configure_alerts(self.root,9,WS,{'pending_warning':9,'pending_critical':2})
        self.assertEqual(rules['pending_warning'],9); self.assertEqual(rules['pending_critical'],2)
    def test_history_limit(self):
        run_once(self.root,9,WS,now=100); run_once(self.root,9,WS,now=101)
        self.assertEqual(len(history(self.root,9,WS,1)),1)

if __name__=='__main__': unittest.main()
