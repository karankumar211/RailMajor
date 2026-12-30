"""Verify existing evidence before sealing new results. No SQLite connections."""
from .study import freeze,ROOT,sha,Path,read,save
import sys


def preservation():
    freeze()
    counts={}
    for i in range(8,16):
        folder=ROOT.parent/f'phase{i}'
        entries=read(folder/'artifact_checksums.json')
        for key,value in entries.items():
            assert sha((folder/key).read_bytes())==value,key
        counts[str(i)]=len(entries)
    source=Path(sys.argv[1])
    files=['railopt.db','railopt.db-wal','railopt.db-shm']
    for name in files:
        assert sha(Path(name).read_bytes())==sha((source/name).read_bytes()),name
    save(ROOT/'preservation.json',dict(historical=counts,matched=files))
    print(sum(counts.values()),'prior files and three database files identical')


if __name__=='__main__':
    preservation()
    if '--seal' in sys.argv:
        files={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in ROOT.rglob('*')
               if p.is_file() and p.name!='artifact_checksums.json' and '__pycache__' not in p.parts}
        save(ROOT/'artifact_checksums.json',files)
        for name,value in read(ROOT/'artifact_checksums.json').items():
            assert sha((ROOT/name).read_bytes())==value
        print(len(files),'Phase 17 hashes verified')

