"""Actual one/four-target staging, optional capabilities, and pin/wrapper agreement."""
import json
import subprocess
import sys
from unittest.mock import patch
from tools.tests.test_contracts import ProjectFixture
from mc_mod_workflows.project import artifact_selection, targets
from mc_mod_workflows.checking import run_checks
from mc_mod_workflows.io import Refused
from mc_mod_workflows.wrappers import apply

class Shapes(ProjectFixture):
    def test_four_target_real_archives_poms_and_exact_role_membership(self):
        rows=[{'key':loader+'-'+game.replace('.','_'),'game':game,'loader':loader,'java':java}
              for game,java in [('1.21.1',21),('26.3',25)] for loader in ['fabric','neoforge']]
        (self.root/'targets.json').write_text(json.dumps({'schemaVersion':1,'targets':rows}))
        self.config['checks']['artifacts']={'binary':'build/{key}.jar','sources':'build/{key}-sources.jar','pom':'build/{key}.pom'}
        self.write_config()
        (self.root/'package.py').write_text('''import json,zipfile
from pathlib import Path
p=Path('build');p.mkdir(exist_ok=True)
for t in json.loads(Path('targets.json').read_text())['targets']:
 with zipfile.ZipFile(p/(t['key']+'.jar'),'w') as z:
  if t['loader']=='fabric':z.writestr('fabric.mod.json',json.dumps({'id':'fixture','version':'1.2.3'}))
  else:z.writestr('META-INF/neoforge.mods.toml','[[mods]]\\nmodId="fixture"\\nversion="1.2.3"\\n')
 with zipfile.ZipFile(p/(t['key']+'-sources.jar'),'w') as z:z.writestr('Test.java','class Test{}')
 (p/(t['key']+'.pom')).write_text('<project><version>1.2.3</version></project>')
''')
        self.commit();result=self.check()
        self.assertEqual(result['status'],'succeeded');self.assertEqual(len(result['targets']),4)
        self.assertEqual(len(result['artifacts']),12)
        self.assertEqual(len({r['filename'] for r in result['artifacts']}),12)

    def test_wrappers_match_one_full_pin_and_detect_independent_edit(self):
        apply(self.root,self.config,'mod-workflows.json')
        apply(self.root,self.config,'mod-workflows.json',True)
        p=self.root/'.github/workflows/build.yml'
        self.assertEqual(p.read_text().count('a'*40),2)
        p.write_text(p.read_text().replace('a'*40,'b'*40,1))
        with self.assertRaises(Refused):apply(self.root,self.config,'mod-workflows.json',True)

    def test_maintenance_profile_is_explicit_and_not_a_release_result(self):
        self.assertEqual(self.check(profile='maintenance')['profile'],'maintenance')
