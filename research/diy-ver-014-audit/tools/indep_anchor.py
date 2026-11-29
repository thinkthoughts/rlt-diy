# Independent recomputation of the VER-004 commitment anchor from Git objects.
# Does not import any repository module.
import hashlib, json, subprocess, sys
repo = sys.argv[1]
VER="14541fdc1377c31982d96d7f226a101b1fa25ba9"; D1="8c1eff6df4dcdec7007449e6b8704de12b4d9f66"; S1="5099cf7cabb073fb6fb60a2e086f78087aa366f7"
prof = {"methodology/DIY-VER-001.md":(VER,"methodology/DIY-VER-001.md"),
 "specifications/DIY-D1-001.md":(VER,"foundations/clean-money-systems/DIY-D1-001.md"),
 "specifications/DIY-S1-001.md":(VER,"foundations/clean-datacenters/DIY-S1-001.md"),
 "evidence/register.json":(VER,"research/diy-ver-001/register.json"),
 "evidence/register.schema.json":(VER,"research/diy-ver-001/register.schema.json"),
 "evidence/s1-vps-001.json":(VER,"research/diy-ver-001/evidence/s1-vps-001.json")}
for pre,pin,names in (("d1",D1,"README.md verify.py test_verify.py batch.json fixture.json"),("s1",S1,"README.md verify.py test_verify.py fixture.json"),("ver",VER,"README.md verify.py test_verify.py")):
    for n in names.split(): prof[pre+"/"+n]=(pin,"research/diy-"+pre+"-002/"+n)
def g(*a): return subprocess.run(["git","--no-replace-objects","-C",repo,*a],check=True,capture_output=True).stdout
data={}
for name,(pin,path) in prof.items():
    assert g("cat-file","-t",pin).strip()==b"commit", (pin)
    data[name]=g("cat-file","blob",pin+":"+path)
man={"schema_version":1,"profile":"DIY-VER-003-v1","acceptance":"PENDING","files":{n:{"commit":prof[n][0],"source":prof[n][1],"bytes":len(v),"sha256":hashlib.sha256(v).hexdigest()} for n,v in sorted(data.items())}}
data["manifest.json"]=(json.dumps(man,sort_keys=True,indent=2)+"\n").encode()
env={"schema_version":1,"profile":"DIY-VER-003-v1","purpose":"BYTE_INTEGRITY_ONLY","acceptance":"PENDING","files":{n:{"bytes":len(v),"sha256":hashlib.sha256(v).hexdigest()} for n,v in sorted(data.items())}}
raw=(json.dumps(env,sort_keys=True,indent=2,ensure_ascii=True)+"\n").encode()
print(hashlib.sha256(raw).hexdigest())
for pin in (VER,D1,S1): print(pin, g("rev-parse",pin+"^{tree}").decode().strip(), g("branch","-r","--contains",pin).decode().split())
