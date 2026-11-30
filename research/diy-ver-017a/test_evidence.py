import unittest,hashlib
from evidence017a import verify_inventory
def sha(x):return hashlib.sha256(x).hexdigest()
class Checks(unittest.TestCase):
    def setUp(self):
        self.a=sha(b"a");self.b=sha(b"b");self.files={self.a+".evidence":b"a",self.b+".evidence":b"b"}
    def read(self,n):
        if n not in self.files:raise FileNotFoundError(n)
        return self.files[n]
    def test_complete(self):
        self.assertEqual(verify_inventory({"x":[self.a],"y":[self.b]},self.read),dict(axes=2,references=2,unique_objects=2,per_axis={"x":1,"y":1}))
    def test_missing(self):
        del self.files[self.b+".evidence"]
        with self.assertRaisesRegex(ValueError,"policy evidence missing"):verify_inventory({"x":[self.a],"y":[self.b]},self.read)
    def test_corrupt(self):
        self.files[self.b+".evidence"]=b"changed"
        with self.assertRaisesRegex(ValueError,"policy evidence bytes mismatch"):verify_inventory({"x":[self.a],"y":[self.b]},self.read)
    def test_shared(self):
        calls=[]
        def read(n):calls.append(n);return self.read(n)
        result=verify_inventory({"x":[self.a],"y":[self.a,self.b]},read)
        self.assertEqual((result["references"],result["unique_objects"],len(calls)),(3,2,2))
    def test_empty_bytes(self):
        h=sha(b"");self.files[h+".evidence"]=b""
        self.assertEqual(verify_inventory({"x":[h]},self.read)["unique_objects"],1)
    def test_nonregular_rejected(self):
        def read(n):raise ValueError("nonregular input")
        with self.assertRaisesRegex(ValueError,"nonregular input"):verify_inventory({"x":[self.a]},read)
if __name__=="__main__":unittest.main()
