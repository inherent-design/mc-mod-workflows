"""Promote this repository's checked source archive; no mod release or rebuild."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

# Invoked as a script from its exact tagged checkout.
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mc_mod_workflows.__main__ import download_checks
from mc_mod_workflows.github_release import ReleaseState, deliver
from mc_mod_workflows.io import hashes, read_json, write_json
from mc_mod_workflows.project import git
from mc_mod_workflows.providers.provider_http import Http
from mc_mod_workflows.providers.provider_state import Github
from mc_mod_workflows.releasing import eligible, require


def main(tag):
    require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag),'Select stable tooling tag')
    sha=git(ROOT,'rev-parse','HEAD')
    require(not git(ROOT,'status','--porcelain') and git(ROOT,'rev-parse',tag+'^{commit}')==sha
            and (ROOT/'VERSION').read_text().strip()==tag[1:],'Tooling tag/source/version differs')
    api=Github(Http(),'inherent-design/mc-mod-workflows',os.environ.get('GH_TOKEN'))
    runs=api.api(f'actions/workflows/check.yml/runs?branch=main&event=push&status=success&head_sha={sha}&per_page=100')['workflow_runs']
    require(bool(runs),'Finish exact main checks before tooling release')
    run=api.api('actions/runs/'+str(max(runs,key=lambda r:r['id'])['id']))
    eligible(run,api.repository,sha,'main','check.yml')
    inventory=api.api(f'actions/runs/{run["id"]}/artifacts?per_page=100')
    require(inventory['total_count']==len(inventory['artifacts'])<=100,'Incomplete artifact list')
    selected=[a for a in inventory['artifacts'] if a['name']=='tooling-source']
    require(len(selected)==1 and not selected[0]['expired'] and re.fullmatch(r'sha256:[a-f0-9]{64}',selected[0].get('digest','')),
            'Missing exact checked tooling archive/digest')
    selection={'sha':sha,'runId':run['id'],'runAttempt':run['run_attempt'],'run':run,'artifacts':selected}
    out=ROOT/'build/tooling-release'/('attempt-'+os.environ.get('GITHUB_RUN_ID','local')+'-'+os.environ.get('GITHUB_RUN_ATTEMPT','1'))
    out.mkdir(parents=True,exist_ok=False);write_json(out/'selection.json',selection)
    download_checks(api,selection,out/'checks')
    checked=out/'checks/tooling-source';r=read_json(checked/'tooling-check.json')
    require(r['schemaVersion']==1 and r['kind']=='tooling-check' and r['status']=='succeeded'
            and r['sourceSha']==sha and r['repository']==api.repository and r['version']==tag[1:]
            and r['runId']==run['id'] and r['runAttempt']==run['run_attempt'] and r['command']==['mise','run','check'],
            'Tooling check envelope differs')
    name=f'mc-mod-workflows-{tag[1:]}-source.zip'
    require({p.name for p in checked.iterdir()}=={name,'tooling-check.json'},'Tooling artifact membership differs')
    require(r['artifact']['filename']==name and hashes(checked/name)=={k:r['artifact'][k] for k in ['size','sha256','sha512']},'Checked tooling bytes differ')
    staged=out/'staged';staged.mkdir()
    (staged/name).write_bytes((checked/name).read_bytes())
    notes=(ROOT/'RELEASE_NOTES.md').read_bytes()
    require(bool(notes.strip()),'Inspect tooling release notes first')
    manifest={'schemaVersion':1,'kind':'tooling-release','project':{'displayName':'Minecraft mod workflows'},
        'source':{'repository':api.repository,'sha':sha},'version':tag[1:],'tag':tag,'channel':'release',
        'checks':{'runId':run['id'],'runAttempt':run['run_attempt'],'artifactIds':[selected[0]['id']]},
        'artifacts':[{'filename':name,**hashes(staged/name)}],
        'notes':{'selectedSha256':hashlib.sha256(notes).hexdigest()}}
    write_json(staged/'release-manifest.json',manifest);(staged/'selected-notes.md').write_bytes(notes)
    for algorithm,filename in [('sha256','SHA256SUMS'),('sha512','SHA512SUMS')]:
        (staged/filename).write_text(''.join(hashlib.new(algorithm,(staged/n).read_bytes()).hexdigest()+'  '+n+'\n' for n in sorted([name,'release-manifest.json'])))
    state=ReleaseState(api);state.initialize()
    receipt=deliver(api,state,staged,publish=True,may_publish=True)
    write_json(out/'release-result.json',receipt);print(json.dumps(receipt))

if __name__=='__main__':main(sys.argv[1])
