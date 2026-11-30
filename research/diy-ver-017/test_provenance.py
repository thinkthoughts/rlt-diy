import unittest
from provenance017 import check,PIN,TREE
class Checks(unittest.TestCase):
    def git(self,repo,*args):
        return b"commit\n" if args[0]=="cat-file" else (TREE+"\n").encode()
    def test_good(self):check(None,dict(commit=PIN,tree=TREE),PIN,self.git)
    def test_tree_object(self):
        with self.assertRaisesRegex(ValueError,"not a commit"):check(None,dict(commit=TREE,tree=TREE),PIN,lambda *a:b"tree\n")
    def test_old(self):
        with self.assertRaisesRegex(ValueError,"commit mismatch"):check(None,dict(commit="a"*40,tree=TREE),PIN,self.git)
    def test_policy(self):
        with self.assertRaisesRegex(ValueError,"not approved"):check(None,dict(commit="a"*40,tree=TREE),"a"*40,self.git)
    def test_syntax(self):
        with self.assertRaisesRegex(ValueError,"syntax"):check(None,dict(commit=PIN,tree=TREE),"HEAD",self.git)
    def test_tree(self):
        with self.assertRaisesRegex(ValueError,"tree mismatch"):check(None,dict(commit=PIN,tree="a"*40),PIN,self.git)
    def test_git_tree(self):
        with self.assertRaisesRegex(ValueError,"tree mismatch"):check(None,dict(commit=PIN,tree=TREE),PIN,lambda r,*a:b"commit" if a[0]=="cat-file" else b"a"*40)
if __name__=="__main__":unittest.main()
