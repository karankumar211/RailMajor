from typing import Literal, get_args
from pydantic import Field
from app.domain.infrastructure import Contract, Seconds

Policy = Literal["FCFS","STATIC","EDD","DELAY","AGING"]
POLICIES = get_args(Policy)


class Limits(Contract):
    events: int = Field(default=2000,ge=1,le=20000,strict=True)
    attempts: int = Field(default=50000,ge=1,le=200000,strict=True)
    iterations: int = Field(default=20000,ge=1,le=100000,strict=True)
    depth: Literal[1,2] = 2
    timeout_ms: Seconds | None = None
    priority_seconds: Seconds = 300
    delay_weight: Seconds = 1
    aging_weight: int = Field(default=2,gt=0,strict=True)


def rank(policy,t,i,request,now,lateness,limits):
    weight = t.priority_weight
    due = t.stops[-1].arrival
    score = {"FCFS":request,"STATIC":-weight,"EDD":due,"DELAY":-lateness,
             "AGING":-(limits.priority_seconds*weight+limits.delay_weight*lateness+
                       limits.aging_weight*(now-request))}[policy]
    return score,request,-weight,due,t.id,i
