"""Select immutable checks and stage inspected files. No product build is run here."""

import hashlib
import os
import re
import subprocess
import zipfile
from pathlib import Path

from .checking import inspect_artifact, inventory_names, tooling_identity
from .contracts import validate
from .io import Refused, beneath, canonical, digest, hashes, read_json, write_json
from .project import artifact_selection, git, load, targets, version


def require(value, message):
    if not value:
        raise Refused(message)


def eligible(run, repository, sha, branch, workflow):
    require(type(run.get('id')) is int and type(run.get('run_attempt')) is int,
            'Check run identity is incomplete')
    require(run.get('head_sha') == sha and run.get('head_branch') == branch
            and run.get('event') == 'push' and run.get('status') == 'completed'
            and run.get('conclusion') == 'success'
            and run.get('head_repository', {}).get('full_name') == repository
            and run.get('path') == '.github/workflows/' + workflow,
            'Require successful origin-branch push checks for the exact release commit')


def select_checks(api, config, sha, run_id=None):
    repository = config['project']['repository']
    require(api.repository == repository, 'Check transport belongs to another project')
    workflow = config['release']['workflow']
    branch = config['release']['branch']
    if run_id is None:
        runs = api.api(f'actions/workflows/{workflow}/runs?branch={branch}&event=push&status=success&head_sha={sha}&per_page=100')['workflow_runs']
        matching = [r for r in runs if r.get('head_sha') == sha]
        require(bool(matching), 'No successful origin checks; finish checks instead of rebuilding at release time')
        run_id = max(matching, key=lambda r:r['id'])['id']
    before = api.api(f'actions/runs/{run_id}')
    eligible(before, repository, sha, branch, workflow)
    inventory = api.api(f'actions/runs/{run_id}/artifacts?per_page=100')
    require(inventory['total_count'] <= 100 and len(inventory['artifacts']) == inventory['total_count'],
            'Incomplete artifact inventory')
    expected = {'check-' + runner for runner in config['checks']['runners']}
    if config['security']['enabled']:
        expected.add('security-review')
    selected = [a for a in inventory['artifacts'] if a['name'] in expected]
    require(len(selected) == len(expected) and {a['name'] for a in selected} == expected,
            'Missing or ambiguous required check artifacts')
    require(len({a['id'] for a in selected}) == len(selected), 'Duplicate artifact identity')
    for a in selected:
        require(not a['expired'] and 0 < a['size_in_bytes'] <= 300 * 1024 * 1024
                and re.fullmatch(r'sha256:[a-f0-9]{64}', a.get('digest') or '')
                and a.get('workflow_run', {}).get('head_sha') == sha,
                'Artifact expired, oversized, missing digest, or from another source')
    after = api.api(f'actions/runs/{run_id}')
    require(before == after, 'Check run/attempt changed during selection; select again')
    return {'schemaVersion':1, 'repository':repository, 'sha':sha, 'runId':run_id,
            'runAttempt':before['run_attempt'], 'artifacts':selected, 'run':before}


def extract_checked_zip(archive, destination, expected_sha256):
    require(hashes(archive)['sha256'] == expected_sha256, 'Downloaded Actions artifact digest differs')
    destination.mkdir(parents=True, exist_ok=False)
    try:
        with zipfile.ZipFile(archive) as z:
            entries = z.infolist()
            require(len(entries) <= 12000 and sum(e.file_size for e in entries) <= 600*1024*1024,
                    'Artifact archive exceeds bounded membership/expanded size')
            names = set()
            for e in entries:
                name = e.filename.rstrip('/')
                path = beneath(destination, name)
                require(name not in names and ((e.external_attr >> 16) & 0o170000) != 0o120000,
                        'Duplicate or symbolic-link archive member')
                names.add(name)
                if e.is_dir():
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open('xb') as out:
                        with z.open(e) as stream:
                            while chunk := stream.read(1024*1024):out.write(chunk)
    except (zipfile.BadZipFile, OSError) as error:
        raise Refused('Actions archive could not be validated/extracted; preserve partial scratch before retry') from error


def validate_bundle(root, config, selection, runner, directory):
    result = validate('check-result', read_json(directory/'check-result.json'))
    require(result['source'] == {'repository':config['project']['repository'], 'sha':selection['sha'],
            'ref':'refs/heads/'+config['release']['branch'], 'event':'push',
            'run':{'id':selection['runId'], 'attempt':selection['runAttempt']}, 'dirty':False},
            'Check result source, attempt, or trust context differs')
    require(result['status'] == 'succeeded' and result['profile'] == 'release'
            and result['runner'] == runner and result['tooling'] == tooling_identity(config)
            and result['configurationDigest'] == digest(config) and result['version'] == version(root,config)
            and result['targets'] == targets(root,config), 'Check result does not qualify this release configuration')
    commands = [{**s,'status':'succeeded','exitCode':0} for s in config['checks']['steps'] if runner in s['runners']]
    active = [c for c in result['checks'] if c['status'] != 'skipped']
    require(len(commands) == len(active), 'Missing or extra executed check')
    for expected, actual in zip(commands, active):
        require(all(actual[k] == expected[k] for k in ['id','argv','status','exitCode']),
                'Required command did not succeed')
    declared = artifact_selection(config, result['targets'], result['version'])
    require(len(declared) == len(result['artifacts']), 'Artifact role membership differs')
    for expected, record in zip(declared, result['artifacts']):
        require(all(record[k] == expected[k] for k in ['filename','role','target']), 'Artifact role differs')
        require(record['path'] == 'bundle/'+record['filename'], 'Artifact path differs')
        path = beneath(directory, record['path'], file=True)
        require(hashes(path) == {k:record[k] for k in ['size','sha256','sha512']}, 'Checked payload bytes changed')
        target = next(t for t in result['targets'] if t['key']==record['target'])
        inspect_artifact(path,record['role'],target,config,result['version'])
    actual_files = {p.name for p in (directory/'bundle').iterdir()}
    require(actual_files == {r['filename'] for r in result['artifacts']}, 'Bundle has unexpected files')
    if config['security']['enabled'] and runner.startswith('ubuntu-'):
        require({r['path'] for r in result['inventories']} == {
            'inventories/'+n for n in inventory_names(config,result['targets'],result['version'])}, 'Incomplete inventory')
        for r in result['inventories']:
            require(hashes(beneath(directory,r['path'],file=True)) == {k:r[k] for k in ['size','sha256','sha512']},
                    'Dependency inventory differs')
    return result


def generate_notes(root, notes_config, tag):
    require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag)
            and git(root,'rev-parse','HEAD')==git(root,'rev-parse',tag+'^{commit}')
            and not git(root,'status','--porcelain'), 'Notes require the exact clean tagged source')
    data=subprocess.check_output(['git-cliff','--config',str(beneath(root,notes_config,file=True)),
        '--repository',str(root),'--offline','--no-exec','--current','--strip','all'],cwd=root)
    require(bool(data.strip()),'git-cliff returned empty notes')
    return data


def stage(root, tag, selection, bundles, output, *, config_path='mod-workflows.json', reviewed_notes=None):
    root, output = Path(root).resolve(), Path(output).resolve()
    config = load(root,config_path)
    require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag) and tag[1:]==version(root,config), 'Tag and stable source version differ')
    sha = git(root,'rev-parse','HEAD')
    require(not git(root,'status','--porcelain') and sha==selection['sha']
            and sha==git(root,'rev-parse',tag+'^{commit}'), 'Release source must be the clean exact tagged commit')
    eligible(selection['run'],config['project']['repository'],sha,config['release']['branch'],config['release']['workflow'])
    require(selection['run']['run_attempt']==selection['runAttempt'], 'Selected attempt differs')
    require(set(bundles)==set(config['checks']['runners']), 'Require every configured runner')
    baseline = None
    omissions = set()
    for runner, directory in bundles.items():
        result = validate_bundle(root,config,selection,runner,Path(directory))
        membership = [{k:r[k] for k in ['filename','role','target','size','sha256','sha512']} for r in result['artifacts']]
        require(baseline is None or membership==baseline, 'Cross-platform distribution bytes differ')
        baseline = membership
        omissions.update(result['omissions'])
    if config['security']['enabled']:
        review = read_json(Path(next(iter(bundles.values()))).parent/'security-review'/'security-review.json')
        require(review.get('status')=='PASS' and review.get('sourceSha')==sha
                and review.get('run')=={'id':selection['runId'],'attempt':selection['runAttempt']}
                and review.get('configurationDigest')==digest(config), 'Missing or unqualified security review')
    output.mkdir(parents=True,exist_ok=False)
    payloads = []
    for record in baseline:
        src = Path(next(iter(bundles.values())))/'bundle'/record['filename']
        dst = output/record['filename']
        with dst.open('xb') as out:out.write(src.read_bytes())
        require(hashes(dst)=={k:record[k] for k in ['size','sha256','sha512']},'Copy changed')
        payloads.append({**record,'path':record['filename']})
    name = f"{config['project']['artifactPrefix']}-{tag[1:]}-source.zip"
    with (output/name).open('xb') as out:
        subprocess.run(['git','-C',str(root),'archive','--format=zip',
                        '--prefix='+config['project']['artifactPrefix']+'-'+tag[1:]+'/',sha],
                       stdout=out,check=True,env={**os.environ,'TZ':'UTC'})
    payloads.append({'path':name,'filename':name,'role':'source-archive','target':None,**hashes(output/name)})
    generated = generate_notes(root,config['release']['notesConfig'],tag)
    if reviewed_notes:
        path=Path(reviewed_notes)
        require(path.is_file() and not path.is_symlink() and path.stat().st_size<=1024*1024,
                'Reviewed notes must be a bounded ordinary file')
        with path.open('rb') as stream:selected=stream.read(1024*1024+1)
    else:selected=generated
    require(bool(selected.strip()) and len(selected)<=1024*1024,'Notes are empty or oversized')
    (output/'generated-notes.md').write_bytes(generated)
    (output/'selected-notes.md').write_bytes(selected)
    manifest = {'schemaVersion':1,'kind':'mod-release','project':config['project'],
        'source':{'repository':config['project']['repository'],'sha':sha},'tooling':tooling_identity(config),
        'version':tag[1:],'tag':tag,'channel':config['release']['channel'],'configurationDigest':digest(config),
        'checks':{'runId':selection['runId'],'runAttempt':selection['runAttempt'],
                  'artifactIds':sorted(a['id'] for a in selection['artifacts'])},
        'targets':targets(root,config),'artifacts':payloads,
        'notes':{'generatedSha256':hashlib.sha256(generated).hexdigest(),
                 'selectedSha256':hashlib.sha256(selected).hexdigest(),
                 'source':'reviewed-file' if reviewed_notes else 'generated'},'qualificationOmissions':sorted(omissions)}
    validate('release-manifest',manifest)
    write_json(output/'release-manifest.json',manifest)
    for algorithm,filename in [('sha256','SHA256SUMS'),('sha512','SHA512SUMS')]:
        names=sorted([r['filename'] for r in payloads]+['release-manifest.json'])
        (output/filename).write_text(''.join(hashlib.new(algorithm,(output/n).read_bytes()).hexdigest()+'  '+n+'\n' for n in names))
    return manifest
