import json, os, tempfile, unittest, zipfile
from pathlib import Path
from python_engine.phase59_compliance import configure_policy, security_audit, create_backup, verify_backup, list_backups

WS='a'*24
class Phase59Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
  self.data=self.root/'storage'/'phase56'/'7'/WS; self.data.mkdir(parents=True)
  (self.data/'events.jsonl').write_text('{"delivery_id":"x","status":"delivered"}\n',encoding='utf-8')
  self.broker=self.root/'storage'/'phase55'/'7'/WS; self.broker.mkdir(parents=True)
  (self.broker/'brokers.json').write_text('{"brokers":[{"id":"b","password_encrypted":"nonce:tag:cipher"}]}',encoding='utf-8')
  os.environ.pop('DESHCS_BACKUP_SIGNING_KEY',None)
 def tearDown(self): self.tmp.cleanup(); os.environ.pop('DESHCS_BACKUP_SIGNING_KEY',None)
 def test_create_and_verify_backup(self):
  result=create_backup(self.root,7,WS,now=1000); self.assertEqual(result['file_count'],2)
  self.assertTrue(verify_backup(self.root,7,WS,result['backup_id'])['verified'])
 def test_tampered_archive_entry_fails_integrity(self):
  b=create_backup(self.root,7,WS,now=1001); path=self.root/'storage'/'phase59'/'7'/WS/'backups'/f"backup-{b['backup_id']}.zip"
  with zipfile.ZipFile(path,'a') as z:z.writestr('storage/phase56/7/'+WS+'/events.jsonl','tampered')
  r=verify_backup(self.root,7,WS,b['backup_id']); self.assertFalse(r['verified']); self.assertTrue(any('Duplicate' in x or 'Integrity' in x for x in r['errors']))
 def test_plaintext_secret_blocks_backup(self):
  (self.data/'bad.json').write_text(json.dumps({'api_key':'do-not-store'}))
  audit=security_audit(self.root,7,WS); self.assertEqual(audit['status'],'review_required')
  with self.assertRaises(ValueError):create_backup(self.root,7,WS)
 def test_encrypted_secret_is_not_flagged(self):
  self.assertEqual(security_audit(self.root,7,WS)['status'],'no_findings')
 def test_workspace_isolation(self):
  b=create_backup(self.root,7,WS,now=1002)
  with self.assertRaises(FileNotFoundError):verify_backup(self.root,8,WS,b['backup_id'])
 def test_hmac_required_and_verified(self):
  os.environ['DESHCS_BACKUP_SIGNING_KEY']='K'*40
  configure_policy(self.root,7,WS,{'require_hmac':True})
  b=create_backup(self.root,7,WS,now=1003); self.assertTrue(b['signed']); self.assertTrue(verify_backup(self.root,7,WS,b['backup_id'])['verified'])
 def test_hmac_key_must_exist_when_required(self):
  with self.assertRaises(ValueError):configure_policy(self.root,7,WS,{'require_hmac':True})
 def test_retention_prunes_old_archives(self):
  configure_policy(self.root,7,WS,{'retention_count':2})
  for n in (1004,1005,1006):create_backup(self.root,7,WS,now=n)
  self.assertEqual(len(list_backups(self.root,7,WS)),2)
 def test_disabled_policy_blocks_backup(self):
  configure_policy(self.root,7,WS,{'enabled':False})
  with self.assertRaises(ValueError):create_backup(self.root,7,WS)
 def test_invalid_workspace_rejected(self):
  with self.assertRaises(Exception):create_backup(self.root,7,'../escape')
if __name__=='__main__':unittest.main()
