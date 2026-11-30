import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import reproduce017c as r
class Checks(unittest.TestCase):
    def test_usage(self):self.assertEqual(r.main(["x","reproduce",".","out"]),64)
    def test_bad_anchor(self):
        with self.assertRaisesRegex(ValueError,"external anchor syntax"):r.reproduce(Path("."),Path("/tmp/unused"),"bad")
    def test_wrong_anchor_before_execution(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);repo=root/"repo";repo.mkdir()
            with patch.object(r,"identity",return_value={}),patch.object(r,"git",return_value=b""),patch.object(r.pack,"build"),patch.object(r.offline,"issue",return_value={"anchor_sha256":"a"*64}),patch.object(r,"source_check") as check,patch.object(r.subprocess,"run") as proc:
                with self.assertRaisesRegex(ValueError,"external anchor mismatch"):r.reproduce(repo,root/"out","b"*64)
                check.assert_not_called();proc.assert_not_called()
    def test_pass_expected_anchor(self):
        with patch.object(r,"reproduce",return_value={"status":"TEST_EXECUTION_PASS"}) as f:
            self.assertEqual(r.main(["x","reproduce",".","out","a"*64]),2)
            self.assertEqual(f.call_args.args[-1],"a"*64)
    def test_fail(self):
        with patch.object(r,"reproduce",return_value={"status":"TEST_EXECUTION_FAIL"}):
            self.assertEqual(r.main(["x","reproduce",".","out","a"*64]),1)
    def test_existing(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ValueError,"output already exists"):r.reproduce(Path("."),Path(t),"a"*64)
if __name__=="__main__":unittest.main()
