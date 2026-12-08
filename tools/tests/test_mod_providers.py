"""Actual staged mod files; simulated remote metadata; never upload to a live provider."""
import copy
import json
from pathlib import Path
import subprocess
from unittest.mock import Mock
from urllib.parse import unquote
from tools.tests.test_contracts import ProjectFixture
from tools.tests import test_releasing as releasing_fixture
from mc_mod_workflows.mod_providers import plan
from mc_mod_workflows.io import Refused
from mc_mod_workflows.providers.provider_http import Refused as ProviderRefused
from mc_mod_workflows.project import load
from mc_mod_workflows.wrappers import render


class ModProviders(ProjectFixture):
    command = releasing_fixture.Staging.command

    def select(self, platforms):
        self.config['providers']={'enabled':True,'profile':'mod-v1','platforms':platforms,
                                 'environment':'client_only','dependencies':[]}
        self.write_config();self.commit();return load(self.root)

    def prepare_release(self):
        selection,bundle=releasing_fixture.Staging.prepare(self);self.original_output=subprocess.check_output
        manifest=releasing_fixture.Staging.stage(self,selection,{'ubuntu-24.04':bundle});out=self.root/'build/staged'
        names=[r['filename'] for r in manifest['artifacts']]+['release-manifest.json','SHA256SUMS','SHA512SUMS']
        self.payloads={n:(out/n).read_bytes() for n in names}
        self.release={'id':100,'draft':False,'published_at':'2026-12-08T00:00:00Z','tag_name':'v1.2.3',
                      'prerelease':False,'body':'Inspected fixture notes\n','assets':[
                          {'id':i+1,'name':n,'state':'uploaded','size':len(self.payloads[n]),
                           'browser_download_url':'https://assets.invalid/'+n} for i,n in enumerate(names)]}
        self.api=Mock(repository=self.config['project']['repository'])
        self.api.api.side_effect=lambda path: copy.deepcopy(self.release) if path.startswith('releases/') else {'sha':selection['sha']}
        self.api.source.side_effect=lambda path,sha: subprocess.check_output(['git','show',sha+':'+path],cwd=self.root)
        self.api.http.download.side_effect=lambda url,*args: self.payloads[unquote(url.rsplit('/',1)[1])]
        self.destination=self.root/'build/provider-plan';self.destination.mkdir()
        return manifest

    def test_each_platform_combination_needs_only_its_own_ids_and_secrets(self):
        all_platforms={'modrinth':{'projectId':'EXAMPLE1'},'curseforge':{'projectId':42}}
        for names in [[],['modrinth'],['curseforge'],['modrinth','curseforge']]:
            self.config['providers']=({'enabled':False} if not names else {'enabled':True,'profile':'mod-v1',
                'platforms':{n:all_platforms[n] for n in names},'environment':'client_only','dependencies':[]})
            self.write_config();load(self.root);wrappers=render(self.config)
            self.assertEqual('providers.yml' in wrappers,bool(names))
            body=wrappers.get('providers.yml','')
            self.assertEqual('MODRINTH_TOKEN' in body,'modrinth' in names)
            self.assertEqual('CURSEFORGE_TOKEN' in body,'curseforge' in names)
            self.assertNotIn('types: [published]',body)

    def test_modrinth_only_plan_uses_original_single_target_and_real_manifest(self):
        self.select({'modrinth':{'projectId':'EXAMPLE1'}});self.prepare_release()
        result=plan(self.api,self.config,'v1.2.3',self.destination)
        self.assertEqual(len(result['entries']),1)
        entry=result['entries'][0]
        self.assertEqual(entry['provider'],'modrinth');self.assertEqual(entry['metadata']['environment'],'client_only')
        self.assertTrue(entry['metadata']['name'].startswith('Test fixture '))
        self.assertNotIn('reform',entry['filename'])
        self.assertFalse(self.api.http.request.called)

    def test_curseforge_only_plan_has_client_side_and_exact_declared_relationship(self):
        self.select({'curseforge':{'projectId':42}})
        self.config['providers']['dependencies']=[{'targets':['*'],'type':'required',
                                                  'curseforge':{'projectId':43,'slug':'fixture-library'}}]
        self.write_config();self.commit();load(self.root);self.prepare_release()
        result=plan(self.api,self.config,'v1.2.3',self.destination)
        entry=result['entries'][0]
        self.assertEqual(entry['provider'],'curseforge')
        self.assertIn('Client',entry['gameVersionNames']);self.assertNotIn('Server',entry['gameVersionNames'])
        self.assertEqual(entry['relations'],[{'slug':'fixture-library','projectID':43,'kind':'required'}])
        self.assertFalse(self.api.http.request.called)

    def test_both_providers_plan_from_same_bytes_without_upload(self):
        self.select({'modrinth':{'projectId':'EXAMPLE1'},'curseforge':{'projectId':42}});self.prepare_release()
        result=plan(self.api,self.config,'v1.2.3',self.destination)
        self.assertEqual({e['provider'] for e in result['entries']},{'modrinth','curseforge'})
        self.assertEqual(len({e['sha256'] for e in result['entries']}),1)
        self.assertFalse(self.api.http.request.called)

    def test_empty_platforms_or_missing_required_relation_mapping_refuse(self):
        self.select({'modrinth':{'projectId':'EXAMPLE1'}})
        self.config['providers']['platforms']={};self.write_config()
        with self.assertRaises(Refused):load(self.root)
        self.config['providers']['platforms']={'modrinth':{'projectId':'EXAMPLE1'}}
        self.config['providers']['dependencies']=[{'targets':['*'],'type':'required'}];self.write_config()
        with self.assertRaises(Refused):load(self.root)

    def test_changed_manifest_hash_notes_or_payload_refuses_before_upload(self):
        self.select({'modrinth':{'projectId':'EXAMPLE1'}});self.prepare_release()
        name=next(n for n in self.payloads if n.endswith('.jar'));self.payloads[name]+=b'changed'
        with self.assertRaises(ProviderRefused):plan(self.api,self.config,'v1.2.3',self.destination)
        self.assertFalse(self.api.http.request.called)

    def test_later_provider_page_can_plan_original_github_only_bytes(self):
        self.prepare_release()
        settings={'enabled':True,'profile':'mod-v1','platforms':{'modrinth':{'projectId':'EXAMPLE1'}},
                  'environment':'client_only','dependencies':[]}
        result=plan(self.api,self.config,'v1.2.3',self.destination,settings=settings,publication_source='b'*40)
        self.assertEqual(result['publicationSourceRevision'],'b'*40)
        self.assertNotEqual(result['sourceRevision'],result['publicationSourceRevision'])
        self.assertEqual(result['entries'][0]['metadata']['project_id'],'EXAMPLE1')
        self.assertFalse(self.api.http.request.called)

    def test_common_command_routes_later_page_to_original_release_without_provider_credentials(self):
        self.prepare_release()
        self.select({'modrinth':{'projectId':'EXAMPLE1'}})
        from mc_mod_workflows.provider_commands import run
        from unittest.mock import patch
        with patch('mc_mod_workflows.checking.tooling_identity',return_value={**self.config['tooling'],'version':'test-only'}):
            result=run(self.root,self.api,'v1.2.3','plan',self.root/'build/command-plan')
        self.assertEqual(result['entries'][0]['provider'],'modrinth')
        self.assertNotEqual(result['publicationSourceRevision'],result['sourceRevision'])
        self.assertTrue((self.root/'build/command-plan/provider-result.json').is_file())
        self.assertFalse(self.api.http.request.called)
