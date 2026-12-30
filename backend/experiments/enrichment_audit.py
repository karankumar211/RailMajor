from collections import Counter
import json
from pathlib import Path
from typing import get_args
from app.domain.scenario import Family, Configuration
from app.services.enrichment import generate_scenario, derive, gaps, trusted


def run():
    before, after, families = Counter(),Counter(),Counter()
    sources, derived, errors = set(), set(), []
    for seed in range(1000):
        family = get_args(Family)[seed%6]
        try:
            s = generate_scenario(Configuration(seed=seed,family=family))
            raw = s.canonical()
            before.update(gaps(s,trusted(s,"standard")))
            d = derive(s)
            assert d==derive(s) and trusted(d.scenario,"research-1")==d.policy
            assert raw==s.canonical() and d.source_fingerprint==s.fingerprint
            assert d.scenario.fingerprint!=s.fingerprint
            assert [t.priority_weight for t in s.trains]==[t.priority_weight for t in d.scenario.trains]
            after.update(gaps(d.scenario,d.policy))
            sources.add(s.fingerprint)
            derived.add(d.scenario.fingerprint)
            families[family]+=1
        except Exception as exc:
            errors.append([seed,repr(exc)])
    return dict(attempts=1000,success=sum(families.values()),families=families,before=before,after=after,
                errors=errors,unique_sources=len(sources),unique_derivatives=len(derived),collisions=len(sources&derived))


if __name__=="__main__":
    result=run()
    print(result)
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    assert not result["errors"] and not any(result["after"].values()) and not result["collisions"]
    assert result["unique_sources"]==result["unique_derivatives"]==1000
