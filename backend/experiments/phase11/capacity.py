"""Post-selection sensitivity only, excluded from ranking and locked scoring."""
from .select import *
if __name__=="__main__":
    a,b=prep(load("train")),prep(load("validation"))
    records=[fit("MLP",seed,111,a,b,"sensitivity") for seed in spec["seeds"]]
    save(ROOT/"capacity_sensitivity.json",records)
    print(records[0]["parameters"],np.mean([r["balanced"] for r in records]))
