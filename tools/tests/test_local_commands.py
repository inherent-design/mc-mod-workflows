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
