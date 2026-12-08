"""Native Trivy empty-report representation must not weaken malformed/finding gates."""
import copy
import unittest
import json
from mc_mod_workflows.security import secret_findings, secret_summary

class SecretReports(unittest.TestCase):
    def setUp(self):
        self.empty={'SchemaVersion':2,'ArtifactType':'repository','ArtifactName':'caller',
                    'CreatedAt':'2026-12-08T02:35:30Z'}

    def test_actual_empty_repository_report_omits_results(self):
        self.assertEqual(secret_findings(self.empty),[])
        self.assertEqual(secret_findings({**self.empty,'Results':[]}),[])

    def test_malformed_or_other_scanner_is_not_assumed_clean(self):
        for value in [{},{'SchemaVersion':2},{**self.empty,'Results':None},
                      {**self.empty,'Results':[{'Class':'lang-pkgs','Vulnerabilities':[]}]},
                      {**self.empty,'Results':[{'Class':'secret'}]}]:
            with self.subTest(value=value),self.assertRaises(ValueError):secret_findings(value)

    def test_actual_secret_identity_is_retained_for_blocking(self):
        finding={'RuleID':'fixture-rule','Category':'fixture','Severity':'HIGH'}
        report={**self.empty,'Results':[{'Target':'fixture.txt','Class':'secret','Secrets':[finding]}]}
        self.assertEqual(secret_findings(report),[finding])

    def test_retained_summary_never_copies_match_code_or_git_metadata(self):
        value={**self.empty,'Metadata':{'CommitMsg':'SECRET_SENTINEL'},'Results':[{
            'Target':'fixture.txt','Class':'secret','Secrets':[{'RuleID':'fixture-rule','Category':'fixture',
                'Severity':'HIGH','Match':'SECRET_SENTINEL','Code':{'Lines':['SECRET_SENTINEL']},'StartLine':2,'EndLine':2}]}]}
        safe=secret_summary(value)
        self.assertEqual(safe['secretFindings'],1)
        self.assertEqual(safe['findings'][0]['target'],'fixture.txt')
        self.assertNotIn('SECRET_SENTINEL',json.dumps(safe))

from datetime import date
from mc_mod_workflows.security import review


class ExactAdvisoryPolicy(unittest.TestCase):
    def setUp(self):
        self.finding = {'VulnerabilityID': 'CVE-EXAMPLE', 'PkgName': 'host:library',
                        'InstalledVersion': '1.0', 'Severity': 'HIGH'}
        self.report = {'SchemaVersion': 2, 'Results': [{'Target': 'runtime.lock',
            'Packages': [{'Name': 'mods:provider', 'Version': 'selected'}],
            'Vulnerabilities': [self.finding]}]}
        self.policy = {'schemaVersion': 1, 'providedRuntime': [{'id': 'CVE-EXAMPLE',
            'package': 'host:library', 'version': '1.0', 'owner': 'Host runtime',
            'expires': '2027-01-01'}]}

    def review(self, **options):
        return review(self.report, self.policy, ['runtime.lock'],
                      policy_format='exact-advisories-v1', today=date(2026, 12, 8), **options)

    def test_exact_review_keeps_owner_expiry_and_unresolved_finding(self):
        result = self.review()
        self.assertEqual(result['status'], 'PASS')
        row = result['findings'][0]
        self.assertEqual(row['disposition'], 'provided-advisory')
        self.assertEqual(row['owner'], 'Host runtime')
        self.assertEqual(row['expires'], '2027-01-01')
        self.assertEqual(result['reviewedOn'], '2026-12-08')

    def test_changed_identity_and_all_unreviewed_severities_block(self):
        for change in [{'VulnerabilityID': 'NEW'}, {'InstalledVersion': '2'},
                       {'PkgName': 'other:library'}]:
            for severity in ['UNKNOWN', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL']:
                with self.subTest(change=change, severity=severity):
                    self.report['Results'][0]['Vulnerabilities'] = [{**self.finding, **change, 'Severity': severity}]
                    self.assertEqual(self.review()['blockingFindings'], 1)

    def test_expiry_is_inclusive_and_expired_review_blocks(self):
        self.policy['providedRuntime'][0]['expires'] = '2026-12-08'
        self.assertEqual(self.review()['status'], 'PASS')
        self.policy['providedRuntime'][0]['expires'] = '2026-12-07'
        self.assertEqual(self.review()['findings'][0]['disposition'], 'blocking')

    def test_empty_exact_policy_does_not_fall_back_to_high_only(self):
        self.policy['providedRuntime'] = []
        self.report['Results'][0]['Vulnerabilities'][0]['Severity'] = 'LOW'
        self.assertEqual(self.review()['status'], 'FAIL')

    def test_duplicate_malformed_or_package_wide_reviews_refuse(self):
        original = copy.deepcopy(self.policy)
        for entry in [{**original['providedRuntime'][0], 'owner': ''},
                      {**original['providedRuntime'][0], 'expires': '20261208'},
                      {**original['providedRuntime'][0], 'version': '*'},
                      {'package': 'host:library', 'versions': ['1.0'], 'reason': 'broad'},
                      {**original['providedRuntime'][0], 'unexpected': True}]:
            self.policy = {**original, 'providedRuntime': [entry]}
            with self.subTest(entry=entry), self.assertRaises(ValueError): self.review()
        self.policy = copy.deepcopy(original)
        self.policy['providedRuntime'] *= 2
        with self.assertRaises(ValueError): self.review()
        with self.assertRaises(ValueError):
            review(self.report, original, ['runtime.lock'], policy_format='unknown')

    def test_required_packages_check_real_packages_even_without_findings(self):
        required = {('mods:provider', 'selected')}
        self.report['Results'][0]['Vulnerabilities'] = []
        self.assertEqual(self.review(required_packages=required)['status'], 'PASS')
        for packages in [[], [{'Name': 'mods:provider', 'Version': 'changed'}], None,
                         [{'Name': 'mods:provider'}]]:
            self.report['Results'][0]['Packages'] = packages
            with self.subTest(packages=packages), self.assertRaises(ValueError):
                self.review(required_packages=required)

    def test_existing_package_policy_keeps_its_original_threshold(self):
        policy = {'schemaVersion': 1, 'providedRuntime': [
            {'package': 'host:library', 'versions': ['1.0'], 'reason': 'Reviewed host'}]}
        self.assertEqual(review(self.report, policy, ['runtime.lock'])['providedAdvisories'], 1)
        self.report['Results'][0]['Vulnerabilities'][0].update(VulnerabilityID='NEW', PkgName='other:library', Severity='LOW')
        self.assertEqual(review(self.report, policy, ['runtime.lock'])['status'], 'PASS')
