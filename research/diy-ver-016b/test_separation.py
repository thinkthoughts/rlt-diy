import unittest
from separation import check
class Checks(unittest.TestCase):
    def setUp(self):
        self.op=dict(operator_id="op",key_sha256="k")
        self.a=dict(reviewer_id="reviewer",key_sha256="r")
        self.roles=dict(author_keys=["k"],reviewers={"a":dict(self.a)})
        self.state=dict(authorizations={},records={})
    def run_check(self):check(self.op,self.roles,self.state,"s")
    def test_distinct(self):self.run_check()
    def test_missing_author(self):
        self.roles["author_keys"]=["other"]
        with self.assertRaisesRegex(ValueError,"absent"):self.run_check()
    def test_id(self):
        self.roles["reviewers"]["a"]["reviewer_id"]="op"
        with self.assertRaisesRegex(ValueError,"identity overlap"):self.run_check()
    def test_key(self):
        self.roles["reviewers"]["a"]["key_sha256"]="k"
        with self.assertRaisesRegex(ValueError,"key overlap"):self.run_check()
    def test_active_unused(self):
        self.state["authorizations"]["b"]=dict(self.a,reviewer_id="op")
        with self.assertRaisesRegex(ValueError,"identity overlap"):self.run_check()
    def test_retired_key(self):
        self.state["records"]["b"]=dict(subject="s",authorization=dict(self.a,key_sha256="k"))
        with self.assertRaisesRegex(ValueError,"key overlap"):self.run_check()
    def test_retired_id(self):
        self.state["records"]["b"]=dict(subject="s",authorization=dict(self.a,reviewer_id="op"))
        with self.assertRaisesRegex(ValueError,"identity overlap"):self.run_check()
    def test_old_subject(self):
        self.state["records"]["b"]=dict(subject="old",authorization=dict(self.a,key_sha256="k"));self.run_check()
if __name__=="__main__":unittest.main()
