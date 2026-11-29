import os
import subprocess
import tempfile
import unittest
from pathlib import Path
import isolate as i

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.repo=self.root/"repo";self.repo.mkdir()
        i.git(self.repo,"init","-q")
        (self.repo/"source.py").write_text("x=1\n")
        i.git(self.repo,"add","source.py")
        i.git(self.repo,"-c","user.name=fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
        self.pin=i.git(self.repo,"rev-parse","HEAD").decode().strip()
    def test_clean(self):self.assertIn("source.py",i.checkout(self.repo,self.pin))
    def test_wrong_pin(self):
        with self.assertRaises(ValueError):i.checkout(self.repo,"0"*40)
    def test_skip_worktree(self):
        i.git(self.repo,"update-index","--skip-worktree","source.py")
        (self.repo/"source.py").write_text("x=2\n")
        with self.assertRaises(ValueError):i.checkout(self.repo,self.pin)
    def test_assume_unchanged(self):
        i.git(self.repo,"update-index","--assume-unchanged","source.py")
        with self.assertRaises(ValueError):i.checkout(self.repo,self.pin)
    def test_ignored_shadow(self):
        (self.repo/".git/info/exclude").write_text("tempfile.py\n")
        (self.repo/"tempfile.py").write_text("raise RuntimeError('shadow')\n")
        with self.assertRaises(ValueError):i.checkout(self.repo,self.pin)
    def test_untracked_shadow(self):
        (self.repo/"tempfile.py").write_text("raise RuntimeError('shadow')\n")
        with self.assertRaises(ValueError):i.checkout(self.repo,self.pin)
    def test_pythonpath(self):
        env=dict(os.environ,PYTHONPATH=str(self.root))
        p=subprocess.run([i.sys.executable,"-I","-S","-B",i.__file__,str(self.repo),self.pin,"regression",str(self.root/"out")],env=env,capture_output=True)
        self.assertEqual(p.returncode,1);self.assertIn(b"unsafe inherited environment",p.stderr)
    def test_nonisolated_parent(self):
        p=subprocess.run([i.sys.executable,"-B",i.__file__],capture_output=True)
        self.assertEqual(p.returncode,1);self.assertIn(b"invoke with",p.stderr)
    def test_tracked_change(self):
        (self.repo/"source.py").write_text("x=3\n")
        with self.assertRaises(ValueError):i.checkout(self.repo,self.pin)
if __name__=="__main__":unittest.main()
