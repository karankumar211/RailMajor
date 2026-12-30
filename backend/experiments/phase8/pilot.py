from experiments.optimization_exact import references, order_cost, simple
from experiments.optimization_verify import development
from .core import ROOT, case, trial, save, portfolio, clock


def equivalence():
    fixtures = list(references())
    for n, spacing, gap in [(3,2,3),(4,0,3),(4,7,4),(4,15,5)]:
        fixtures.append((f"permutation-{n}-{spacing}-{gap}", simple(n=n,spacing=spacing,headway=gap),
                         order_cost(n,spacing,gap)))
    rows = []
    for name, args, expected in fixtures:
        for version in (1,2):
            r = trial(args, ({},{},None), version, "COLD", 3, 2)
            ok = (r["native"] == "INFEASIBLE" if expected is None else
                  r["cost"] == expected and r["exact"] and r["lower"] <= expected)
            rows.append(dict(name=name, expected=expected, match=ok, **r))
    return rows


if __name__ == "__main__":
    rows = equivalence()
    save(ROOT/"model_equivalence.json", rows)
    print(len(rows), [(r["name"], r["native"],r["cost"],r["expected"]) for r in rows if not r["match"]])
    assert all(r["match"] for r in rows)
    pilots = []
    for i in [0,7,14,21,28,35,24042,24049]:
        start = clock()
        a = development(i) if i < 60 else case(i)
        b = portfolio(a)
        trials = [trial(a,b,v,w,1,.005) for v,w in [(1,"BEST"),(2,"BEST"),(2,"COLD"),(2,"STATIC"),(2,"EDD")]]
        trials += [trial(a,b,workers=2,seconds=1), trial(a,b,presolve=True,seconds=1),
                   trial(a,b,seconds=.5,det=20)]
        pilots.append(dict(seed=a[0].config.seed,base=b[0],trials=trials,seconds=clock()-start))
        print(i, pilots[-1]["seconds"], [x["native"] for x in trials],flush=True)
        save(ROOT/"development_tuning.json", pilots)
