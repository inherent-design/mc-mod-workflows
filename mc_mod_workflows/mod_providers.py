"""Plan enabled mod providers from checked manifests without running the release's code."""
import hashlib
import html
import re
from pathlib import Path
from .contracts import validate
from .io import beneath, digest, hashes, loads, read_json
from .project import artifact_selection, targets, version
from .checking import inspect_artifact
from .providers.publish_providers import checksums
from .providers.provider_adapters import require


def plan(github, config, tag, directory, *, settings=None, publication_source=None):
    require(re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', tag), 'Select an existing stable release tag')
    release = github.api('releases/tags/' + tag)
    revision = github.api('commits/' + tag)['sha']
    require(not release['draft'] and release['published_at'] and release['tag_name'] == tag,
            'Provider delivery requires an already published GitHub release')
    directory = Path(directory)
    # Retrieve only declared data owners, never scripts from historical source.
    source = directory/'source-data'; source.mkdir(exist_ok=False)
    owners = {config['version']['file']}
    target_source = config['targets']
    owners.update([target_source['matrix'], target_source['pins']] if target_source['format'] == 'minecraft-matrix-v1'
                  else [target_source['file']])
    for name in sorted(owners):
        path = beneath(source, name); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(github.source(name, revision))
    selected_version = version(source, config)
    resolved = targets(source, config)
    require(selected_version == tag[1:], 'Tag and original source version differ')
    settings = settings or config['providers']; platforms = set(settings['platforms'])
    target_keys = {t['key'] for t in resolved}
    relationships = set()
    for dep in settings['dependencies']:
        require(set(dep['targets']) <= target_keys or dep['targets'] == ['*'], 'Unknown dependency target')
        for target in (target_keys if dep['targets'] == ['*'] else dep['targets']):
            for platform in platforms:
                project = dep[platform] if platform == 'modrinth' else dep[platform]['projectId']
                key = (target, platform, project)
                require(key not in relationships, 'Overlapping provider dependency relationships')
                relationships.add(key)
    declared = artifact_selection(config, resolved, selected_version)
    expected = {r['filename'] for r in declared} | {
        config['project']['artifactPrefix'] + '-' + selected_version + '-source.zip', 'release-manifest.json'}
    assets = {a['name']: a for a in release['assets']}
    require(len(assets) == len(release['assets']) and set(assets) == expected | {'SHA256SUMS','SHA512SUMS'},
            'Release assets are incomplete, duplicated, or unexpected')
    require(all(a['state'] == 'uploaded' and 0 < a['size'] <= 100*1024*1024 for a in assets.values())
            and sum(a['size'] for a in assets.values()) <= 300*1024*1024, 'Release asset state/budget differs')
    sums = {algorithm: checksums(github.http.download(assets[name]['browser_download_url']), algorithm, expected)
            for algorithm, name in [('sha256','SHA256SUMS'),('sha512','SHA512SUMS')]}
    for name in sorted(expected):
        path = beneath(directory, name)
        expected_hashes = {a: sums[a][name] for a in sums}
        data = github.http.download(assets[name]['browser_download_url'], expected_hashes)
        require(len(data) == assets[name]['size'] and all(hashlib.new(a,data).hexdigest() == h
                for a,h in expected_hashes.items()), 'Release asset bytes differ from declared checksums')
        with path.open('xb') as stream: stream.write(data)
    manifest = validate('release-manifest', read_json(directory/'release-manifest.json'))
    require(manifest['source'] == {'repository':github.repository,'sha':revision}
            and manifest['project'] == config['project'] and manifest['configurationDigest'] == digest(config)
            and manifest['tag'] == tag and manifest['version'] == selected_version
            and manifest['targets'] == resolved, 'Common release manifest differs from original source')
    require(release['prerelease'] == (manifest['channel'] != 'release'), 'Release channel differs from manifest')
    notes = release['body'] or ''
    require(notes.strip() and hashlib.sha256(notes.encode()).hexdigest() == manifest['notes']['selectedSha256'],
            'Release notes differ from inspected manifest')
    records = {a['filename']: a for a in manifest['artifacts']}
    require(len(records) == len(manifest['artifacts']) and set(records) == expected - {'release-manifest.json'},
            'Manifest payload selection differs')
    for name, record in records.items():
        require(record['path'] == name and hashes(directory/name) == {k:record[k] for k in ['size','sha256','sha512']},
                'Manifest payload hashes or path differ')
    for artifact in declared:
        record = records[artifact['filename']]
        require(all(record[k] == artifact[k] for k in ['role','target']), 'Manifest artifact role differs')
        inspect_artifact(directory/artifact['filename'], artifact['role'],
                         next(t for t in resolved if t['key'] == artifact['target']), config, selected_version)
    entries = []
    for target in resolved:
        artifact = next(a for a in declared if a['target'] == target['key'] and a['role'] == 'binary')
        name = artifact['filename']; data = (directory/name).read_bytes()
        common = {'repository':github.repository,'releaseId':release['id'],'tag':tag,'sourceRevision':revision,
                  'target':target['key'],'filename':name,'size':len(data),'sha1':hashlib.sha1(data).hexdigest(),
                  'sha256':sums['sha256'][name],'sha512':sums['sha512'][name]}
        deps = [d for d in settings['dependencies'] if d['targets'] == ['*'] or target['key'] in d['targets']]
        title = f"{config['project']['displayName']} {selected_version} · {target['game']} · {target['loader']}"
        for platform in sorted(platforms):
            project = settings['platforms'][platform]['projectId']
            if platform == 'modrinth':
                entry = {'provider':platform,**common,'metadata':{
                    'project_id':project,'version_number':f"{selected_version}+mc{target['game']}-{target['loader']}",
                    'name':title,'changelog':notes,'game_versions':[target['game']],'loaders':[target['loader']],
                    'version_type':manifest['channel'],'featured':False,'status':'listed','environment':settings['environment'],
                    'file_parts':['file'],'primary_file':'file','dependencies':[
                        {'project_id':d[platform],'dependency_type':d['type']} for d in deps]}}
            else:
                sides = ['Client'] if settings['environment']=='client_only' else ['Server'] if settings['environment']=='server_only' else ['Client','Server']
                game = target['game']; family = 'Minecraft '+'.'.join(game.split('.')[:2]) if game.startswith('1.') else game
                types = [(game,family),({'fabric':'Fabric','neoforge':'NeoForge'}[target['loader']],'Modloader'),
                         (f"Java {target['java']}",'Java')] + [(s,'Environment') for s in sides]
                relations = [{'slug':d[platform]['slug'],'projectID':d[platform]['projectId'],'kind':d['type']} for d in deps]
                entry = {'provider':platform,**common,'projectId':project,'gameVersionTypes':types,
                    'gameVersionNames':[n for n,_ in types],'relations':relations,'notes':notes,'metadata':{
                    'displayName':title,'changelog':'<pre>'+html.escape(notes)+'</pre>','changelogType':'html',
                    'releaseType':manifest['channel'],'isMarkedForManualRelease':False,'relations':{'projects':[
                        {'slug':d['slug'],'projectID':d['projectID'],'type':{'required':'requiredDependency','optional':'optionalDependency'}[d['kind']]} for d in relations]}}}
            entry['key'] = digest([github.repository,platform,project,tag,target['key']])
            entry['intentDigest'] = digest(entry); entries.append(entry)
    require(github.api('releases/tags/'+tag) == release and github.api('commits/'+tag)['sha'] == revision,
            'Release or source changed during verification; no upload')
    return {'schemaVersion':1,'repository':github.repository,'tag':tag,'sourceRevision':revision,
            'publicationSourceRevision':publication_source or revision,
            'releaseId':release['id'],'configurationDigest':digest(settings),'entries':entries}
