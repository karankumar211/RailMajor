from typing import Literal
from pydantic import Field
from app.domain.infrastructure import Contract

VERSION = "rail-cpsat-1"


class Config(Contract):
    horizon: int = Field(gt=0,le=10**8,strict=True)
    mode: Literal["full","rolling"]="full"
    objective: Literal["weighted_delay"]="weighted_delay"
    warm: Literal["COLD","EDD","STATIC","BEST"]="BEST"
    seconds: float = Field(default=2,gt=0,le=30)
    deterministic: float = Field(default=1,gt=0,le=20)
    workers: int = Field(default=1,ge=1,le=4,strict=True)
    seed: int = Field(default=42,ge=0,lt=2**31,strict=True)
    relative_gap: float = Field(default=0,ge=0,le=1)
    absolute_gap: float = Field(default=0,ge=0,le=10**8)
    max_variables: int = Field(default=100000,ge=1,le=150000,strict=True)
    max_constraints: int = Field(default=200000,ge=1,le=300000,strict=True)


class Unsupported(ValueError):
    pass
