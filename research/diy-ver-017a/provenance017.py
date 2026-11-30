"""Exact audited historical checker identity, not proof of past execution."""
import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"diy-ver-015b"))
import isolate as iso
PIN="fb8910a334b1d4ef7da0202683def9a5f93e8ad3"
TREE="29d6a6cd1dffd23ba92b1258924b7a1a92c2a261"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def check(repo,checkout,policy_commit,git=iso.git):
    need(type(policy_commit) is str and re.fullmatch("[0-9a-f]{40}",policy_commit) is not None,"checker commit syntax")
    commit=checkout["commit"]
    need(git(repo,"cat-file","-t",commit).strip()==b"commit","historical checker object is not a commit")
    need(policy_commit==PIN,"checker commit not approved")
    need(commit==policy_commit,"historical checker commit mismatch")
    need(checkout["tree"]==TREE and git(repo,"rev-parse",commit+"^{tree}").decode().strip()==TREE,"historical checker tree mismatch")
