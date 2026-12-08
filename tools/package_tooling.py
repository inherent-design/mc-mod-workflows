"""Retain the checked tooling source, not a synthetic Minecraft distribution."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
if subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip():
    raise SystemExit('Tooling source is dirty')
version=(root/'VERSION').read_text().strip()
out=root/'build/tooling-source';out.mkdir(parents=True,exist_ok=False)
name=f'mc-mod-workflows-{version}-source.zip'
with (out/name).open('xb') as stream:
    subprocess.run(['git','archive','--format=zip','--prefix=mc-mod-workflows-'+version+'/',sha],
                   cwd=root,stdout=stream,check=True,env={**os.environ,'TZ':'UTC'})
data=(out/name).read_bytes()
record={'schemaVersion':1,'kind':'tooling-check','repository':os.environ['GITHUB_REPOSITORY'],'sourceSha':sha,
        'runId':int(os.environ['GITHUB_RUN_ID']),'runAttempt':int(os.environ['GITHUB_RUN_ATTEMPT']),
        'version':version,'status':'succeeded','command':['mise','run','check'],
        'artifact':{'filename':name,'size':len(data),'sha256':hashlib.sha256(data).hexdigest(),'sha512':hashlib.sha512(data).hexdigest()}}
(out/'tooling-check.json').write_text(json.dumps(record,sort_keys=True)+'\n')
