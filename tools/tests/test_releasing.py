"""Real archived checks plus simulated GitHub selection and uncertain effect boundaries."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import shutil
import unittest
from unittest.mock import Mock, patch
import zipfile
from tools.tests.test_contracts import ProjectFixture
from tools.tests.test_provider_promotion import State
from mc_mod_workflows import releasing as release
from mc_mod_workflows import github_release as delivery
from mc_mod_workflows.io import Refused, digest, hashes
from mc_mod_workflows.project import git
from mc_mod_workflows.providers.provider_http import UnknownWrite


class Selection(unittest.TestCase):
    def setUp(self):
        self.config={'project':{'repository':'fixture/mod'},'checks':{'runners':['ubuntu-24.04']},
                     'release':{'branch':'main','workflow':'build.yml'},'security':{'enabled':False}}
        self.run={'id':12,'run_attempt':2,'head_sha':'a'*40,'head_branch':'main','event':'push',
            'status':'completed','conclusion':'success','head_repository':{'full_name':'fixture/mod'},'path':'.github/workflows/build.yml'}
        self.asset={'id':55,'name':'check-ubuntu-24.04','expired':False,'size_in_bytes':60,
                    'digest':'sha256:'+'b'*64,'workflow_run':{'head_sha':'a'*40}}
        self.api=Mock(repository='fixture/mod')
        self.api.api.side_effect=lambda path: {'total_count':1,'artifacts':[self.asset]} if '/artifacts?' in path else copy.deepcopy(self.run)

    def test_exact_run_and_artifact_id_selected(self):
        r=release.select_checks(self.api,self.config,'a'*40,12)
        self.assertEqual(r['artifacts'][0]['id'],55);self.assertEqual(r['runAttempt'],2)

    def test_wrong_origin_branch_event_status_workflow_and_source_refuse(self):
        for key,value in [('event','pull_request'),('event','schedule'),('event','workflow_dispatch'),
                          ('head_branch','other'),('head_sha','c'*40),
                          ('conclusion','failure'),('path','.github/workflows/other.yml'),('head_repository',{'full_name':'fork/mod'})]:
            run={**self.run,key:value}
            with self.assertRaises(Refused):release.eligible(run,'fixture/mod','a'*40,'main','build.yml')

    def test_expired_missing_digest_or_changed_attempt_refuses(self):
        for key,value in [('expired',True),('digest',None),('workflow_run',{'head_sha':'c'*40})]:
            self.asset[key]=value
            with self.assertRaises(Refused):release.select_checks(self.api,self.config,'a'*40,12)
            self.setUp()
        count=0
        def changed(path):
            nonlocal count
            if '/artifacts?' in path:return {'total_count':1,'artifacts':[self.asset]}
            count+=1
            return {**self.run,'run_attempt':count}
        self.api.api.side_effect=changed
        with self.assertRaisesRegex(Refused,'changed'):release.select_checks(self.api,self.config,'a'*40,12)


class Staging(ProjectFixture):
    def test_source_archive_is_utc_even_when_operator_uses_another_timezone(self):
        selection, directory = self.prepare()
        self.original_output = subprocess.check_output
        with patch.dict(os.environ, {'TZ': 'Pacific/Honolulu'}):
            manifest = self.stage(selection, {'ubuntu-24.04': directory})
        source = next(row for row in manifest['artifacts'] if row['role'] == 'source-archive')
        prefix = self.config['project']['artifactPrefix'] + '-1.2.3/'
        expected = self.original_output(
            ['git', '-C', str(self.root), 'archive', '--format=zip', '--prefix=' + prefix, selection['sha']],
            env={**os.environ, 'TZ': 'UTC'})
        self.assertEqual((self.root / 'build/staged' / source['filename']).read_bytes(), expected)

    def prepare(self):
        # Process output is real; GitHub envelope is deliberately simulated in this offline test.
        result=self.check();sha=git(self.root,'rev-parse','HEAD')
        result['source'].update(ref='refs/heads/main',event='push',run={'id':12,'attempt':1})
        path=self.root/'build/mod-workflows/ubuntu-24.04/check-result.json'
        path.write_text(json.dumps(result))
        subprocess.run(['git','tag','v1.2.3'],cwd=self.root,check=True)
        run={'id':12,'run_attempt':1,'head_sha':sha,'head_branch':'main','event':'push','status':'completed',
             'conclusion':'success','head_repository':{'full_name':self.config['project']['repository']},'path':'.github/workflows/build.yml'}
        return {'sha':sha,'runId':12,'runAttempt':1,'run':run,'artifacts':[{'id':55}]},path.parent

    def stage(self,selection,bundles):
        with patch('mc_mod_workflows.releasing.tooling_identity',return_value={**self.config['tooling'],'version':'test-only'}), \
             patch('mc_mod_workflows.releasing.subprocess.check_output',side_effect=self.command):
            return release.stage(self.root,'v1.2.3',selection,bundles,self.root/'build/staged')

    def command(self,argv,**kwargs):
        if argv[0]=='git-cliff':return b'Inspected fixture notes\n'
        return self.original_output(argv,**kwargs)

    def test_staged_payloads_match_checks_and_nonrecursive_manifests(self):
        selection,directory=self.prepare();self.original_output=subprocess.check_output
        manifest=self.stage(selection,{'ubuntu-24.04':directory})
        out=self.root/'build/staged'
        self.assertEqual(len(manifest['artifacts']),3)
        self.assertNotIn('release-manifest.json',{r['filename'] for r in manifest['artifacts']})
        self.assertIn('release-manifest.json',(out/'SHA256SUMS').read_text())
        self.assertEqual(manifest['artifacts'][0]['sha256'],hashlib.sha256((out/manifest['artifacts'][0]['filename']).read_bytes()).hexdigest())

    def test_changed_payload_refuses_before_release_directory(self):
        selection,directory=self.prepare();self.original_output=subprocess.check_output
        jar=next((directory/'bundle').glob('*.jar'));jar.write_bytes(jar.read_bytes()+b'changed')
        with self.assertRaisesRegex(Refused,'changed'):self.stage(selection,{'ubuntu-24.04':directory})
        self.assertFalse((self.root/'build/staged').exists())

    def test_different_runner_bytes_refuse_before_staging(self):
        self.config['checks']['runners'].append('windows-2025')
        self.config['checks']['steps'][0]['runners'].append('windows-2025')
        self.write_config();self.commit()
        selection,directory=self.prepare();self.original_output=subprocess.check_output
        second=self.root/'build/mod-workflows/windows-2025';shutil.copytree(directory,second)
        p=second/'check-result.json';r=json.loads(p.read_text());r['runner']='windows-2025'
        record=next(a for a in r['artifacts'] if a['role']=='sources')
        archive=second/record['path']
        with zipfile.ZipFile(archive,'a') as z:z.writestr('Another.java','class Another{}')
        record.update(hashes(archive));p.write_text(json.dumps(r))
        with self.assertRaisesRegex(Refused,'Cross-platform'):
            self.stage(selection,{'ubuntu-24.04':directory,'windows-2025':second})
        self.assertFalse((self.root/'build/staged').exists())

    @unittest.skipUnless(shutil.which('git-cliff'),'Pinned git-cliff is supplied by mise run check')
    def test_actual_pinned_cliff_current_tag_excludes_previous_release(self):
        shutil.copy2(Path(__file__).parent/'fixtures/reform/cliff.toml',self.root/'cliff.toml');self.commit()
        subprocess.run(['git','tag','v1.2.2'],cwd=self.root,check=True)
        subprocess.run(['git','commit','--allow-empty','-qm','feat: retain exact source'],cwd=self.root,check=True)
        subprocess.run(['git','tag','v1.2.3'],cwd=self.root,check=True)
        notes=release.generate_notes(self.root,'cliff.toml','v1.2.3').decode()
        self.assertIn('1.2.3',notes);self.assertIn('Retain exact source',notes);self.assertNotIn('1.2.2',notes)

    def test_nonzip_actions_bytes_refuse_with_matching_transport_digest(self):
        p=self.root/'artifact.zip';p.write_bytes(b'not an archive')
        with self.assertRaisesRegex(Refused,'archive'):
            release.extract_checked_zip(p,self.root/'extract-invalid',hashlib.sha256(p.read_bytes()).hexdigest())

    def test_actions_zip_digest_traversal_and_symlink_refuse(self):
        for name,symlink in [('../outside',False),('link',True)]:
            p=self.root/'artifact.zip'
            with zipfile.ZipFile(p,'w') as z:
                info=zipfile.ZipInfo(name)
                if symlink:info.external_attr=0o120777<<16
                z.writestr(info,'bad')
            with self.assertRaises(Refused):release.extract_checked_zip(p,self.root/('extract'+str(symlink)),hashlib.sha256(p.read_bytes()).hexdigest())


class DraftRecovery(ProjectFixture):
    def setUp(self):
        super().setUp();self.state=State();self.writes=0;self.remote=None
        self.directory=self.root/'build/staged';self.directory.mkdir(parents=True)
        (self.directory/'a.jar').write_bytes(b'fixed')
        (self.directory/'selected-notes.md').write_text('Notes')
        (self.directory/'release-manifest.json').write_text(json.dumps({'source':{'repository':'fixture/mod','sha':'a'*40},'tag':'v1.2.3',
          'project':{'displayName':'Fixture'},'version':'1.2.3','channel':'release','notes':{'selectedSha256':hashlib.sha256(b'Notes').hexdigest()},
          'artifacts':[{'filename':'a.jar',**hashes(self.directory/'a.jar')}]}))
        for algorithm,n in [('sha256','SHA256SUMS'),('sha512','SHA512SUMS')]:
            (self.directory/n).write_text(''.join(hashlib.new(algorithm,(self.directory/f).read_bytes()).hexdigest()+'  '+f+'\n' for f in ['a.jar','release-manifest.json']))
        self.api=Mock(repository='fixture/mod',headers={});self.api.api.side_effect=self.api_call;self.api.http.request.side_effect=self.upload
        self.lose_create=False;self.lose_upload=False

    def api_call(self,path,method='GET',value=None):
        if path.startswith('commits/'):return {'sha':'a'*40}
        if path.startswith('releases?'):return [] if self.remote is None else [copy.deepcopy(self.remote)]
        if path=='releases' and method=='POST':
            self.writes+=1;self.assertEqual(next(iter(self.state.records.values()))['state'],'creating')
            self.remote={**value,'id':9,'assets':[],'html_url':'https://github.com/fixture/mod/releases/v1.2.3'}
            if self.lose_create:raise UnknownWrite('lost create ack')
            return copy.deepcopy(self.remote)
        if method=='PATCH':self.remote.update(draft=False,published_at='date');return self.remote
        raise AssertionError((path,method))

    def upload(self,method,url,headers,data):
        from urllib.parse import unquote
        self.writes+=1;name=unquote(url.split('name=')[1]);self.assertTrue(any(e['name']==name and e['state']=='submitting' for e in next(iter(self.state.records.values()))['effects']))
        a={'id':100+self.writes,'name':name,'size':len(data),'state':'uploaded','digest':'sha256:'+hashlib.sha256(data).hexdigest()}
        self.remote['assets'].append(a)
        if self.lose_upload:raise UnknownWrite('lost upload ack')
        return json.dumps(a).encode()

    def test_complete_draft_idempotent_and_explicit_publication(self):
        first=delivery.deliver(self.api,self.state,self.directory)
        count=self.writes
        self.assertEqual(delivery.deliver(self.api,self.state,self.directory)['releaseId'],first['releaseId'])
        self.assertEqual(self.writes,count)
        self.assertEqual(delivery.deliver(self.api,self.state,self.directory,publish=True,may_publish=True)['state'],'published')

    def test_lost_create_ack_reconciles_same_id(self):
        self.lose_create=True
        with self.assertRaises(UnknownWrite):delivery.deliver(self.api,self.state,self.directory)
        self.lose_create=False
        self.assertEqual(delivery.deliver(self.api,self.state,self.directory)['releaseId'],9)
        self.assertEqual(self.writes,5) # one creation and four fixed assets

    def test_lost_upload_ack_reconciles_and_never_reenters_hidden_upload(self):
        self.lose_upload=True
        with self.assertRaises(UnknownWrite):delivery.deliver(self.api,self.state,self.directory)
        self.remote['assets']=[];count=self.writes
        with self.assertRaisesRegex(Refused,'may have entered'):delivery.deliver(self.api,self.state,self.directory)
        self.assertEqual(count,self.writes)

    def test_conflicting_existing_asset_refuses_without_overwrite(self):
        delivery.deliver(self.api,self.state,self.directory)
        self.remote['assets'][0]['digest']='sha256:'+'0'*64;count=self.writes
        with self.assertRaises(Refused):delivery.deliver(self.api,self.state,self.directory)
        self.assertEqual(self.writes,count)

    def test_staged_mutation_is_not_redefined_as_a_new_valid_upload(self):
        (self.directory/'a.jar').write_bytes(b'mutated after stage')
        with self.assertRaisesRegex(Refused,'changed after'):delivery.deliver(self.api,self.state,self.directory)
        self.assertEqual(self.writes,0)
