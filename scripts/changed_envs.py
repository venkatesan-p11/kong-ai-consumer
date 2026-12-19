import json,os,subprocess
from pathlib import Path
all_env=['dev','qa','preprod','prod']
if os.environ['EVENT_NAME']=='workflow_dispatch':
 selected=[os.environ['MANUAL_ENV']]
else:
 base=os.environ.get('BASE_SHA','');head=os.environ.get('HEAD_SHA','HEAD')
 try:
  files=subprocess.check_output(['git','diff','--name-only',base,head],text=True).splitlines()
 except subprocess.CalledProcessError:
  raise SystemExit('Cannot determine changed environments; aborting safely')
 if any(f.startswith(('terraform/','modules/')) for f in files):selected=all_env
 else:selected=[e for e in all_env if any(f.startswith('environments/'+e+'/') for f in files)]
with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('environments='+json.dumps(selected)+'\n')
print('Selected environments:',selected)
