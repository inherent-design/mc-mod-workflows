"""Native Trivy empty-report representation must not weaken malformed/finding gates."""
import copy
import unittest
from mc_mod_workflows.security import secret_findings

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
