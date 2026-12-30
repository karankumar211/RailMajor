"""Read the staged Git bytes and validate the full release inventory."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
def read(f):return json.loads(f.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
exp=Path('backend/experiments')
frozen=read(exp/'phase17/freeze.json')['files']
checks={'backend/'+k:v for k,v in frozen.items()}
count=0
for i in [8,9,10,11,12,13,14,15,17]:
    root=exp/('phase'+str(i))
    entries=read(root/'artifact_checksums.json')
    if i!=17:count+=len(entries)
    for key,digest in entries.items():
        f=root/key
        assert sha(f.read_bytes())==digest,f
        checks[f.as_posix()]=digest
print('Previous',count,'Final',len(entries),'Freeze',len(frozen))
if len(sys.argv)>1:
    for ext in ('','-wal','-shm'):
        name='railopt.db'+ext
        assert (Path('backend')/name).read_bytes()==(Path(sys.argv[1])/name).read_bytes()
    print('All three original files identical')
p=subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
sizes={}
for line in subprocess.check_output(['git','ls-files','-s'],text=True).splitlines():
    meta,path=line.split('\t',1)
    oid=meta.split()[1]
    p.stdin.write((oid+'\n').encode())
    p.stdin.flush()
    size=int(p.stdout.readline().split()[-1])
    b=p.stdout.read(size)
    assert p.stdout.read(1)==b'\n'
    sizes[path]=size
    assert not re.search(r'(?i)(^|/)(\.env(?!\.example)|node_modules|\.venv|__pycache__)(/|$)|\.(db|sqlite3?)(-.*)?$|\.(key|pfx|pem)$',path),path
    assert not re.search(rb'AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{50,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|eyJ\w{12,}\.\w{20,}\.',b),path
    if path in checks:
        assert sha(b)==checks.pop(path),path
p.stdin.close()
p.wait()
print('files',len(sizes),'bytes',sum(sizes.values()),'largest',max(sizes.items(),key=lambda x:x[1]))
print('missing',len(checks),list(checks)[:10])
assert not checks and max(sizes.values())<100*1024**2
