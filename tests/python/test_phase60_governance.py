import json, tempfile, unittest
from pathlib import Path
from python_engine.phase60_governance import save_policy, assess, DEFAULT_POLICY

class Phase60Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.uid=7; self.ws='a'*24
        b=self.root/'storage'/'phase56'/str(self.uid)/self.ws; b.mkdir(parents=True)
        (b/'stream.json').write_text('{"status":"ok"}')
        p=self.root/'storage'/'phase56'/str(self.uid)/self.ws
        (p/'phase59-security-audit.jsonl').write_text(json.dumps({'status':'no_findings','at':100})+'\n')
        (p/'phase59-backup-audit.jsonl').write_text(json.dumps({'action':'backup_verified','verified':True,'verified_at':100})+'\n')
        (p/'phase59-audit.jsonl').write_text(json.dumps({'action':'policy_updated','at':100})+'\n')
    def tearDown(self): self.tmp.cleanup()
    def test_default_assessment_evidence_score(self):
        r=assess(self.root,self.uid,self.ws,now=200)
        self.assertEqual(r['score'],100); self.assertEqual(r['status'],'evidence_available')
        self.assertTrue(r['evidence_manifest']['files'])
    def test_personal_data_requires_review(self):
        p=dict(DEFAULT_POLICY,personal_data_present=True,data_categories=['personal_data'])
        save_policy(self.root,self.uid,self.ws,p); r=assess(self.root,self.uid,self.ws,now=201)
        self.assertEqual(r['status'],'review_required'); self.assertTrue(any(x['control']=='privacy_review' for x in r['findings']))
    def test_cross_border_requires_review(self):
        p=dict(DEFAULT_POLICY,cross_border_transfer=True); save_policy(self.root,self.uid,self.ws,p)
        r=assess(self.root,self.uid,self.ws,now=202); self.assertEqual(r['status'],'review_required')
    def test_missing_backup_is_review(self):
        (self.root/'storage'/'phase56'/str(self.uid)/self.ws/'phase59-backup-audit.jsonl').unlink()
        r=assess(self.root,self.uid,self.ws,now=203); self.assertIn('backup_integrity',[x['control'] for x in r['findings']])
    def test_missing_secret_scan_is_review(self):
        (self.root/'storage'/'phase56'/str(self.uid)/self.ws/'phase59-security-audit.jsonl').unlink()
        r=assess(self.root,self.uid,self.ws,now=204); self.assertTrue(any(x['control']=='secret_scan' for x in r['findings']))
    def test_policy_retention_clamped(self):
        p=save_policy(self.root,self.uid,self.ws,dict(DEFAULT_POLICY,retention_days=99999))
        self.assertEqual(p['retention_days'],3650)
    def test_invalid_controls_rejected(self):
        with self.assertRaises(ValueError): save_policy(self.root,self.uid,self.ws,dict(DEFAULT_POLICY,required_controls=['bogus']))
    def test_invalid_categories_rejected(self):
        with self.assertRaises(ValueError): save_policy(self.root,self.uid,self.ws,dict(DEFAULT_POLICY,data_categories=['unknown']))
    def test_user_workspace_scoped(self):
        r=assess(self.root,self.uid,self.ws,now=205)
        self.assertEqual(r['uid'],self.uid); self.assertEqual(r['workspace_id'],self.ws)
    def test_audit_assessment_persisted(self):
        assess(self.root,self.uid,self.ws,now=206)
        p=self.root/'storage'/'phase60'/str(self.uid)/self.ws/'phase60-assessments.jsonl'
        self.assertTrue(p.exists()); self.assertEqual(len(p.read_text().splitlines()),1)
    def test_no_deletion_performed(self):
        f=self.root/'storage'/'phase56'/str(self.uid)/self.ws/'stream.json'; assess(self.root,self.uid,self.ws,now=207)
        self.assertTrue(f.exists())

if __name__=='__main__': unittest.main()
