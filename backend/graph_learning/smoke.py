import io
import torch as t
from torch_geometric.data import Data,Batch
from torch_geometric.nn import GCNConv,SAGEConv,GATConv,HeteroConv

def check():
    t.set_num_threads(1)
    t.manual_seed(42)
    g=Data(x=t.ones(3,4),edge_index=t.tensor([[0,1],[1,0]]))
    b=Batch.from_data_list([g,g])
    assert b.x.sum()==24 and b.edge_index.max()==4
    for layer in (GCNConv,SAGEConv,GATConv):
        m=layer(4,8)
        y=m(b.x,b.edge_index)
        y.square().sum().backward()
        assert all(p.grad is not None and t.isfinite(p.grad).all() for p in m.parameters())
        f=io.BytesIO()
        t.save(m.state_dict(),f)
        f.seek(0)
        n=layer(4,8)
        n.load_state_dict(t.load(f,weights_only=True))
        t.testing.assert_close(y,n(b.x,b.edge_index))
    rel=[('train','requests','block'),('block','requested','train')]
    m=HeteroConv({r:SAGEConv((4,4),8) for r in rel})
    out=m(dict(train=b.x,block=b.x),{r:b.edge_index for r in rel})
    sum(v.sum() for v in out.values()).backward()
    print(t.__version__,list(out), 'CPU checks passed')

if __name__=='__main__':
    check()
