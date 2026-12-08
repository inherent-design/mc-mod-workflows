"""The same strict command implementation runs locally and in reusable workflows."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import re
import uuid
import sys

from .io import Refused, beneath, digest, read_json, write_json
from .project import git, load, targets, version, providers_on_publication
from .checking import run_checks, inventory_names, tooling_identity
from .providers.provider_http import Http, HttpFailure, UnknownWrite, Refused as ProviderRefused
from .providers.provider_state import Github


def github(config):
    return Github(Http(),config['project']['repository'],os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN'))


def download_checks(api, selection, destination):
    from .releasing import extract_checked_zip, eligible, require
    destination.mkdir(parents=True,exist_ok=False)
    for asset in selection['artifacts']:
        archive=destination/(str(asset['id'])+'.zip')
        # gh handles authenticated API->signed-storage redirects without exposing credentials.
        with archive.open('xb') as stream:
            subprocess.run(['gh','api',f'repos/{api.repository}/actions/artifacts/{asset["id"]}/zip'],stdout=stream,check=True)
        extract_checked_zip(archive,destination/asset['name'],asset['digest'].split(':',1)[1])
    require(api.api('actions/runs/'+str(selection['runId']))==selection['run'], 'Run changed during artifact download')


def validate_release_security(root,config,manifest,report):
    tooling_identity(config)
    if not config['security']['enabled']:return
    if report is None:raise Refused('Fresh dependency and secret review is required before release effects')
    review=read_json(report.resolve())
    if review.get('status')!='PASS' or review.get('sourceSha')!=manifest['source']['sha'] or review.get('configurationDigest')!=digest(config):
        raise Refused('Fresh release security review differs from selected source')
    if not os.environ.get('GITHUB_RUN_ID') or review.get('run')!={'id':int(os.environ['GITHUB_RUN_ID']),'attempt':int(os.environ['GITHUB_RUN_ATTEMPT'])}:
        raise Refused('Fresh review must belong to this release attempt; use the release workflow')


def attempt_name():
    if os.environ.get('GITHUB_RUN_ID'):
        return 'attempt-'+os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
    return 'attempt-local-'+uuid.uuid4().hex


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path.cwd());p.add_argument('--config',default='mod-workflows.json')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('validate')
    w=sub.add_parser('wrappers');w.add_argument('--check',action='store_true')
    sub.add_parser('ci-plan')
    c=sub.add_parser('check');c.add_argument('--runner',required=True);c.add_argument('--profile',default='release',choices=['release','maintenance','security']);c.add_argument('--output')
    s=sub.add_parser('security');s.add_argument('--report',required=True,type=Path);s.add_argument('--secrets',required=True,type=Path);s.add_argument('--output',required=True,type=Path)
    r=sub.add_parser('release');r.add_argument('tag');r.add_argument('--run-id',type=int);r.add_argument('--stage-only',action='store_true');r.add_argument('--reviewed-notes',type=Path);r.add_argument('--security-report',type=Path);r.add_argument('--output')
    d=sub.add_parser('deliver-release');d.add_argument('--directory',required=True);d.add_argument('--security-report',type=Path)
    pr=sub.add_parser('providers');pr.add_argument('tag');pr.add_argument('--mode',choices=['plan','preflight','publish','reconcile','verify'],default='plan');pr.add_argument('--provider',choices=['all','modrinth','curseforge'],default='all');pr.add_argument('--target');pr.add_argument('--expected-plan');pr.add_argument('--output')
    args=p.parse_args(argv);root=args.root.resolve()
    result=None
    provider_dispatch_pending=False
    try:
        config=load(root,args.config)
        if args.command=='validate':
            result={'configurationDigest':digest(config),'version':version(root,config),'targets':targets(root,config)}
        elif args.command=='wrappers':
            from .wrappers import apply
            apply(root,config,args.config,args.check);result={'status':'matched' if args.check else 'rendered'}
        elif args.command=='ci-plan':
            tooling_identity(config)
            result={'runners':config['checks']['runners'],'java':'\n'.join(map(str,config['checks']['java'])),
                    'python':config['checks']['python'],'node':config['checks']['node'],
                    'mise':' '.join(config['checks']['mise']),'retention':config['checks']['retentionDays'],
                    'security':config['security']['enabled'],
                    'scanner':config['security']['scannerConfig'] if config['security']['enabled'] else ''}
            with open(os.environ['GITHUB_OUTPUT'],'a') as out:
                for key,value in result.items():
                    out.write(key+'='+json.dumps(value,separators=(',',':'))+'\n')
        elif args.command=='check':
            from .wrappers import apply
            apply(root,config,args.config,True)
            result=run_checks(root,args.runner,config_path=args.config,profile=args.profile,output=args.output)
        elif args.command=='security':
            from .security import review, secret_summary, required_maven_packages
            tooling_identity(config)
            required = config['security'].get('requiredPackages')
            pins = read_json(beneath(root, required['file'], file=True)) if required else None
            result=review(read_json(args.report,32*1024*1024),read_json(beneath(root,config['security']['policy'],file=True)),
                          inventory_names(config,targets(root,config),version(root,config)),
                          policy_format=config['security'].get('policyFormat','provided-packages-v1'),
                          required_packages=required_maven_packages(pins) if required else ())
            secrets=read_json(args.secrets,32*1024*1024)
            safe=secret_summary(secrets)
            write_json(args.output.resolve().parent/'secrets-summary.json',safe)
            result['secretFindings']=safe['secretFindings']
            if safe['secretFindings']:result['status']='FAIL'
            result.update(sourceSha=git(root,'rev-parse','HEAD'),run={'id':int(os.environ['GITHUB_RUN_ID']),
                'attempt':int(os.environ['GITHUB_RUN_ATTEMPT'])} if os.environ.get('GITHUB_RUN_ID') else None,configurationDigest=digest(config),
                reportHashes={'dependencies':__import__('hashlib').sha256(args.report.read_bytes()).hexdigest(),
                              'secrets':__import__('hashlib').sha256(args.secrets.read_bytes()).hexdigest()})
            write_json(args.output.resolve(),result)
        elif args.command=='release':
            from .releasing import select_checks, stage
            from .github_release import ReleaseState, deliver
            if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',args.tag) or args.tag[1:]!=version(root,config):
                raise Refused('Select a stable tag matching the source version before release downloads')
            api=github(config);selection=select_checks(api,config,git(root,'rev-parse','HEAD'),args.run_id)
            work=beneath(root,'build/mod-workflows/release/'+args.tag)
            # Each attempt gets new scratch; durable remote receipts are never reset.
            work=beneath(root,args.output) if args.output else work/attempt_name()
            print('Retaining release attempt: '+str(work.relative_to(root)),file=sys.stderr)
            work.mkdir(parents=True,exist_ok=False);write_json(work/'selection.json',selection)
            download_checks(api,selection,work/'checks')
            bundles={runner:work/'checks'/('check-'+runner) for runner in config['checks']['runners']}
            # Security sits alongside runner directories for the stage validator.
            manifest=stage(root,args.tag,selection,bundles,work/'staged',config_path=args.config,reviewed_notes=args.reviewed_notes)
            if os.environ.get('GITHUB_OUTPUT'):
                with open(os.environ['GITHUB_OUTPUT'],'a') as output:
                    output.write('directory='+str((work/'staged').relative_to(root))+'\n')
                    output.write('inventory='+str((work/'checks/check-ubuntu-24.04/inventories').relative_to(root))+'\n')
            record=None
            if not args.stage_only:
                validate_release_security(root,config,manifest,args.security_report)
                state=ReleaseState(api);state.initialize()
                record=deliver(api,state,work/'staged',publish=config['release']['mode']=='publish',may_publish=config['release']['mode']=='publish')
            result={'schemaVersion':1,'kind':'release','status':'succeeded','operation':'stage' if args.stage_only else config['release']['mode'],
                'source':manifest['source'],'tooling':manifest['tooling'],'tag':args.tag,'intentDigest':digest(manifest),
                'effects':[] if record is None else [{'kind':'github-release','state':record['state'],'id':record['releaseId'],'url':record['url']}],
                'reason':None,'details':'selection.json'}
            from .contracts import validate
            validate('release-result',result);write_json(work/'release-result.json',result)
            if record and record['state']=='published' and providers_on_publication(config):
                provider_dispatch_pending=True
                subprocess.run(['gh','workflow','run','providers.yml','--repo',api.repository,
                    '--ref',config['release']['branch'],'-f','tag='+args.tag,'-f','mode=publish'],check=True)
        elif args.command=='deliver-release':
            from .github_release import ReleaseState, deliver
            from .contracts import validate
            directory=beneath(root,args.directory)
            manifest=validate('release-manifest',read_json(directory/'release-manifest.json'))
            if manifest['source']!={'repository':config['project']['repository'],'sha':git(root,'rev-parse','HEAD')} or manifest['configurationDigest']!=digest(config) or git(root,'status','--porcelain'):
                raise Refused('Staged release source/configuration changed')
            validate_release_security(root,config,manifest,args.security_report)
            api=github(config);state=ReleaseState(api);state.initialize()
            record=deliver(api,state,directory,publish=config['release']['mode']=='publish',may_publish=config['release']['mode']=='publish')
            result={'schemaVersion':1,'kind':'release','status':'succeeded','operation':config['release']['mode'],
                'source':manifest['source'],'tooling':manifest['tooling'],'tag':manifest['tag'],'intentDigest':digest(manifest),
                'effects':[{'kind':'github-release','state':record['state'],'id':record['releaseId'],'url':record['url']}],
                'reason':None,'details':'receipt.json'}
            validate('release-result',result)
            write_json(directory.parent/'delivery/receipt.json',record)
            write_json(directory.parent/'delivery/release-result.json',result)
            if record['state']=='published' and providers_on_publication(config):
                provider_dispatch_pending=True
                subprocess.run(['gh','workflow','run','providers.yml','--repo',api.repository,
                    '--ref',config['release']['branch'],'-f','tag='+manifest['tag'],'-f','mode=publish'],check=True)
        else:
            from .provider_commands import run
            directory=beneath(root,args.output or 'build/provider-promotion/'+args.tag+'/'+attempt_name())
            print('Retaining provider attempt: '+str(directory.relative_to(root)),file=sys.stderr)
            result=run(root,github(config),args.tag,args.mode,directory,provider_name=args.provider,target=args.target,config_path=args.config,expected_plan=args.expected_plan)
        print(json.dumps(result,sort_keys=True))
        return 1 if result.get('status') in {'failed','FAIL','ERROR','unknown'} else (2 if args.command=='providers' and args.mode=='verify' and result.get('status')=='pending' else 0)
    except (Refused,ProviderRefused,HttpFailure,UnknownWrite,OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as error:
        # Only controlled exceptions have display-safe details. A traceback/remote body may contain secrets.
        reason=str(error) if isinstance(error,(Refused,ProviderRefused,HttpFailure,UnknownWrite)) else 'Operation failed; inspect retained inputs and receipts before retrying.'
        effects=result.get('effects',[]) if isinstance(result,dict) else []
        if provider_dispatch_pending:
            reason='GitHub release is published. Provider workflow dispatch was not confirmed; check Actions and the retained release receipt before dispatching again.'
        tag=getattr(args,'tag',None) or (result.get('tag') if isinstance(result,dict) else None)
        if args.command in {'release','deliver-release','providers'} and tag and re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag):
            try:
                from .contracts import validate
                from . import __version__
                from .checking import TOOL_ROOT
                record={'schemaVersion':1,'kind':'providers' if args.command=='providers' else 'release',
                    'status':'unknown' if isinstance(error,UnknownWrite) else 'failed',
                    'operation':args.command,'source':{'repository':config['project']['repository'],'sha':git(root,'rev-parse','HEAD')},
                    'tooling':{**config['tooling'],'sha':git(TOOL_ROOT,'rev-parse','HEAD'),'version':__version__},
                    'tag':tag,'intentDigest':result['intentDigest'] if isinstance(result,dict) and 'intentDigest' in result else digest({'configuration':config,'tag':tag,'operation':args.command}),
                    'effects':effects,'reason':reason+(' Durable receipts retain the full operation history; listed effects do not imply all deliveries completed.' if effects else ' Durable receipts may contain earlier effects; empty terminal effects do not prove no writes.'),
                    'details':'operation-error.json'}
                validate('provider-result' if args.command=='providers' else 'release-result',record)
                path=beneath(root,'build/mod-workflows/failures/'+str(time.time_ns()))
                write_json(path/'operation-error.json',{'reason':reason,'terminalOnly':True})
                write_json(path/(record['kind']+'-result.json'),record)
            except (OSError,ValueError,KeyError,subprocess.CalledProcessError):
                pass # Original failure remains nonzero even when recording is unavailable.
        terminal={'status':'failed','reason':reason}
        if effects:terminal['effects']=effects
        print(json.dumps(terminal),file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
