import os, subprocess, sys, tempfile, unittest
from pathlib import Path
from devpolicy.controller import run_checks
from devpolicy.profiles.trends.adapter import check_architecture
class ControllerTests(unittest.TestCase):
    def test_synthetic_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); root=p/'repo'; root.mkdir()
            def git(*args):
                subprocess.run(['git',*args],cwd=root,check=True,capture_output=True)
            git('init');git('config','user.name','Test');git('config','user.email','test@example.invalid')
            (root/'source.txt').write_text('fixture')
            git('add','source.txt');git('commit','-m','fixture')
            checks=[('ok',[sys.executable,'-c','print("ok")'],None,None)]
            r=run_checks(root,p/'out',checks,dict(os.environ),(),trusted=True)
            self.assertEqual(r['status'],'PASS')
            self.assertEqual(r['criterion_status'],'NOT_EVALUATED')
            self.assertEqual(r['gate_status'],'NOT_EVALUATED')
            checks=[('bad',[sys.executable,'-c','raise SystemExit(1)'],None,None)]
            r=run_checks(root,p/'out2',checks,dict(os.environ),(),trusted=True)
            self.assertEqual(r['status'],'FAIL')
    def test_architecture_missing_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(check_architecture(tmp)['status'],'FAIL')
