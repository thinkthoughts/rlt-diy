import ast,unittest
import predicates as p
class Checks(unittest.TestCase):
    def test_multiline(self):
        a=p.require_at(ast.parse('require(True and\n False,"x")'),1)
        b=p.require_at(ast.parse('require(True and\n True,"x")'),1)
        self.assertNotEqual(p.dump(a),p.dump(b))
    def test_inline_guard(self):
        self.assertEqual(p.require_at(ast.parse('x=1;require(x==1,"x")'),1).func.id,"require")
    def test_wrong_line(self):
        with self.assertRaises(ValueError):p.require_at(ast.parse('require(True,"x")'),2)
    def test_constant(self):
        v=p.decision_constant(ast.parse('REVIEW=("PASS","FAIL","PENDING")'))
        n=p.InlineReview(v)
        self.assertEqual(p.dump(n.visit(ast.parse('x in vocabulary.REVIEW'))),p.dump(ast.parse('x in ("PASS","FAIL","PENDING")')))
        self.assertEqual(n.count,1)
    def test_wrong_constant(self):
        with self.assertRaises(ValueError):p.decision_constant(ast.parse('REVIEW=("PASS","FAIL")'))
    def test_moved(self):
        a=ast.parse('require(review.digest(read(h+".evidence"))==h,"evidence bytes mismatch")').body[0].value
        b=ast.parse('raw=read(h+".evidence")\nif hashlib.sha256(raw).hexdigest()!=h:raise ValueError("policy evidence bytes mismatch: "+h)')
        self.assertIsInstance(p.moved(a,b,2),ast.If)
    def test_moved_wrong(self):
        a=ast.parse('require(review.digest(read(h+".evidence"))==h,"evidence bytes mismatch")').body[0].value
        b=ast.parse('raw=read(h+".evidence")\nif hashlib.sha256(raw).hexdigest()==h:raise ValueError("policy evidence bytes mismatch: "+h)')
        with self.assertRaises(ValueError):p.moved(a,b,2)
    def test_schema_guarded(self):
        old=ast.parse('require(x.get("baseline",{}).get("energy_kwh")==["9"] and x.get("candidate",{}).get("energy_kwh")==["5"],"S1 fixture mismatch")').body[0].value
        tree=ast.parse('require(type(x.get("baseline")) is dict,"S1 baseline schema")\nrequire(type(x.get("candidate")) is dict,"S1 candidate schema")\nrequire(x["baseline"].get("energy_kwh")==["9"] and x["candidate"].get("energy_kwh")==["5"],"S1 fixture mismatch")')
        p.schema_guarded(old,tree.body[2].value,tree)
        tree.body.pop(0)
        with self.assertRaises(ValueError):p.schema_guarded(old,tree.body[1].value,tree)
    def test_schema_guarded_changed_value(self):
        old=ast.parse('require(x.get("baseline",{})==9 and x.get("candidate",{})==5,"S1 fixture mismatch")').body[0].value
        tree=ast.parse('require(type(x.get("baseline")) is dict,"S1 baseline schema")\nrequire(type(x.get("candidate")) is dict,"S1 candidate schema")\nrequire(x["baseline"]==8 and x["candidate"]==5,"S1 fixture mismatch")')
        with self.assertRaises(ValueError):p.schema_guarded(old,tree.body[2].value,tree)
if __name__=="__main__":unittest.main()
