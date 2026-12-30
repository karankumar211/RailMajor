from .select import *

if __name__=="__main__":
    selection=read("selection")
    assert sha256((ROOT/"selection.json").read_bytes()).hexdigest()==(ROOT/"selection.sha256").read_text()
    name=selection["preferred"]
    row=selection["models"][name]
    model=restore(row)
    prep={k:v.tolist() for k,v in model.named_buffers() if k in ("mu","sd","zm","zs")}
    save(ROOT/"preprocessing.json",prep)
    checksum=lambda key:sha256((ROOT/(key+".json")).read_bytes()).hexdigest()
    reg=dict(id="precedence-1-"+row["sha"][:12],model=row,schema="precedence-1",features=1,
        training=spec,dataset=selection["dataset"],temperature=selection["temperatures"][name],
        threshold=selection["threshold"],scope="20-train enriched corridor, initial observation only, synthetic advisory",
        limitations="feasible teachers with large gaps, no clearance or schedule guarantee",
        checksums={k:checksum(k) for k in ("selection","calibration_results","preprocessing","dependency_manifest")},
        metrics=read("locked_test_results")[name])
    save(ROOT/"model_registry.json",reg)
    print(checksum("model_registry"))
