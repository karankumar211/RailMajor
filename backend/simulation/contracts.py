"""Offline only. Time and durations are integer scenario seconds."""
from typing import Literal
from pydantic import Field
from app.domain.infrastructure import Contract
from app.domain.disruptions import Disruption
from app.services.dispatch.policies import Policy
from app.services.validation.contracts import digest

VERSION = "simulation-1"


class Settings(Contract):
    seed: int = Field(default=42,ge=0)
    profile: Literal["research-1","fixture"]="research-1"
    horizon: int = Field(default=86400,gt=0,le=86400)
    policy: Policy="EDD"
    mode: Literal["online","fixed","replan","rolling"]="online"
    stochastic: bool=False
    run_extra: int=Field(default=30,ge=0,le=600)
    dwell_extra: int=Field(default=10,ge=0,le=600)
    release_extra: int=Field(default=20,ge=0,le=600)
    unexpected: tuple[Disruption,...]=()
    events: int=Field(default=5000,ge=1,le=20000)
    attempts: int=Field(default=100000,ge=1,le=200000)
    postponements: int=Field(default=2000,ge=1,le=20000)
    idle: int=Field(default=86400,gt=0)
    wall: float=Field(default=30,gt=0,le=120)
    replans: int=Field(default=2,ge=0,le=5)
    cooldown: int=Field(default=60,ge=0)
    period: int=Field(default=0,ge=0)
    deviation: int=Field(default=1,ge=0)
    solver_seconds: float=Field(default=.5,gt=0,le=2)


def noise(cfg, train, i, kind):
    if not cfg.stochastic:
        return 0
    maximum = getattr(cfg,kind+"_extra")
    return int(digest([cfg.seed,train,i,kind])[:16],16)%(maximum+1)
