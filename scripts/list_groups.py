import json,os,urllib.request,urllib.parse
from pathlib import Path
from update_contract import parse,ENVIRONMENTS
x=parse(Path(os.environ['ISSUE_BODY_FILE']).read_text());env=x['environment']
if env not in ENVIRONMENTS:raise ValueError('Invalid environment')
d=json.loads((Path('environments')/env/'onboarding.json').read_text())
gateway_id=d['gateway_id']
if gateway_id.startswith('REPLACE_WITH_'):raise ValueError('Configure gateway_id first')
url=os.environ['KONNECT_SERVER_URL'].rstrip('/')+'/v1/ai-gateways/'+urllib.parse.quote(gateway_id,safe='')+'/consumer-groups'
req=urllib.request.Request(url,headers={'Authorization':'Bearer '+os.environ['KONNECT_TOKEN'],'Accept':'application/json'})
with urllib.request.urlopen(req,timeout=30) as response:groups=json.load(response)
print('Existing groups in '+env.upper()+':')
for g in groups.get('data',[]):print('- '+str(g.get('name'))+' | '+str(g.get('id')))
print('To use one, edit the Issue and enter its UUID in Existing group UUID (for existing).')
