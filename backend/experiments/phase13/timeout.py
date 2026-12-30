"""Native cold timeout and independent fallback evidence outside formal results."""
from .study import ROOT,inputs,save
from hybrid import providers,engine
from unittest.mock import patch

if __name__=="__main__":
    args=inputs(25002)
    native=providers.optimize
    def tiny(a,plan,cost,seconds):
        return native(a,None,None,1e-7)
    with patch.object(providers,"optimize",tiny):
        r=engine.recommend(args,learned=False)
    row=dict(budget=1e-7,solver=r["attempts"]["CP"],fallback=r["fallback"],
             options=[(v["source"],v["verdict"]) for v in r["options"]])
    save(ROOT/"timeout.json",row)
    print(row)
