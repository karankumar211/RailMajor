"""Rebuild summaries from the portable raw measurements."""
import json
from .analysis import ROOT, IDS, load, sha, aggregate


def portable():
    expected = load(ROOT/"artifact_checksums.json")
    data = {}
    for name in ("formal_results","robustness","scalability_results"):
        filename = name+".jsonl"
        raw = (ROOT/filename).read_bytes()
        if sha(raw)!=expected[filename]:
            raise ValueError(filename)
        for line in raw.splitlines():
            row = json.loads(line)
            i = row["meta"]["seed"]
            if i in data:
                raise ValueError("duplicate job")
            data[i] = row
    if set(data)!=set(IDS):
        raise ValueError("incomplete data")
    return data


if __name__=="__main__":
    aggregate(portable())
