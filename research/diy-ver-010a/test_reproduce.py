import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import reproduce as r

class Checks(unittest.TestCase):
    def test_usage_distinct(self):
        self.assertEqual(r.main(["reproduce.py"]),64)
    def test_pending_distinct(self):
        with patch.object(r,"reproduce",return_value={"status":"TEST_EXECUTION_PASS"}):
            self.assertEqual(r.main(["reproduce.py","reproduce",".","out"]),2)
    def test_execution_failure(self):
        with patch.object(r,"reproduce",return_value={"status":"TEST_EXECUTION_FAIL"}):
            self.assertEqual(r.main(["reproduce.py","reproduce",".","out"]),1)
    def test_exception(self):
        with patch.object(r,"reproduce",side_effect=ValueError("bad input")):
            self.assertEqual(r.main(["reproduce.py","reproduce",".","out"]),1)
    def test_wrong_layer_status(self):
        with patch.object(r.pack,"verify",return_value={"status":"wrong"}), patch.object(r.offline,"verify",return_value={"status":"OFFLINE_INTEGRITY_MATCH"}):
            with self.assertRaises(ValueError): r.source_check(None,None,None,"a"*64)
    def test_scoped_result(self):
        with patch.object(r.pack,"verify",return_value={"status":"PINNED_PACKAGE_MATCH","payload_files":18}), patch.object(r.offline,"verify",return_value={"status":"OFFLINE_INTEGRITY_MATCH","files":19}):
            x=r.source_check(None,None,None,"a"*64)
            self.assertEqual(x["acceptance"],"PENDING")
            self.assertFalse(x["semantic_validity_verified"])
            self.assertFalse(x["release_authority"])
    def test_existing_output(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError): r.reproduce(Path(t),Path(t))
    def test_inside_repo(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError): r.reproduce(Path(t),Path(t)/"new")
    def test_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as t:
            repo=Path(t)/"repo";repo.mkdir()
            with patch.object(r,"identity",return_value={}),patch.object(r,"git",return_value=b"M tracked"):
                with self.assertRaises(ValueError): r.reproduce(repo,Path(t)/"out")

if __name__=="__main__":
    unittest.main()
