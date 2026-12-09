import base64, hashlib, json, tempfile, unittest
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from python_engine.phase55_brokers import BrokerError, _profile, decrypt_secret

class Phase55BrokerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.uid=7; self.workspace='a'*24; self.bid='b'*16
        folder=self.root/'storage'/'phase55'/str(self.uid)/self.workspace; folder.mkdir(parents=True)
        (folder/'brokers.json').write_text(json.dumps({'brokers':[{'id':self.bid,'type':'kafka','enabled':True,'endpoint':'localhost:9092'}]}))
    def tearDown(self): self.tmp.cleanup()
    def test_loads_scoped_profile(self): self.assertEqual(_profile(self.root,self.uid,self.workspace,self.bid)['type'],'kafka')
    def test_missing_profile_rejected(self):
        with self.assertRaises(BrokerError): _profile(self.root,self.uid,self.workspace,'c'*16)
    def test_disabled_profile_rejected(self):
        p=self.root/'storage'/'phase55'/str(self.uid)/self.workspace/'brokers.json';p.write_text(json.dumps({'brokers':[{'id':self.bid,'enabled':False}]}))
        with self.assertRaises(BrokerError): _profile(self.root,self.uid,self.workspace,self.bid)
    def test_invalid_workspace_rejected(self):
        with self.assertRaises(BrokerError): _profile(self.root,self.uid,'../bad',self.bid)
    def test_bad_key_rejected(self):
        with self.assertRaises(BrokerError): decrypt_secret('AAAA','short')
    def test_bad_ciphertext_rejected(self):
        with self.assertRaises(BrokerError): decrypt_secret('not-base64','a'*64)
    def test_php_vault_ciphertext_decrypts(self):
        key='12'*32; nonce=b'0123456789ab'; plain=b'broker-password'; tag_cipher=AESGCM(bytes.fromhex(key)).encrypt(nonce,plain,b'DESHCS-PHASE55'); packed=base64.b64encode(nonce+tag_cipher[-16:]+tag_cipher[:-16]).decode()
        self.assertEqual(decrypt_secret(packed,key),plain.decode())

if __name__=='__main__': unittest.main()
