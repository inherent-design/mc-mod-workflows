"""Recoverable GitHub release effects; unknown writes are reconciled, never reset."""
import hashlib
import json
from urllib.parse import quote
from .io import digest, hashes, read_json
from .releasing import require
from .providers.provider_http import HttpFailure
from .providers.provider_state import GithubState

class ReleaseState(GithubState):
    # Same state branch, distinct namespace. Provider keys stay exact.
    def path(self, key):
        super().path(key)
        return 'releases/'+key+'.json'


def intent(directory):
    manifest = read_json(directory/'release-manifest.json')
    names = [r['filename'] for r in manifest['artifacts']] + ['release-manifest.json','SHA256SUMS','SHA512SUMS']
    require(len(names)==len(set(names)), 'Duplicate release membership')
    for row in manifest['artifacts']:
        actual=hashes(directory/row['filename'])
        require(actual=={k:row[k] for k in ['size','sha256','sha512']},'Payload changed after inspected manifest')
    for algorithm,filename in [('sha256','SHA256SUMS'),('sha512','SHA512SUMS')]:
        expected=''.join(hashlib.new(algorithm,(directory/n).read_bytes()).hexdigest()+'  '+n+'\n'
                         for n in sorted(names[:-2]))
        require((directory/filename).read_text()==expected,'Checksum manifest changed after staging')
    body=(directory/'selected-notes.md').read_text()
    require(hashlib.sha256(body.encode()).hexdigest()==manifest['notes']['selectedSha256'],'Notes changed after staging')
    return {'schemaVersion':1,'repository':manifest['source']['repository'],'sourceSha':manifest['source']['sha'],
        'tag':manifest['tag'],'name':manifest['project']['displayName']+' '+manifest['version'],
        'body':body,'prerelease':manifest['channel']!='release',
        'assets':[{ 'name':n, **hashes(directory/n)} for n in sorted(names)]}


def find_release(github, tag):
    # Includes drafts; releases/tags alone cannot reliably discover a private draft.
    matches=[]
    for page in range(1,11):
        rows=github.api(f'releases?per_page=100&page={page}')
        matches.extend(r for r in rows if r['tag_name']==tag)
        if len(rows)<100:break
    else:raise ValueError('Release listing exceeded bounded discovery; reconcile before writing')
    require(len(matches)<=1,'Ambiguous releases for tag')
    return matches[0] if matches else None


def download_asset(github, asset):
    url=f'https://api.github.com/repos/{github.repository}/releases/assets/{asset["id"]}'
    try:return github.http.request('GET',url,{**github.headers,'Accept':'application/octet-stream'})
    except HttpFailure as e:
        if e.status not in {301,302,303,307,308} or not e.location:raise
        return github.http.download(e.location)


def verify_release(github, release, planned, *, complete=False):
    require(release['tag_name']==planned['tag'] and release['name']==planned['name']
            and (release['body'] or '')==planned['body'] and release['prerelease']==planned['prerelease'],
            'Existing GitHub release metadata conflicts; no rewrite')
    expected={a['name']:a for a in planned['assets']}
    actual={a['name']:a for a in release['assets']}
    require(len(actual)==len(release['assets']) and set(actual)<=set(expected),'Unexpected/duplicate GitHub assets')
    if complete:require(set(actual)==set(expected),'Release asset membership is incomplete')
    for name,a in actual.items():
        require(a['state']=='uploaded' and a['size']==expected[name]['size'],'Remote asset incomplete')
        if a.get('digest'):
            require(a['digest']=='sha256:'+expected[name]['sha256'],'Existing asset bytes conflict')
        else:
            data=download_asset(github,a)
            require(hashlib.sha256(data).hexdigest()==expected[name]['sha256'],'Existing asset bytes conflict')
    return actual


def deliver(github, state, directory, *, publish=False, may_publish=False):
    planned=intent(directory)
    require(github.repository==planned['repository'],'Wrong release repository')
    require(not publish or may_publish,'Publication not selected by project release policy')
    require(github.api('commits/'+quote(planned['tag'],safe=''))['sha']==planned['sourceSha'],'Remote tag moved')
    key=digest([github.repository,'github-release',planned['tag']])
    record,revision=state.read(key)
    if record:require(record['intentDigest']==digest(planned),'Existing release intent conflicts; do not reset')
    else:record={'schemaVersion':1,'intentDigest':digest(planned),'intent':planned,'state':'planned','effects':[]}
    def save(**updates):
        nonlocal record,revision
        record={**record,**updates};revision=state.write(key,record,revision)
    release=find_release(github,planned['tag'])
    if not release:
        require(record['state']=='planned','Previous creation may have entered; absence is not permission to retry')
        save(state='creating')
        try:
            release=github.api('releases','POST',{'tag_name':planned['tag'],'target_commitish':planned['sourceSha'],
                'name':planned['name'],'body':planned['body'],'draft':True,'prerelease':planned['prerelease']})
        except Exception:
            save(state='unknown-create');raise
        save(state='draft',releaseId=release['id'])
    else:
        verify_release(github,release,planned)
        save(state='draft' if release['draft'] else 'published',releaseId=release['id'])
    actual=verify_release(github,release,planned)
    for expected in planned['assets']:
        name=expected['name']
        if name in actual:continue
        require(not [e for e in record['effects'] if e['name']==name],
                'Upload may have entered without a visible asset; reconcile, do not re-upload')
        require(release['draft'],'Do not add missing assets to a published release')
        effect={'name':name,'state':'submitting','id':None}
        save(effects=[*record['effects'],effect])
        try:
            data=(directory/name).read_bytes()
            require(hashlib.sha256(data).hexdigest()==expected['sha256'],'Staged asset changed before upload')
            url=f'https://uploads.github.com/repos/{github.repository}/releases/{release["id"]}/assets?name='+quote(name,safe='')
            raw=github.http.request('POST',url,{**github.headers,'Content-Type':'application/octet-stream'},data)
            response=json.loads(raw)
            require(type(response.get('id')) is int and response['id']>0
                    and response.get('name')==name and response.get('size')==expected['size']
                    and response.get('state')=='uploaded', 'Upload acknowledgement is incomplete; reconcile')
            require(not response.get('digest') or response['digest']=='sha256:'+expected['sha256'],
                    'Upload acknowledgement content differs; reconcile')
            effect={**effect,'state':'uploaded','id':response['id']}
        except Exception:
            save(state='unknown-upload');raise
        save(effects=[e for e in record['effects'] if e['name']!=name]+[effect])
    release=find_release(github,planned['tag'])
    verify_release(github,release,planned,complete=True)
    require(github.api('commits/'+quote(planned['tag'],safe=''))['sha']==planned['sourceSha'],'Tag moved before publication')
    if publish and release['draft']:
        save(state='publishing')
        try:github.api('releases/'+str(release['id']),'PATCH',{'draft':False})
        except Exception:
            save(state='unknown-publish');raise
        release=find_release(github,planned['tag']);verify_release(github,release,planned,complete=True)
        require(not release['draft'] and release['published_at'],'Publication not confirmed')
    save(state='draft' if release['draft'] else 'published',releaseId=release['id'],url=release['html_url'],
         effects=[{'name':a['name'],'state':'verified','id':a['id']} for a in release['assets']])
    return record
