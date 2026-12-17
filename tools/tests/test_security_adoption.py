"""Configured security preparation retains real failures without building product artifacts."""
import copy
import json
import shutil
import sys
from pathlib import Path
from unittest.mock import patch
from tools.tests.test_contracts import ProjectFixture
from mc_mod_workflows.io import Refused
from mc_mod_workflows.project import load
from mc_mod_workflows.security import required_maven_packages
from mc_mod_workflows.wrappers import apply, render
from mc_mod_workflows.checking import run_checks
from mc_mod_workflows.project import git
from mc_mod_workflows.releasing import validate_bundle


class SecurityAdoption(ProjectFixture):
    def setUp(self):
        super().setUp()
        (self.root/'policy.json').write_text('{"schemaVersion":1,"providedRuntime":[]}')
        (self.root/'trivy.yaml').write_text('pkg:\n  include-dev-deps: true\n')
        (self.root/'pins.json').write_text(json.dumps({'mod':{'group':'mods','project':'provider','versionId':'selected'}}))
        (self.root/'inventory.py').write_text("from pathlib import Path\np=Path('build/security');p.mkdir(parents=True)\n(p/'runtime.lock').write_text('mods:provider:selected=runtimeClasspath\\n')\n")
        self.config['security']={'enabled':True,'policy':'policy.json','policyFormat':'exact-advisories-v1',
            'requiredPackages':{'format':'maven-pins-v1','file':'pins.json'},'inventoryRoot':'build/security',
            'inventories':['runtime.lock'],'scannerConfig':'trivy.yaml',
            'maintenance':{'schedule':'0 8 * * 3','steps':[{'id':'inventory','argv':[sys.executable,'inventory.py']}]}}
        self.write_config();self.commit()

    def test_hosted_schedule_and_manual_inventory_results_retain_actual_event(self):
        for event in ['schedule', 'workflow_dispatch']:
            with self.subTest(event=event), patch(
                    'mc_mod_workflows.checking.tooling_identity',
                    return_value={**self.config['tooling'], 'version': 'test-only'}):
                result = run_checks(self.root, 'ubuntu-24.04', profile='security',
                    output='build/event-' + event, env={
                        'GITHUB_EVENT_NAME': event, 'GITHUB_REF': 'refs/heads/main',
                        'GITHUB_SHA': git(self.root, 'rev-parse', 'HEAD'),
                        'GITHUB_REPOSITORY': self.config['project']['repository'],
                        'GITHUB_RUN_ID': '73', 'GITHUB_RUN_ATTEMPT': '1'})
                self.assertEqual(result['status'], 'succeeded')
                self.assertEqual(result['source']['event'], event)
                self.assertEqual(result['source']['run'], {'id': 73, 'attempt': 1})
                self.assertEqual(result['artifacts'], [])
                self.assertEqual(len(result['inventories']), 1)
                self.assertTrue((self.root / ('build/event-' + event) / 'check-result.json').is_file())
                self.assertFalse((self.root / 'build/input.jar').exists())
            # The declared fixture owns this directory and each command creates it once.
            shutil.rmtree(self.root / 'build/security')

    def test_security_result_cannot_be_promoted_even_with_a_push_envelope(self):
        result = self.check(profile='security')
        result['source'].update(ref='refs/heads/main', event='push', run={'id': 73, 'attempt': 1})
        directory = self.root / 'build/mod-workflows/security'
        (directory / 'check-result.json').write_text(json.dumps(result))
        selection = {'sha': result['source']['sha'], 'runId': 73, 'runAttempt': 1}
        with patch('mc_mod_workflows.releasing.tooling_identity', return_value=result['tooling']), \
             self.assertRaisesRegex(Refused, 'does not qualify'):
            validate_bundle(self.root, self.config, selection, 'ubuntu-24.04', directory)

    def test_unsupported_event_refuses_before_running_inventory_commands(self):
        with patch('mc_mod_workflows.checking.tooling_identity',
                   return_value={**self.config['tooling'], 'version': 'test-only'}), \
             self.assertRaisesRegex(Refused, 'source.event'):
            run_checks(self.root, 'ubuntu-24.04', profile='security',
                       env={'GITHUB_EVENT_NAME': 'repository_dispatch'})
        self.assertFalse((self.root / 'build/security').exists())
        self.assertFalse((self.root / 'build/mod-workflows/security').exists())

    def test_inventory_only_runs_selected_command_without_product_artifacts(self):
        result=self.check(profile='security')
        self.assertEqual(result['status'],'succeeded')
        self.assertEqual(result['profile'],'security')
        self.assertEqual([c['id'] for c in result['checks']],['inventory'])
        self.assertEqual(result['artifacts'],[])
        self.assertEqual(len(result['inventories']),1)
        self.assertFalse((self.root/'build/input.jar').exists())
        self.assertTrue((self.root/'build/mod-workflows/security/check-result.json').is_file())

    def test_inventory_failure_retains_actual_exit_and_no_successful_scan_inputs(self):
        (self.root/'inventory.py').write_text('raise SystemExit(17)\n');self.commit()
        result=self.check(profile='security')
        self.assertEqual(result['status'],'failed');self.assertEqual(result['checks'][0]['exitCode'],17)
        self.assertEqual(result['inventories'],[])

    def test_missing_inventory_refuses_and_keeps_failed_result(self):
        (self.root/'inventory.py').write_text('pass\n');self.commit()
        result=self.check(profile='security')
        self.assertEqual(result['status'],'failed');self.assertEqual(result['checks'][-1]['id'],'artifact-validation')

    def test_wrappers_keep_schedule_and_branch_policy_separate_from_release_branch(self):
        self.config['checks']['pushBranches']=['**'];self.write_config()
        result=render(load(self.root))
        self.assertIn('branches: ["**"]',result['build.yml'])
        self.assertEqual(self.config['release']['branch'],'main')
        self.assertIn('cron: "0 8 * * 3"',result['security-scan.yml'])
        self.assertIn('/.github/workflows/security.yml@'+'a'*40,result['security-scan.yml'])
        self.assertNotIn('secrets:',result['security-scan.yml'])
        apply(self.root,self.config,'mod-workflows.json');apply(self.root,self.config,'mod-workflows.json',True)

    def test_unknown_policy_bad_pin_source_or_unsafe_path_refuses_at_validation(self):
        original=copy.deepcopy(self.config)
        for update in [{'policyFormat':'unknown'}, {'requiredPackages':{'format':'maven-pins-v1','file':'../pins'}},
                       {'maintenance':{'steps':[]}}, {'maintenance':{'schedule':'0 8 *','steps':original['security']['maintenance']['steps']}}]:
            self.config=copy.deepcopy(original);self.config['security'].update(update);self.write_config()
            with self.subTest(update=update),self.assertRaises(Refused):load(self.root)
        for value in [{},{'mod':{}},{'mod':{'project':'provider','versionId':'*'}}]:
            with self.subTest(value=value),self.assertRaises(ValueError):required_maven_packages(value)
        self.assertEqual(required_maven_packages({'mod':{'project':'provider','versionId':'selected'}}),
                         {('maven.modrinth:provider','selected')})

    def test_wrong_policy_shape_refuses_before_any_inventory_command(self):
        (self.root/'policy.json').write_text(json.dumps({'schemaVersion':1,'providedRuntime':[
            {'package':'host:library','versions':['1'],'reason':'package scope'}]}))
        self.commit()
        with self.assertRaisesRegex(Refused,'Invalid security policy'): self.check(profile='security')
        self.assertFalse((self.root/'build/security').exists())
