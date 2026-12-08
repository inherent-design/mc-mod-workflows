"""Ordinary local retries preserve earlier files without inventing GitHub run IDs."""
import contextlib
import io
import os
from pathlib import Path
from unittest.mock import patch
from tools.tests.test_contracts import ProjectFixture
from mc_mod_workflows.__main__ import main

class LocalCommands(ProjectFixture):
    def test_local_plan_followup_uses_fresh_output_without_reset(self):
        paths=[]
        def run(root,github,tag,mode,directory,**kwargs):
            directory.mkdir(parents=True,exist_ok=False)
            (directory/'sentinel').write_text('retained '+mode)
            paths.append(directory)
            return {'status':'succeeded'}
        local_env={k:v for k,v in os.environ.items() if not k.startswith('GITHUB_')}
        diagnostics=io.StringIO()
        with patch.dict('os.environ',local_env,clear=True),patch('mc_mod_workflows.provider_commands.run',side_effect=run), \
             contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(diagnostics):
            first=main(['--root',str(self.root),'providers','v1.2.3','--mode','plan'])
            second=main(['--root',str(self.root),'providers','v1.2.3','--mode','publish'])
        self.assertEqual((first,second),(0,0),diagnostics.getvalue())
        self.assertNotEqual(paths[0],paths[1])
        self.assertEqual((paths[0]/'sentinel').read_text(),'retained plan')

    def test_failed_provider_dispatch_preserves_published_release_in_terminal_and_receipt(self):
        import json
        import subprocess
        from mc_mod_workflows.io import digest
        from mc_mod_workflows.project import git
        source={'repository':self.config['project']['repository'],'sha':git(self.root,'rev-parse','HEAD')}
        staged=self.root/'build/staged';staged.mkdir(parents=True)
        (staged/'release-manifest.json').write_text(json.dumps({'source':source,'configurationDigest':digest(self.config),
            'tag':'v1.2.3','tooling':self.config['tooling']}))
        published={'state':'published','releaseId':17,'url':'https://github.com/example/mod/releases/tag/v1.2.3'}
        stderr=io.StringIO()
        original_run=subprocess.run
        def run(argv,**kwargs):
            if argv[:3]==['gh','workflow','run']:
                raise subprocess.CalledProcessError(1,argv,stderr='private remote body')
            return original_run(argv,**kwargs)
        with patch('mc_mod_workflows.contracts.validate',side_effect=lambda kind,value:value), \
             patch('mc_mod_workflows.__main__.validate_release_security'), \
             patch('mc_mod_workflows.__main__.github'), \
             patch('mc_mod_workflows.github_release.ReleaseState'), \
             patch('mc_mod_workflows.github_release.deliver',return_value=published), \
             patch('mc_mod_workflows.__main__.providers_on_publication',return_value=True), \
             patch('mc_mod_workflows.__main__.subprocess.run',side_effect=run), \
             contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(stderr):
            status=main(['--root',str(self.root),'deliver-release','--directory','build/staged'])
        self.assertEqual(status,1)
        self.assertTrue((self.root/'build/delivery/release-result.json').is_file(),stderr.getvalue())
        terminal=json.loads(stderr.getvalue().splitlines()[-1])
        self.assertEqual(terminal['effects'][0]['id'],17)
        self.assertEqual(terminal['effects'][0]['state'],'published')
        self.assertIn('not confirmed',terminal['reason'])
        self.assertNotIn('private remote body',stderr.getvalue())
        retained=list((self.root/'build/mod-workflows/failures').glob('*/release-result.json'))
        self.assertEqual(len(retained),1)
        from mc_mod_workflows.contracts import validate
        record=validate('release-result',json.loads(retained[0].read_text()))
        self.assertEqual(record['effects'],terminal['effects'])
        delivery=json.loads((self.root/'build/delivery/release-result.json').read_text())
        self.assertEqual(delivery['status'],'succeeded')
        self.assertEqual(record['intentDigest'],delivery['intentDigest'])
