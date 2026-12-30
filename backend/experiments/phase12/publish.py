from .common import *
from hashlib import sha256
from railway_rl.environment import VERSION,WIDTH,N

if __name__=="__main__":
    selection=json.loads((ROOT/"selection.json").read_bytes())
    winner=selection["chosen"]
    protocol=json.loads((ROOT/"protocol.json").read_bytes())
    assert digest(protocol)==selection["protocol"]
    raw=(ROOT/"training"/winner["run"]/"1.pt").read_bytes()
    assert sha256(raw).hexdigest()==winner["sha"]
    save(ROOT/"advisory.pt",raw,True)
    meta=dict(id=VERSION+"-"+winner["sha"][:12],sha=winner["sha"],version=VERSION,
        architecture=protocol["hidden"],trains=N,width=WIDTH,selection=selection,protocol=protocol,
        dependencies=json.loads((ROOT/"dependencies.json").read_bytes()),
        partitions=sha256((ROOT/"partitions.json").read_bytes()).hexdigest(),
        scope="Synthetic research-1, full initial 20-train standard configuration. Human review required.")
    save(ROOT/"registry.json",meta)
    print(sha256((ROOT/"registry.json").read_bytes()).hexdigest())
