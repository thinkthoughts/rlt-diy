"""Check argument dispatch without running the frozen implementation."""
import unittest
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import isolate as i

class Dispatch(unittest.TestCase):
    def test_claim_arity(self):
        self.check("claim",["/pkg","/cm","a"*64,"DIY-D1-002","/reg","b"*64],["run"])
    def test_fixture_arity(self):
        self.check("fixture",["/pkg","/cm","DIY-D1-002","/reg","/run"],[])
    def check(self,action,args,prefix):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);repo=root/"repo";repo.mkdir()
            with patch.object(i.sys,"flags",type("F",(),dict(isolated=1,no_site=1,dont_write_bytecode=1))()),patch.dict(i.os.environ,{},clear=True),patch.object(i,"checkout",return_value={}),patch.object(i,"materialize"),patch.object(i.subprocess,"run",side_effect=ValueError("sentinel")) as run:
                with self.assertRaisesRegex(ValueError,"sentinel"):i.launch(repo,i.PIN,action,args,root/"out")
                cmd=run.call_args.args[0]
                self.assertEqual(cmd[5:5+len(prefix)],prefix)
                self.assertEqual(cmd[-len(args)-1:-1],args)
                self.assertEqual(cmd[-1],str(root/"out"))
    def test_wrong_claim_arity(self):
        with tempfile.TemporaryDirectory() as t,patch.object(i.sys,"flags",type("F",(),dict(isolated=1,no_site=1,dont_write_bytecode=1))()),patch.dict(i.os.environ,{},clear=True),patch.object(i,"checkout",return_value={}),patch.object(i,"materialize"):
            with self.assertRaisesRegex(ValueError,"argument count"):i.launch(Path(t)/"repo",i.PIN,"claim",[],Path(t)/"out")
if __name__=="__main__":unittest.main()
