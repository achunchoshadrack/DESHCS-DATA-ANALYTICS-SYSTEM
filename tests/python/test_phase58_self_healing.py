import json, tempfile, unittest
from pathlib import Path
from python_engine.phase58_self_healing import configure_policy, run_once, list_incidents, acknowledge_incident
from python_engine.phase57_observability import configure_alerts
WS='c'*24
class Phase58Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.base=self.root/'storage'/'phase56'/'8'/WS; self.base.mkdir(parents=True)
 def tearDown(self): self.tmp.cleanup()
 def stale_worker_alert(self, now=1000):
  configure_alerts(self.root,8,WS,{'pending_warning':2,'pending_critical':4,'dead_warning':5,'failure_rate_warning':50,'latency_warning_ms':5000,'worker_stale_seconds':30})
  (self.base/'outbox.jsonl').write_text('\n'.join(json.dumps({'status':'pending'}) for _ in range(4)))
 def test_creates_incident_from_alert(self):
  self.stale_worker_alert(); result=run_once(self.root,8,WS,now=1000)
  self.assertTrue(any(x['code']=='queue_depth_critical' for x in result['incidents']))
 def test_incident_deduplication(self):
  self.stale_worker_alert(); run_once(self.root,8,WS,now=1000); run_once(self.root,8,WS,now=1001)
  self.assertEqual(len([x for x in list_incidents(self.root,8,WS) if x['code']=='queue_depth_critical']),1)
 def test_stale_worker_emits_restart_request(self):
  self.stale_worker_alert(); r=run_once(self.root,8,WS,now=1000)
  self.assertTrue(any(x['kind']=='worker_restart' for x in r['recovery_requests']))
  self.assertTrue((self.base/'recovery-requests'/'worker-restart.json').exists())
 def test_critical_queue_emits_review_signal_not_replay(self):
  self.stale_worker_alert(); configure_policy(self.root,8,WS,{'queue_recovery_threshold':4}); r=run_once(self.root,8,WS,now=1000)
  self.assertTrue(any(x['kind']=='queue_recovery_review' for x in r['recovery_requests']))
  self.assertFalse((self.base/'outbox.jsonl').read_text().count('replayed_at')>0)
 def test_policy_bounds(self):
  p=configure_policy(self.root,8,WS,{'incident_cooldown_seconds':1,'queue_recovery_threshold':99999999,'max_open_incidents':9999})
  self.assertEqual(p['incident_cooldown_seconds'],30); self.assertEqual(p['queue_recovery_threshold'],1000000); self.assertEqual(p['max_open_incidents'],500)
 def test_disabled_policy_prevents_actions(self):
  self.stale_worker_alert(); configure_policy(self.root,8,WS,{'enabled':False})
  r=run_once(self.root,8,WS,now=1000); self.assertFalse(r['enabled']); self.assertEqual(r['recovery_requests'],[])
 def test_acknowledge_incident(self):
  self.stale_worker_alert(); run_once(self.root,8,WS,now=1000); inc=list_incidents(self.root,8,WS)[0]
  self.assertTrue(acknowledge_incident(self.root,8,WS,inc['incident_id'],'tester'))
  self.assertEqual(list_incidents(self.root,8,WS)[0]['status'],'acknowledged')
 def test_invalid_workspace_rejected(self):
  with self.assertRaises(Exception): run_once(self.root,8,'../escape',now=1000)
if __name__=='__main__': unittest.main()
