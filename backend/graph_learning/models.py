import torch as t
from torch import nn
from torch_geometric.nn import SAGEConv,GCNConv,GATConv,RGCNConv
from torch_geometric.data import Data,Batch
from time import perf_counter

def tensors(g,mode="full"):
    x=t.tensor(g["x"],dtype=t.float)
    if mode=="missing": x[x[:,0]==1,10:12]=0
    if mode=="priority": x[:,1]=0
    if mode=="resources": x[x[:,0]==0]=0
    if mode=="restrictions": x[:,15]=x[:,14]
    if mode=="history": x[:,4]=0
    edges=t.tensor(g["edges"],dtype=t.long).reshape(-1,3)
    if mode=="conflicts": edges=edges[edges[:,2]<3]
    if mode=="resources": edges=edges[edges[:,2]>=3]
    pairs=t.tensor([q["key"][:3] for q in g["pairs"]],dtype=t.long).reshape(-1,3)
    z=t.tensor([q["features"] for q in g["pairs"]],dtype=t.float).reshape(-1,7)
    if mode=="attributes": z.zero_()
    return Data(x=x,edge_index=edges[:,:2].T.contiguous(),rel=edges[:,2],
                pair_index=pairs.T.contiguous(),z=z)

def norm(b):
    return [a for u in (b.x,b.z) for a in (u.mean(0),u.std(0,unbiased=False).clamp_min(1))]

class Net(nn.Module):
    def __init__(self,name,stats,width=32):
        super().__init__()
        self.name=name
        for key,val in zip(("mu","sd","zm","zs"),stats):
            self.register_buffer(key,val)
        self.project=nn.Linear(len(self.mu),width)
        conv={"GCN":GCNConv,"SAGE":SAGEConv,"GAT":GATConv,
              "typed":lambda a,b:RGCNConv(a,b,6)}
        self.layers=nn.ModuleList([conv[name](width,width) for _ in range(2)] if name in conv else [])
        self.head=nn.Sequential(nn.Linear(3*width+7,width),nn.ReLU(),nn.Linear(width,1))
        if name=="linear":
            self.project.requires_grad_(False)  # retain checkpoint keys for the unused projection
            self.head=nn.Linear(3*len(self.mu)+7,1,bias=False)
        self.drop=nn.Dropout(.1)

    def embed(self,b):
        h=(b.x-self.mu)/self.sd
        if self.name=="linear": return h
        h=self.project(h).relu()
        for layer in self.layers:
            msg=layer(h,b.edge_index,b.rel) if self.name=="typed" else layer(h,b.edge_index)
            h=h+self.drop(msg.relu())
        return h

    def logits(self,h,b,reverse=False):
        i,j,r=b.pair_index
        def side(a,c,z):
            return self.head(t.cat([h[a],h[c],h[r],(z-self.zm)/self.zs],1)).flatten()
        v=side(i,j,b.z)-side(j,i,b.z[:,[1,0,3,2,4,5,6]])
        return -v if reverse else v

    def forward(self,b):
        return self.logits(self.embed(b),b)

if __name__=="__main__":
    import json,gzip
    from experiments.phase11.teacher import ROOT,save
    files=list((ROOT/"pilot").glob("*.gz"))
    rows=[json.loads(gzip.decompress(p.read_bytes())) for p in files]
    b=Batch.from_data_list([tensors(r["graph"]) for r in rows])
    y=t.tensor([l[0] for r in rows for l in r["labels"]],dtype=t.float)
    t.manual_seed(1)
    start=perf_counter()
    model=Net("typed",norm(b))
    opt=t.optim.AdamW(model.parameters(),lr=.001)
    for _ in range(5):
        opt.zero_grad()
        loss=nn.functional.binary_cross_entropy_with_logits(model(b),y)
        loss.backward()
        opt.step()
    row=dict(seconds=perf_counter()-start,epochs=5,bytes=sum(f.stat().st_size for f in files),
             loss=loss.item(),positive=y.mean().item())
    print(row)
    save(ROOT/"pilot_cost.json",row)


