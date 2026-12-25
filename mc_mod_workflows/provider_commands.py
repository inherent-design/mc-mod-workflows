"""Explicit re:form legacy/common profiles; unchanged old intent and receipt identities."""
import json
import os
import re
from pathlib import Path
from .contracts import validate
from .io import digest, loads, write_json
from .project import load, provider_secret_names, PROVIDER_CREDENTIALS
from .providers import publish_providers as provider
from .providers.provider_adapters import Modrinth, Curseforge
from .providers.provider_state import GithubState
from .providers.provider_http import HttpFailure


def run(root, github, tag, mode, directory, *, provider_name='all', target=None, config_path='mod-workflows.json', expected_plan=None):
    provider.require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+',tag),'Select a stable release tag')
    config=load(root,config_path)
    from .checking import tooling_identity
    tool=tooling_identity(config)
    provider.require(config['providers']['enabled'],'Provider delivery is disabled for this project')
    provider.require(config['project']['repository']==github.repository,'Wrong provider repository')
    cfg=config['providers']
    # Historical data is admitted only by an explicit immutable-tag allowlist.
    revision=github.api('commits/'+tag)['sha']
    if tag in cfg.get('legacyTags', []):
        common=False
    else:
        tagged=validate('mod-workflows',loads(github.source(config_path,revision)))
        provider.require(tagged['project']==config['project'], 'Tagged source identifies another mod')
        if cfg['profile'] == 're-form-v2':
            provider.require(tagged['providers']['enabled'], 'Tagged source did not select provider delivery')
        common=True
    if cfg['profile'] == 're-form-v2':
        settings=provider.config(Path(root)/cfg['config'])
        provider.require(loads(github.source(cfg['config'],revision))==settings,
                         'Provider configuration differs from original release source')
    else:
        from .project import git
        provider.require(not git(root,'status','--porcelain'), 'Publication settings need a clean reviewed source')
        publication_source = git(root,'rev-parse','HEAD')
        provider.require(loads(git(root,'show',publication_source+':'+config_path)) == config,
                         'Publication settings differ from the selected configuration commit')
    directory=Path(directory).resolve();directory.mkdir(parents=True,exist_ok=False)
    if cfg['profile'] == 'mod-v1':
        from .mod_providers import plan as mod_plan
        plan=mod_plan(github,tagged,tag,directory,settings=cfg,publication_source=publication_source)
    else:
        plan=provider.plan(github,settings,tag,directory,common_manifest=common)
    write_json(directory/'plan.json',plan)
    if expected_plan is not None:
        provider.require(digest(plan)==expected_plan,'Plan changed since the read-only job; no provider effects')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write('plan-digest='+digest(plan)+'\n')
    selected=[e for e in plan['entries'] if (provider_name=='all' or e['provider']==provider_name)
              and (target is None or e['target']==target)]
    provider.require(bool(selected),'No exact provider target selected')
    if mode=='plan':
        write_json(directory/'provider-result.json',validate('provider-result',{'schemaVersion':1,'kind':'providers',
            'status':'succeeded','operation':'plan','source':{'repository':github.repository,'sha':revision},
            'tooling':tool,'tag':tag,'intentDigest':digest(plan),'effects':[],'reason':None,'details':'plan.json'}))
        return plan
    adapters={'modrinth':Modrinth(github.http,os.environ.get('MODRINTH_TOKEN')),
              'curseforge':Curseforge(github.http,os.environ.get('CURSEFORGE_TOKEN'),os.environ.get('CURSEFORGE_API_TOKEN'))}
    bindings = provider_secret_names(config)
    missing = {name: [role for role in PROVIDER_CREDENTIALS[name] if not os.environ.get(role)]
               for name in {entry['provider'] for entry in selected}}
    missing = {name: roles for name, roles in missing.items() if roles}
    state=GithubState(github)
    if not missing and mode in {'publish','reconcile','verify'}:state.initialize()
    results=[]
    # Each failure keeps previous successes; no cross-service rollback or metadata weakening.
    for entry in selected:
        result={'provider':entry['provider'],'target':entry['target'],'intentDigest':entry['intentDigest']}
        try:
            if missing:
                roles = missing.get(entry['provider'])
                reason = ('Missing provider credentials: ' + ', '.join(
                    role + ' (caller secret ' + bindings[role] + ')' for role in roles)
                    if roles else 'Credential preflight failed for another selected provider')
                provider.require(False, reason + '; no provider upload entered in this attempt')
            if mode=='preflight':
                adapter=adapters[entry['provider']]
                adapter.preflight(entry.get('projectId',entry.get('metadata',{}).get('project_id')))
                adapter.prepare(entry);result['state']='ready'
            else:
                receipt=provider.promote(entry,adapters[entry['provider']],state,directory,mode)
                result.update({k:receipt[k] for k in ['state','providerId','providerStatus','providerStatusName',
                              'anonymousVisible','url','reason'] if k in receipt})
        except Exception as error:
            # Only our safe typed exceptions carry diagnostic text; never raw API/token bodies.
            from .providers.provider_http import Refused, UnknownWrite
            result.update(state='unknown' if isinstance(error,UnknownWrite) else 'held',reason=str(error) if isinstance(error,(Refused,HttpFailure,UnknownWrite))
                          else 'Provider state is incomplete; inspect retained receipt before retry')
        results.append(result)
    write_json(directory/'details.json',{'schemaVersion':1,'mode':mode,'tag':tag,'results':results})
    status='unknown' if any(r['state']=='unknown' for r in results) else 'failed' if any(r['state'] in {'held','rejected','withdrawn'} for r in results) else (
        'pending' if any(r['state'] not in {'public','verified','ready'} for r in results) else 'succeeded')
    from .checking import tooling_identity
    summary={'schemaVersion':1,'kind':'providers','status':status,'operation':mode,
        'source':{'repository':github.repository,'sha':revision},'tooling':tooling_identity(config),'tag':tag,
        'intentDigest':digest(plan),'effects':[{'kind':r['provider']+':'+r['target'],'state':r['state'],
            'id':r.get('providerId'),'url':r.get('url')} for r in results],
        'reason':None if status=='succeeded' else 'Inspect per-target receipt; visibility is separate from delivery.',
        'details':'details.json'}
    validate('provider-result',summary);write_json(directory/'provider-result.json',summary)
    return summary
