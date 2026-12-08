"""Check bounded decision models, then exercise the Python implementation on their vectors."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mc_mod_workflows.releasing import eligible
from mc_mod_workflows.io import Refused
from mc_mod_workflows.project import providers_on_publication
from mc_mod_workflows.providers.publish_providers import promote
from mc_mod_workflows.providers.provider_http import Refused as ProviderRefused
from tools.tests.test_provider_promotion import State, Adapter


def conformance(vectors, directory, eligibility=eligible):
    for row in vectors['eligible']:
        identity, origin, exact, branch, push, passed, workflow = row['flags']
        run = {'id': 12 if identity else None, 'run_attempt': 1, 'head_repository': {'full_name': 'fixture/mod' if origin else 'foreign/mod'},
               'head_sha': 'a'*40 if exact else 'b'*40, 'head_branch': 'main' if branch else 'other',
               'event': 'push' if push else 'pull_request', 'status': 'completed',
               'conclusion': 'success' if passed else 'failure',
               'path': '.github/workflows/build.yml' if workflow else '.github/workflows/other.yml'}
        actual = True
        try: eligibility(run, 'fixture/mod', 'a'*40, 'main', 'build.yml')
        except Refused: actual = False
        if actual != row['value']: raise AssertionError('Python source-eligibility decision differs from compiled Bend')
    (directory/'exact.jar').write_bytes(b'Fixture bytes only; no provider upload')
    for row in vectors['create']:
        entered, remote, publish, persisted = row['flags']
        state, adapter = State(), Adapter()
        entry = {'key': 'a'*64, 'intentDigest': 'b'*64, 'filename': 'exact.jar'}
        if entered: state.records[entry['key']] = {'state': 'unknown', 'intentDigest': entry['intentDigest']}
        if remote: adapter.value = {'id': 'original-id'}
        state.fail_write = not persisted
        try: promote(entry, adapter, state, directory, 'publish' if publish else 'verify')
        except ProviderRefused: pass
        if bool(adapter.writes) != row['value']: raise AssertionError('Python upload-entry decision differs from compiled Bend')
    for row in vectors['selected']:
        enabled, requested = row['flags']
        config = {'providers': {'enabled': enabled, 'profile': 'mod-v1',
                               'trigger': 'published' if requested else 'manual'}}
        if providers_on_publication(config) != row['value']:
            raise AssertionError('Python provider-trigger decision differs from compiled Bend')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bend', default=os.environ.get('BEND_BIN') or shutil.which('bend'))
    parser.add_argument('--lean', default=os.environ.get('LEAN_BIN') or shutil.which('lean'))
    args = parser.parse_args()
    if not args.bend or not args.lean: parser.error('Supply the pinned Bend and Lean executables via --bend/--lean or BEND_BIN/LEAN_BIN')
    bend, lean = Path(args.bend).resolve(), Path(args.lean).resolve()
    pin = json.loads((ROOT/'proofs/toolchain.json').read_text())
    env = dict(os.environ, BEND_NO_TELEMETRY='1', PATH=str(lean.parent)+os.pathsep+os.environ.get('PATH',''))
    bend_version = subprocess.check_output([str(bend),'version'], env=env, text=True).strip()
    lean_version = subprocess.check_output([str(lean),'--version'], env=env, text=True).strip()
    if bend_version != 'bend '+pin['bend'] or not lean_version.startswith('Lean (version '+pin['lean']+','):
        raise ValueError('Proof tools differ from the inspected version pins')
    out = ROOT/'build/proofs'/('attempt-'+uuid.uuid4().hex); out.mkdir(parents=True)
    verdict = subprocess.check_output([str(bend),'proofs/PROOF.bend','--verdict'],cwd=ROOT,env=env,text=True)
    if 'ALL PROOFS CHECK' not in verdict or 'SOME PROOFS FAIL' in verdict: raise ValueError('Bend kernel refused model laws')
    subprocess.run([str(lean),'-DwarningAsError=true','proofs/Decisions.lean'],cwd=ROOT,env=env,check=True)
    subprocess.run([str(bend),'proofs/MODEL.bend','-o',str(out/'model.mjs')],cwd=ROOT,env=env,check=True)
    javascript = '''import Model from MODEL_URL;
const vectors={eligible:[],create:[],selected:[]};
for(const [name,count,fn] of [['eligible',7,'eligible'],['create',4,'may_create'],['selected',2,'selected']])
 for(let bits=0;bits<(1<<count);bits++){
  const flags=Array.from({length:count},(_,n)=>Boolean(bits&(1<<n)));
  vectors[name].push({flags,value:Model[fn](...flags)});
 }
console.log(JSON.stringify(vectors));'''.replace('MODEL_URL',json.dumps((out/'model.mjs').as_uri()))
    vectors = json.loads(subprocess.check_output(['node','--input-type=module','-'],input=javascript,text=True,env=env))
    (out/'vectors.json').write_text(json.dumps(vectors,indent=2)+'\n')
    conformance(vectors,out)
    try: conformance(vectors,out,eligibility=lambda *args: None)
    except AssertionError: bridge_refused = True
    else: raise ValueError('The implementation bridge did not detect an always-accept eligibility mutation')
    negative = out/'negative'; negative.mkdir()
    for name in ['MODEL.bend','LAWS.bend','PROOF.bend']: shutil.copyfile(ROOT/'proofs'/name,negative/name)
    path = negative/'MODEL.bend'; source = path.read_text()
    if source.count('Bool.not(entered)') != 1: raise ValueError('Mutation site changed')
    path.write_text(source.replace('Bool.not(entered)','entered'))
    bad = subprocess.run([str(bend),str(negative/'PROOF.bend'),'--verdict'],cwd=ROOT,env=env,text=True,capture_output=True)
    (out/'negative-verdict.txt').write_text(bad.stdout+bad.stderr)
    if bad.returncode == 0 or 'SOME PROOFS FAIL' not in bad.stdout+bad.stderr:
        raise ValueError('Bend did not refuse the deliberate uncertain-upload guard mutation')
    files = [*sorted((ROOT/'proofs').glob('*')), Path(__file__),ROOT/'mc_mod_workflows/releasing.py',
             ROOT/'mc_mod_workflows/providers/publish_providers.py',ROOT/'mc_mod_workflows/project.py',
             ROOT/'mc_mod_workflows/providers/provider_state.py', ROOT/'mc_mod_workflows/provider_commands.py',
             ROOT/'mc_mod_workflows/wrappers.py',
             ROOT/'tools/tests/test_provider_promotion.py']
    result = {'status':'PASS','source':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'dirty':bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT)),
        'bend':bend_version,'lean':lean_version,'node':subprocess.check_output(['node','--version'],text=True).strip(),'verdict':verdict.strip(),
        'vectors':{name:len(rows) for name,rows in vectors.items()},'modelMutationRefused':True,
        'implementationBridgeMutationRefused':bridge_refused,
        'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()},
        'scope':'Explicit Boolean decision models and finite Python conformance with simulated remote services. Not proofs of YAML/GitHub execution, complete Python code, filesystems, hashes, API durability, moderation, or native behavior.'}
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':'PASS','vectors':result['vectors'],'receipt':str(out/'receipt.json')}))


if __name__ == '__main__': main()
