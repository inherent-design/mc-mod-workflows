"""Real file/process boundaries for strict configs and retained check results."""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from mc_mod_workflows.contracts import validate
from mc_mod_workflows.io import Refused, beneath, read_json
from mc_mod_workflows.project import artifact_selection, load, targets, version
from mc_mod_workflows.checking import inspect_artifact, run_checks


def configuration():
    return {"schemaVersion": 1,
            "project": {"repository": "inherent-design/workflow-fixture", "displayName": "Test fixture",
                        "modId": "fixture", "artifactPrefix": "fixture"},
            "tooling": {"repository": "inherent-design/mc-mod-workflows", "sha": "a" * 40},
            "version": {"file": "gradle.properties", "format": "properties", "key": "mod_version"},
            "targets": {"format": "resolved-v1", "file": "targets.json"},
            "checks": {"runners": ["ubuntu-24.04"], "java": [], "python": "3.13", "node": None,
                       "mise": [], "steps": [{"id": "package", "argv": [sys.executable, "package.py"],
                                                "runners": ["ubuntu-24.04"]}],
                       "artifacts": {"binary": "build/input.jar", "sources": "build/input-sources.jar"},
                       "retentionDays": 14, "diagnostics": ["build/results/*.xml"]},
            "security": {"enabled": False},
            "release": {"branch": "main", "workflow": "build.yml", "mode": "draft",
                        "channel": "release", "notesConfig": "cliff.toml"},
            "providers": {"enabled": False}}


class ProjectFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.config = configuration()
        self.write_config()
        (self.root / "gradle.properties").write_text("mod_version=1.2.3\n")
        (self.root / "cliff.toml").write_text("# test notes owner\n")
        (self.root / ".gitignore").write_text("build/\n")
        (self.root / "targets.json").write_text(json.dumps({"schemaVersion": 1, "targets": [
            {"key": "neoforge-1_21_1", "game": "1.21.1", "loader": "neoforge", "java": 21}]}))
        (self.root / "package.py").write_text(
            "from pathlib import Path\nimport zipfile\n"
            "p=Path('build');p.mkdir(exist_ok=True)\n"
            "with zipfile.ZipFile(p/'input.jar','w') as z:\n"
            " z.writestr('META-INF/neoforge.mods.toml','[[mods]]\\nmodId=\\\"fixture\\\"\\nversion=\\\"1.2.3\\\"\\n')\n"
            "with zipfile.ZipFile(p/'input-sources.jar','w') as z:z.writestr('example/Main.java','class Main {}')\n"
            "(p/'results').mkdir(exist_ok=True);(p/'results/test.xml').write_text('<testsuite tests=\\\"1\\\"/>')\n")
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "fixture@example.invalid"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Workflow fixture"], cwd=self.root, check=True)
        self.commit()

    def write_config(self):
        (self.root / "mod-workflows.json").write_text(json.dumps(self.config))

    def commit(self):
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-qm", "test: fixture source"], cwd=self.root, check=True)

    def check(self, **kwargs):
        with patch("mc_mod_workflows.checking.tooling_identity", return_value={
                **self.config["tooling"], "version": "test-only"}):
            return run_checks(self.root, "ubuntu-24.04", env={}, **kwargs)


class ConfigurationTests(ProjectFixture):
    def test_disabled_capabilities_and_real_single_target_require_no_unrelated_inputs(self):
        c = load(self.root)
        self.assertEqual(version(self.root, c), "1.2.3")
        ts = targets(self.root, c)
        self.assertEqual(len(ts), 1)
        self.assertEqual(artifact_selection(c, ts, "1.2.3")[0]["filename"],
                         "fixture-1.2.3-mc1.21.1-neoforge.jar")

    def test_unknown_fields_versions_boolean_versions_and_undeclared_runner_refuse(self):
        for change in [lambda c:c.update(unexpected=True), lambda c:c.update(schemaVersion=2),
                       lambda c:c.update(schemaVersion=True),
                       lambda c:c["checks"]["steps"][0].update(runners=["windows-2025"])]:
            self.config = configuration();change(self.config);self.write_config()
            with self.assertRaises(Refused):load(self.root)

    def test_duplicate_keys_and_nonfinite_json_refuse(self):
        for data in ['{"schemaVersion":1,"schemaVersion":1}', '{"value":NaN}']:
            (self.root / "mod-workflows.json").write_text(data)
            with self.assertRaises(Refused):read_json(self.root / "mod-workflows.json")

    def test_escaping_paths_and_symlink_inputs_refuse(self):
        for value in ["../outside", "/absolute", "a/../b", "a\\b", "C:/file"]:
            with self.assertRaises(Refused):beneath(self.root, value)
        if os.name != "nt":
            (self.root / "linked").symlink_to(self.root / "gradle.properties")
            self.config["version"]["file"] = "linked";self.write_config()
            with self.assertRaises(Refused):load(self.root)

    def test_duplicate_targets_and_same_input_for_distinct_target_roles_refuse(self):
        p=self.root/'targets.json';data=json.loads(p.read_text());data['targets']*=2;p.write_text(json.dumps(data))
        with self.assertRaises(Refused):targets(self.root, self.config)
        data['targets']=data['targets'][:1];data['targets'].append({
            "key":"fabric-1_21_1","game":"1.21.1","loader":"fabric","java":21})
        p.write_text(json.dumps(data))
        with self.assertRaises(Refused):artifact_selection(self.config, targets(self.root,self.config),"1.2.3")


class CheckResultTests(ProjectFixture):
    def test_actual_command_retains_exact_archive_roles_and_diagnostics(self):
        result=self.check()
        self.assertEqual(result["status"],"succeeded")
        self.assertFalse(result["source"]["dirty"])
        self.assertIsNone(result["source"]["run"])
        self.assertEqual(len(result["artifacts"]),2)
        self.assertEqual(len(result["diagnostics"]),1)
        self.assertEqual(result["checks"][0]["exitCode"],0)
        validate("check-result",result)

    def test_real_failed_child_keeps_diagnostics_and_non_success_result(self):
        (self.root/'package.py').write_text((self.root/'package.py').read_text()+'\nraise SystemExit(17)\n')
        self.commit();result=self.check()
        self.assertEqual(result['status'],'failed')
        self.assertEqual(result['checks'][0]['exitCode'],17)
        self.assertEqual(len(result['diagnostics']),1)
        self.assertEqual(result['artifacts'],[])

    def test_dirty_source_cannot_be_published_as_checked(self):
        (self.root/'gradle.properties').write_text('mod_version=1.2.4\n')
        result=self.check()
        self.assertEqual(result['status'],'failed')
        self.assertTrue(result['source']['dirty'])

    def test_existing_result_is_not_reset_on_retry(self):
        first=self.check()
        p=self.root/'build/mod-workflows/ubuntu-24.04/check-result.json';raw=p.read_bytes()
        with self.assertRaises(FileExistsError):self.check()
        self.assertEqual(p.read_bytes(),raw)

    def test_missing_metadata_and_escaping_archive_members_refuse(self):
        p=self.root/'test.jar'
        target=targets(self.root,self.config)[0]
        for member in ['../outside','unrelated.txt']:
            with zipfile.ZipFile(p,'w') as z:z.writestr(member,'bad')
            with self.assertRaises(Refused):inspect_artifact(p,'binary',target,self.config,'1.2.3')


if __name__ == '__main__':unittest.main()


class ToolingIdentity(unittest.TestCase):
    def test_reported_package_version_matches_release_owner(self):
        from mc_mod_workflows import __version__
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(__version__, (root / 'VERSION').read_text().strip())
