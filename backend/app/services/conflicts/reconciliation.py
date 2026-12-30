"""Read-only identity matching across state and hypothetical reports."""
def reconcile(before, after):
    if (before.scenario_id, before.scenario_fingerprint) != (after.scenario_id, after.scenario_fingerprint):
        raise ValueError("Incompatible scenario reports")
    old = {c.conflict_id:c for c in before.conflicts}
    new = {c.conflict_id:c for c in after.conflicts}
    changes = {k:[] for k in ("NEW","PERSISTENT","UPDATED","CLEARED","OUTSIDE_HORIZON","SUPERSEDED","UNKNOWN")}
    for key in sorted(old.keys() | new.keys()):
        a, b = old.get(key), new.get(key)
        if not a:
            label = "NEW"
        elif after.state_version < before.state_version or after.policy != before.policy:
            label = "SUPERSEDED"
        elif b:
            fields = ("start","end","required","value","source","related","continuing")
            label = "PERSISTENT" if all(getattr(a,k)==getattr(b,k) for k in fields) else "UPDATED"
        elif a.end <= after.start and a.source == "observed" and not a.continuing and all(
                u.end is not None for u in a.evidence):
            label = "CLEARED"
        elif a.start >= after.horizon or a.end <= after.start:
            label = "OUTSIDE_HORIZON"
        elif any(g.resource == a.resource or g.train in a.train_ids for g in after.coverage):
            label = "UNKNOWN"
        elif any(c.resource == a.resource and set(c.train_ids).intersection(a.train_ids)
                 and c.start < a.end and c.end > a.start for c in new.values()):
            label = "SUPERSEDED"
        else:
            label = "CLEARED"
        changes[label].append(key)
    return changes


def compare(before, after):
    changes = reconcile(before, after)
    a, b = before.conflicts, after.conflicts
    left, right = {c.resource for c in a}, {c.resource for c in b}
    return dict(original=before, proposed=after, changes=changes,
                remaining=changes["PERSISTENT"]+changes["UPDATED"],
                added_resources=sorted(right-left), removed_resources=sorted(left-right),
                duration_delta=sum(c.duration for c in b)-sum(c.duration for c in a),
                feasibility_assessed=False)
