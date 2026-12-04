"""DIY-VER-020d mutation controls: disable each new guard and require a test failure.

The checkout's HEAD tree is extracted with git archive into a temporary directory; one mutant at a time is
applied to research/diy-ver-020d/axis020d.py (or scripts/verify.py for M25) and the specification tests
run in an isolated interpreter. Bytes tests that need Git are excluded from mutant runs (they are run in
the normal suite). Declared equivalent mutants must survive; every other mutant must be killed.

    mutate020d.py REPO NEW_OUTPUT_JSON
"""
import sys
if __name__=="__main__" and not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
    print("REJECT: use -I -S -B",file=sys.stderr);sys.exit(1)
import hashlib,io,json,shutil,subprocess,tarfile,tempfile
from pathlib import Path
A="research/diy-ver-020d/axis020d.py";V="scripts/verify.py"
TESTS=["test_axis020d.Original","test_axis020d.Transitions","test_axis020d.Resolution","test_axis020d.Malformed","test_axis020d.F4","test_axis020d.Relation"]
MUTANTS=[
 ("M01","R1 prior-subject FAIL dropped (reintroduces N3)",A,'fails={rid for rid,b in verified.items() if b["decision"]=="FAIL" and rid not in cleared}','fails={rid for rid,b in verified.items() if b["decision"]=="FAIL" and rid not in cleared and records[rid]["subject"]==current_subject}',TESTS),
 ("M02","R8 presence check removed",A,'require(all(os.path.lexists(root/(stem+x)) for x in (".json",".pem")),"prior review evidence missing: "+rid)','pass',TESTS),
 ("M03","R8 prior-subject history skipped (017e behaviour)",A,'        if rec["state"]=="CURRENT":continue\n        stem="history--"+rid','        if rec["state"]=="CURRENT" or rec["subject"]!=p["subject"]:continue\n        stem="history--"+rid',TESTS),
 ("M04","R6(b) resolution must be on current subject",A,'if rec["subject"]!=current_subject:return "resolution review not on current subject"','pass',TESTS),
 ("M05","R6(c) axis check removed",A,'if rec["axis"]!=f["axis"]:return "resolution axis differs"','pass',TESTS),
 ("M06","R6(c) PASS check removed",A,'if b["decision"]!="PASS":return "resolution decision not PASS"','pass',TESTS),
 ("M07","R6(d) credential check removed",A,'if fa["reviewer_id"]!=ra["reviewer_id"] or fa["key_sha256"]!=ra["key_sha256"]:return "resolution not signed by dissenting credential"','pass',TESTS),
 ("M08","R6(d) key comparison dropped (reviewer ID only)",A,'fa["reviewer_id"]!=ra["reviewer_id"] or fa["key_sha256"]!=ra["key_sha256"]','fa["reviewer_id"]!=ra["reviewer_id"]',TESTS),
 ("M09","R6(f) revoked-key check removed",A,'if fa["key_sha256"] in revoked_keys:return "dissenting key revoked"','pass',TESTS),
 ("M10","R6(e) citation check removed",A,'if "resolves-dissent-sha256:"+d not in b["limitations"]:return "resolution does not cite dissent"','pass',TESTS),
 ("M11","R7 stale dissent reference check removed",A,'if d not in prior:return "unknown or stale dissent reference"','pass',TESTS),
 ("M12","R6(b) currentness filter removed",A,'current={rec["envelope_sha256"]:rid for rid,rec in records.items() if rec["state"]=="CURRENT" and rid in verified}','current={rec["envelope_sha256"]:rid for rid,rec in records.items() if rid in verified}',TESTS),
 ("M13","R7 duplicate-entry check removed",A,'require(e["dissent_envelope_sha256"] not in seen,"duplicate dissent resolution")','pass',TESTS),
 ("M14","R7 disposition vocabulary removed",A,'require(type(e["disposition"]) is str and e["disposition"] in DISPOSITIONS,"dissent resolution disposition")','pass',TESTS),
 ("M15","R7 rationale check removed",A,'require(type(e["rationale"]) is str and 1<=len(e["rationale"].strip())<=2000,"dissent resolution rationale")','pass',TESTS),
 ("M16","R7 entry limit removed",A,'require(type(x) is list and len(x)<=100,"dissent resolution syntax")','require(type(x) is list,"dissent resolution syntax")',TESTS),
 ("M17","R9 unknown policy version accepted",A,'version in (1,2),"policy version or old anchor"','version in (1,2,3),"policy version or old anchor"',TESTS),
 ("M18","R9 schema-2 field not admitted",A,'+(("dissent_resolutions",) if version==2 else ())','+()',TESTS),
 ("M19","R9 schema-1 admits resolutions",A,'resolutions=resolutions_syntax(p["dissent_resolutions"]) if version==2 else []','resolutions=resolutions_syntax(raw_policy.get("dissent_resolutions",[]))',TESTS),
 ("M19b","R9 schema-1 admits optional resolutions (key set and parse)",A,[('+(("dissent_resolutions",) if version==2 else ())','+(("dissent_resolutions",) if version==2 or (type(raw_policy) is dict and "dissent_resolutions" in raw_policy) else ())'),
    ('resolutions=resolutions_syntax(p["dissent_resolutions"]) if version==2 else []','resolutions=resolutions_syntax(raw_policy.get("dissent_resolutions",[]))')],None,TESTS),
 ("M20","resolution applied but dissent not released",A,'resolved.add(prior[d]);applied.append(','applied.append(',TESTS),
 ("M21","relation: cosmetic and successor swapped",A,'x["commit"]==current["commit"] and x["artifact_anchor_sha256"]==current["artifact_anchor_sha256"]:return "COSMETIC_VARIANT"','x["commit"]!=current["commit"] or x["artifact_anchor_sha256"]!=current["artifact_anchor_sha256"]:return "COSMETIC_VARIANT"',TESTS),
 ("M22","repository key: host case kept",A,'(m.group(1)+m.group(2)).lower()','(m.group(1)+m.group(2))',TESTS),
 ("M23","repository key: .git kept",A,'    if rest.endswith(".git"):rest=rest[:-4]\n','',TESTS),
 ("M24","R5 F4 citation requirement removed",A,'and "supersedes-sha256:"+prev["envelope_sha256"] in b["limitations"]):','):',TESTS),
 ("M25","usage exit 64 removed",V,'        if action in EVALUATOR_ROUTES and len(args)!=ROUTES[action][1]:','        if False:',["test_usage020d"]),
 ("M26","transition not recorded",A,'            if subject is not None:\n                transitions.append(','            if False:\n                transitions.append(',TESTS),
]
# Equivalent (defense in depth), with the reason they cannot be killed through the public interface:
EQUIVALENT={
 "M04":"Every CURRENT record belongs to the current subject: SET_SUBJECT retires all active slots, so a current review on another subject cannot exist.",
 "M19":"Schema-1 policies pass review.obj with the exact schema-1 key set, which already rejects a dissent_resolutions field, so raw_policy.get(...) only ever yields []; M19b mutates the key set and the parse together.",
 "M09":"A current review cannot be signed by a revoked key (replay rejects AUTHORIZE of a revoked key and revocation retires its slots), so R6(d) already fails whenever the dissenting key is revoked.",
}
def sha(b):return hashlib.sha256(b).hexdigest()
def main(argv):
    if len(argv)!=3:print("usage: mutate020d.py REPO NEW_OUTPUT_JSON",file=sys.stderr);return 64
    repo=Path(argv[1]).resolve();out=Path(argv[2])
    if out.exists():print("REJECT: output exists",file=sys.stderr);return 1
    env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
    head=subprocess.run(["/usr/bin/git","-C",str(repo),"rev-parse","HEAD"],check=True,capture_output=True,env=env).stdout.decode().strip()
    arch=subprocess.run(["/usr/bin/git","-C",str(repo),"archive","--format=tar",head,"research","scripts"],check=True,capture_output=True,env=env).stdout
    rows=[];ok=True
    with tempfile.TemporaryDirectory(prefix="v020d-mut-") as t:
        base=Path(t)/"base";base.mkdir()
        with tarfile.open(fileobj=io.BytesIO(arch)) as tf:tf.extractall(base,filter="data")
        sources={p:(base/p).read_text() for p in (A,V)}
        def run_tests(root,tests):
            return subprocess.run([sys.executable,"-B","-m","unittest","-q",*tests],cwd=root/"research/diy-ver-020d",env=env,capture_output=True,text=True,timeout=1800)
        b=run_tests(base,TESTS+["test_usage020d"]);baseline_ok=b.returncode==0
        for mid,desc,path,old,new,tests in MUTANTS:
            src=sources[path];edits=old if isinstance(old,list) else [(old,new)]
            if any(src.count(o)!=1 for o,_ in edits):rows.append({"id":mid,"description":desc,"result":"ANCHOR_NOT_UNIQUE"});ok=False;continue
            root=Path(t)/mid;shutil.copytree(base,root)
            for o,n in edits:src=src.replace(o,n)
            (root/path).write_text(src)
            p=run_tests(root,tests);killed=p.returncode!=0
            expected="SURVIVED_EQUIVALENT" if mid in EQUIVALENT else "KILLED"
            match=killed==(expected=="KILLED");ok&=match
            fails=[l for l in p.stderr.splitlines() if l.startswith(("FAIL:","ERROR:"))]
            rows.append({"id":mid,"description":desc,"file":path,"result":"KILLED" if killed else "SURVIVED","expected":expected,
                         "matches":match,"failing_tests":fails[:6],"failing_count":len(fails),"equivalence_reason":EQUIVALENT.get(mid)})
            print(mid,"KILLED" if killed else "SURVIVED","("+expected+")",desc,file=sys.stderr,flush=True)
            shutil.rmtree(root)
    rec={"record":"DIY-VER-020d-MUTATION","checkout":head,"baseline_tests_pass":baseline_ok,"mutants":rows,"total":len(rows),
         "killed":sum(r["result"]=="KILLED" for r in rows),"declared_equivalent":sorted(EQUIVALENT),
         "all_match_expectation":ok and baseline_ok,"axis020d_sha256":sha(sources[A].encode()),"verify_sha256":sha(sources[V].encode()),
         "python":sys.version,"harness_sha256":sha(Path(__file__).read_bytes())}
    out.write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:rec[k] for k in ("total","killed","declared_equivalent","all_match_expectation","baseline_tests_pass")}))
    return 0 if rec["all_match_expectation"] else 1
if __name__=="__main__":sys.exit(main(sys.argv))
