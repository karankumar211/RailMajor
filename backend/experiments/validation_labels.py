"""Predetermined verdicts and single-defect controls."""
from collections import Counter
import json
from pathlib import Path
from .validation_cases import (examples, fixture, alter, edit, unknown_headway, window,
                               restriction, use)
from app.services.validation.validator import validate


def mutations():
    one = fixture()
    c = one[2].trains[0]
    rows = c.occupations
    # Both trains can start at zero. Move the second from a delayed proposal.
    base = fixture(2,0)
    later = fixture(2,0,delay=12)[2].trains[1]
    shared = alter(base,trains=(base[2].trains[0],later))
    yield "overlap",shared,base,"INVALID","capacity"
    early = fixture(2,0,delay=11)[2].trains[1]
    yield "headway",shared,alter(shared,trains=(base[2].trains[0],early)),"INVALID","headway"
    for name,kwargs,category in [
        ("platform",dict(capacity=1,parallel=True),"capacity"),
        ("junction",dict(junction=True,incompatible=True,reverse=True),"junction")]:
        bad = fixture(2,0,**kwargs)
        second = fixture(2,0,delay=40,**kwargs)[2].trains[1]
        yield name,alter(bad,trains=(bad[2].trains[0],second)),bad,"INVALID",category
    yield "segment",one,edit(one,occupations=rows[:-2]),"INVALID","completeness"
    yield "dwell",one,edit(one,occupations=(use("PA",0,4),*rows[1:])),"INVALID","timing"
    bad = fixture(disruption=restriction("track_closure"))
    yield "closure",alter(bad,trains=fixture(delay=10)[2].trains),bad,"INVALID","disruption"
    yield "resource",one,edit(one,occupations=(rows[0],use("Y",5,15),*rows[2:])),"INVALID","route"
    active = fixture(stage=2)
    yield "rewrite",active,edit(active,occupations=(use("X",4,15),*rows[2:])),"INVALID","occupation"
    yield "remove",active,alter(active,trains=()),"INVALID","completeness"
    yield "version",one,alter(one,state_version=8),"INVALID","state"
    yield "evidence",one,unknown_headway(one),"INDETERMINATE","headway"
    yield "boundary",window(one),window(one,boundary=False),"INDETERMINATE","horizon"
    yield "fingerprint",one,alter(one,algorithm="other"),"VALID",None


def run():
    classes = ("VALID","INVALID","INDETERMINATE")
    matrix = {k:dict.fromkeys(classes,0) for k in classes}
    details, changes, errors = [], [], []
    for offset in range(3):
        for name,args,expected,category in examples(offset):
            try:
                r = validate(*args)
                matrix[expected][r.verdict]+=1
                details.append(dict(name=f"{name}-{offset}",expected=expected,actual=r.verdict,
                                    candidate=r.candidate_fingerprint,category=category,
                                    match=r.verdict==expected and (not category or category in r.failed+r.unassessed)))
            except Exception as exc:
                errors.append([name,repr(exc)])
    for name,original,changed,expected,category in mutations():
        old = validate(*original)
        new = validate(*changed)
        changes.append(dict(name=name,expected=expected,actual=new.verdict,category=category,
                            match=old.verdict=="VALID" and new.verdict==expected and
                            old.validation_id!=new.validation_id and
                            (not category or category in new.failed+new.unassessed)))
    violating = [x for x in changes if x["expected"]=="INVALID"]
    return dict(matrix=matrix,false_predictions={k:sum(matrix[j][k] for j in classes if j!=k) for k in classes},
                errors=errors,mismatches=sum(not x["match"] for x in details),
                distinct_plans=len({x["candidate"] for x in details}),cases=details,
                mutations=changes,mutation_counts=dict(Counter(x["expected"] for x in changes)),
                unsupported=0,detected=sum(x["match"] for x in violating),confirmed=len(violating))


if __name__=="__main__":
    data = run()
    Path(__file__).with_suffix(".json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print({k:v for k,v in data.items() if k not in ("cases","mutations")})
    bad = [x for x in data["cases"]+data["mutations"] if not x["match"]]
    print(bad)
    if bad or data["errors"]:
        raise SystemExit(1)
