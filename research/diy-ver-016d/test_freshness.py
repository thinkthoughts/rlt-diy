import hashlib,json,unittest
from freshness import load,check
class Checks(unittest.TestCase):
    def setUp(self):
        self.r=dict(schema_version=1,stream_id="s",event_count=4,checkpoint_sha256="a"*64,axis_policy_sha256="b"*64)
        self.state=dict(stream_id="s",event_count=4)
    def load(self):
        raw=json.dumps(self.r).encode();return load(raw,hashlib.sha256(raw).hexdigest(),"s")
    def test_match(self):check(self.load(),self.state,"a"*64,"b"*64)
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"required"):check(None,self.state,"a"*64,"b"*64)
    def test_anchor(self):
        with self.assertRaisesRegex(ValueError,"anchor mismatch"):load(b"{}", "a"*64,"s")
    def test_stream(self):
        self.r["stream_id"]="other"
        with self.assertRaisesRegex(ValueError,"stream mismatch"):self.load()
    def test_rollback(self):
        self.state["event_count"]=3
        with self.assertRaisesRegex(ValueError,"event count mismatch"):check(self.load(),self.state,"a"*64,"b"*64)
    def test_future(self):
        self.state["event_count"]=5
        with self.assertRaisesRegex(ValueError,"event count mismatch"):check(self.load(),self.state,"a"*64,"b"*64)
    def test_fork(self):
        with self.assertRaisesRegex(ValueError,"checkpoint mismatch"):check(self.load(),self.state,"c"*64,"b"*64)
    def test_policy(self):
        with self.assertRaisesRegex(ValueError,"policy mismatch"):check(self.load(),self.state,"a"*64,"c"*64)
    def test_bool(self):
        self.r["event_count"]=True
        with self.assertRaisesRegex(ValueError,"event count"):self.load()
    def test_duplicate(self):
        raw=b'{"stream_id":"s","stream_id":"s"}'
        with self.assertRaisesRegex(ValueError,"duplicate"):load(raw,hashlib.sha256(raw).hexdigest(),"s")
if __name__=="__main__":unittest.main()
