import json, os, re, sys, uuid
from pathlib import Path
FIELDS={'Environment':'environment','Consumer name':'consumer_name','Consumer display name':'consumer_display_name','Consumer type':'consumer_type','OAuth custom ID':'custom_id','Group action':'group_action','Group name (for create)':'group_name','Existing Consumer Group': 'existing_group'}
ENVIRONMENTS=('dev','qa','preprod','prod')
def parse(body):
 out={}
 for label,key in FIELDS.items():
  m=re.search(r'(?m)^### '+re.escape(label)+r'\s*\n+([^\n]+)',body)
  value=m.group(1).strip() if m else ''
  out[key]='' if value=='_No response_' else value
 return out
def update(root,body):
 x=parse(body);env=x['environment']
 if env not in ENVIRONMENTS:raise ValueError('Unsupported environment')
 if x['consumer_type'] not in ('oauth','api-key'):raise ValueError('Invalid consumer type')
 if x['group_action'] not in ('none','create','existing'):raise ValueError('Invalid group action')
 if not x['consumer_name'] or not x['consumer_display_name']:raise ValueError('Missing consumer name or display name')
 if x['group_action']=='create' and not x['group_name']:raise ValueError('Group name required')
 if x['group_action']=='existing':uuid.UUID(x['existing_group_id'])
 if x["group_action"] == "existing" and x["existing_group"] in ("", "None"): raise ValueError("Select an existing Consumer Group")
 path=root/'environments'/env/'onboarding.json';contract=json.loads(path.read_text())
 if contract['gateway_id'].startswith('REPLACE_WITH_'):raise ValueError('Configure gateway_id in '+str(path))
 uuid.UUID(contract['gateway_id'])
 key=x['consumer_name'];consumer={'name':key,'display_name':x['consumer_display_name'],'custom_id':x['custom_id'] or None,'type':x['consumer_type'],'labels':{},'managed_by':{},'policies':[]}
 if key in contract['consumers'] and contract['consumers'][key]!=consumer:raise ValueError('Consumer key already has different configuration')
 contract['consumers'][key]=consumer
 if x['group_action']!='none':
  member={'consumer_key':key}
  if x['group_action']=='create':
   group=x['group_name'];g={'name':group,'display_name':group,'labels':{},'managed_by':{},'policies':[]}
   if group in contract['groups'] and contract['groups'][group]!=g:raise ValueError('Group key already has different configuration')
   contract['groups'][group]=g;member['group_key']=group
  else:member['existing_group_id']=x['existing_group_id']
  contract['memberships'][key+'--'+(member.get('group_key') or member.get('existing_group_id'))]=member
 path.write_text(json.dumps(contract,indent=2,sort_keys=True)+'\n')
 return env
if __name__=='__main__':
 env=update(Path('.'),Path(os.environ['ISSUE_BODY_FILE']).read_text())
 if 'GITHUB_OUTPUT' in os.environ:
  with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('environment='+env+'\n')
 print('Updated',env)
