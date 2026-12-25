"""Actual staged mod files; simulated remote metadata; never upload to a live provider."""
import copy
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import Mock, patch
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

    def test_catalog_secret_name_can_bind_existing_org_key_without_a_credential_fallback(self):
        self.select({'curseforge': {'projectId': 42}})
        self.config['providers']['secretNames'] = {'CURSEFORGE_API_TOKEN': 'CURSEFORGE_API_KEY'}
        self.write_config()
        config = load(self.root)
        body = render(config)['providers.yml']
        self.assertIn('CURSEFORGE_API_TOKEN: ${{ secrets.CURSEFORGE_API_KEY }}', body)
        self.assertNotIn('||', body.split('    secrets:\n', 1)[1])
        self.assertNotIn('MODRINTH_TOKEN', body)

    def test_secret_bindings_reject_unselected_roles_and_expression_or_value_input(self):
        self.select({'modrinth': {'projectId': 'EXAMPLE1'}})
        for names in [{'CURSEFORGE_API_TOKEN': 'CATALOG'},
                      {'OTHER_TOKEN': 'CATALOG'},
                      {'MODRINTH_TOKEN': '${{ secrets.ANYTHING }}'},
                      {'MODRINTH_TOKEN': 'GITHUB_TOKEN'},
                      {'MODRINTH_TOKEN': 'a secret value'},
                      {'MODRINTH_TOKEN': ''}]:
            self.config['providers']['secretNames'] = names
            self.write_config()
            with self.subTest(names=names), self.assertRaises(Refused):
                load(self.root)

    def test_historical_reform_profile_uses_the_same_explicit_secret_binding(self):
        self.config['project'].update(repository='inherent-design/re-form', modId='re_form', artifactPrefix='re-form')
        self.config['providers'] = {'enabled': True, 'profile': 're-form-v2',
            'config': 'release-providers.json', 'legacyTags': ['v0.6.2'],
            'secretNames': {'CURSEFORGE_API_TOKEN': 'CURSEFORGE_API_KEY'}}
        (self.root / 'release-providers.json').write_bytes(
            (Path(__file__).parent / 'fixtures/reform/release-providers.json').read_bytes())
        self.write_config()
        body = render(load(self.root))['providers.yml']
        self.assertIn('CURSEFORGE_API_TOKEN: ${{ secrets.CURSEFORGE_API_KEY }}', body)
        self.assertIn('MODRINTH_TOKEN: ${{ secrets.MODRINTH_TOKEN }}', body)

        for key, invalid in [('repository', 'other/re-form'), ('modId', 'wrong'), ('artifactPrefix', 'reform')]:
            with self.subTest(key=key), patch.dict(self.config['project'], {key: invalid}):
                self.write_config()
                with self.assertRaises(Refused):
                    load(self.root)

    def test_missing_catalog_credential_holds_all_selected_uploads_before_state_writes(self):
        self.select({'modrinth': {'projectId': 'EXAMPLE1'}, 'curseforge': {'projectId': 42}})
        self.prepare_release()
        from mc_mod_workflows.provider_commands import run
        with patch('mc_mod_workflows.checking.tooling_identity', return_value={**self.config['tooling'], 'version': 'test-only'}), \
             patch('mc_mod_workflows.provider_commands.GithubState') as state, \
             patch('mc_mod_workflows.provider_commands.Modrinth') as modrinth, \
             patch('mc_mod_workflows.provider_commands.Curseforge') as curseforge, \
             patch.dict(os.environ, {'MODRINTH_TOKEN': 'present', 'CURSEFORGE_TOKEN': 'present', 'CURSEFORGE_API_TOKEN': ''}):
            result = run(self.root, self.api, 'v1.2.3', 'publish', self.root / 'build/command-publish')
        self.assertEqual(result['status'], 'failed')
        self.assertTrue(all(effect['state'] == 'held' for effect in result['effects']))
        state.return_value.initialize.assert_not_called()
        state.return_value.write.assert_not_called()
        modrinth.return_value.create.assert_not_called()
        curseforge.return_value.create.assert_not_called()
        details = json.loads((self.root / 'build/command-publish/details.json').read_text())
        self.assertTrue(any('CURSEFORGE_API_TOKEN' in row['reason'] for row in details['results']))

    def test_selected_modrinth_credentials_do_not_require_disabled_curseforge(self):
        self.select({'modrinth': {'projectId': 'EXAMPLE1'}})
        self.prepare_release()
        from mc_mod_workflows.provider_commands import run
        with patch('mc_mod_workflows.checking.tooling_identity', return_value={**self.config['tooling'], 'version': 'test-only'}), \
             patch('mc_mod_workflows.provider_commands.GithubState') as state, \
             patch('mc_mod_workflows.provider_commands.provider.promote', return_value={'state': 'verified', 'providerId': 'original-id'}) as promote, \
             patch.dict(os.environ, {'MODRINTH_TOKEN': 'present', 'CURSEFORGE_TOKEN': '', 'CURSEFORGE_API_TOKEN': ''}):
            result = run(self.root, self.api, 'v1.2.3', 'verify', self.root / 'build/command-verify')
        self.assertEqual(result['status'], 'succeeded')
        state.return_value.initialize.assert_called_once_with()
        promote.assert_called_once()
        self.assertEqual(result['effects'][0]['id'], 'original-id')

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
