"""Offline rail-cpsat-2. Preserve the v1 feasible physical schedules."""
from collections import defaultdict
from scipy.optimize import linear_sum_assignment
from app.services.optimization.model import Model, durations


class Tight(Model):
    def resource(self, key, rows):
        r = self.r[key]
        if (r.kind != "block" or r.capacity != 1 or not r.headway
                or any(k == key for k, _ in self.rules)
                or any(u.historical for u in rows)
                or len({u.train for u in rows}) != len(rows)):
            return super().resource(key, rows)
        padded = []
        for u, slot in zip(rows, self.intervals[key], strict=True):
            size = self.m.get_int_var_from_proto_index(slot.proto.interval.size.vars[0])
            padded.append(self.m.new_interval_var(u.start, size+r.headway, u.end+r.headway, "separation"))
        self.m.add_no_overlap(padded)
        # Retain capacity over unpadded intervals and closures only where needed.
        if self.effects[key]:
            original = self.r[key]
            self.r[key] = r.model_copy(update={"headway": 0})
            super().resource(key, rows)
            self.r[key] = original

    def __init__(self, *args):
        self.blocks = defaultdict(list)
        self.floor = 0
        self.arrivals = {}
        super().__init__(*args)
        self.individual = self.floor
        self.extra = {}
        for key, jobs in self.blocks.items():
            if len({j[0] for j in jobs}) != len(jobs):
                continue
            gap = 0 if any(k == key for k, _ in self.rules) else self.r[key].headway
            # Order statistic of exits, relaxing train identities and release dates.
            at = min(j[1] for j in jobs)
            exits = []
            for size in sorted(j[2] for j in jobs):
                at += size
                exits.append(at)
                at += gap
            costs = [[w*max(0, x+tail-due-late) for x in exits]
                     for _, _, _, tail, due, late, w in jobs]
            ii, jj = linear_sum_assignment(costs)
            self.extra[key] = sum(costs[i][j] for i, j in zip(ii, jj))
        self.floor += max(self.extra.values(), default=0)
        if self.cost:
            self.m.add(sum(self.cost) >= self.floor)
        self.guard()

    def train(self, t):
        super().train(t)
        pos = self.positions[t.id]
        due = t.stops[-1].arrival
        if pos.lifecycle == "COMPLETED":
            arrival = pos.times[-1].actual_arrival
        else:
            groups = defaultdict(list)
            for u in self.rows[t.id]:
                groups[u.start.index].append(u)
            visits = []
            fixed = t.id in self.entered
            at = self.entered.get(t.id, max(self.now, t.release+t.initial_delay))
            for idx, group in groups.items():
                u = next(x for x in group if x.movement is None)
                r = self.r[u.key]
                if r.kind == "block":
                    size = min(durations(t, r, self.effects[u.key], self.h))
                else:
                    size = max([self.dwell[r.station]] +
                               [self.spec[x.key].duration for x in group if x.movement])
                if fixed and not visits:
                    size = max(size, self.now+1-at)
                visits.append((idx, at, size, r))
                at += size
            arrival = visits[-1][1]
            late = max(0, arrival-due)
            latest = self.h
            variables = self.m.proto.variables
            for idx, earliest, size, r in reversed(visits):
                latest -= size
                if r.kind == "block" and r.capacity == 1:
                    self.blocks[r.id].append((t.id, earliest, size, arrival-earliest-size,
                                              due, late, t.priority_weight))
                upper = earliest if fixed and idx == visits[0][0] else latest
                if earliest > latest:
                    self.m.add(False)
                else:
                    variables[idx].domain[:] = [earliest, upper]
            if late <= self.h:
                assert variables[-1].name == "delay"
                variables[-1].domain[0] = late
        self.arrivals[t.id] = arrival
        self.floor += t.priority_weight*max(0, arrival-due)
