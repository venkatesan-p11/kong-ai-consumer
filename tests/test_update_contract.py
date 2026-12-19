import json,sys,tempfile,unittest,uuid
from pathlib import Path
sys.path.insert(0,'scripts')
from update_contract import update
class ContractTests(unittest.TestCase):
 def test_environment_isolation_and_existing_group(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for e in ('dev','qa','preprod','prod'):
    p=root/'environments'/e/'onboarding.json';p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({'gateway_id':str(uuid.uuid4()),'consumers':{},'groups':{},'memberships':{}}))
   body="""### Environment\n\ndev\n\n### Consumer name\n\ntest\n\n### Consumer display name\n\ntest\n\n### Consumer type\n\noauth\n\n### OAuth custom ID\n\nazpxyvxydydy\n\n### Group action\n\nexisting\n\n### Existing group UUID (for existing)\n\nc24bc436-845e-4369-a53e-e79cf96ff3ff\n"""
   self.assertEqual(update(root,body),'dev')
   self.assertIn('test',json.loads((root/'environments/dev/onboarding.json').read_text())['consumers'])
   self.assertEqual(json.loads((root/'environments/qa/onboarding.json').read_text())['consumers'],{})
 def test_reject_invalid_environment(self):
  with self.assertRaises(ValueError):update(Path('.'),'### Environment\n\ninvalid\n')
if __name__=='__main__':unittest.main()
