"""Symbolic manifest review only: no filesystem, devices, or attestation."""
from dataclasses import dataclass,fields

@dataclass(frozen=True)
class Manifest:
    board: str | None
    revision: str | None
    driver: str | None
    config: str | None
    contract: str | None

@dataclass(frozen=True)
class Observation:
    session: str
    binding: bool | None
    content: Manifest
    remark: str | None


def token(value):
    return isinstance(value,str) and bool(value)


def verify(expected,observation,session):
    names=tuple(f.name for f in fields(Manifest))
    if (not token(session) or not token(observation.session)
            or (observation.binding is not None and type(observation.binding) is not bool)
            or any(not token(getattr(expected,name)) for name in names)):
        raise ValueError("invalid fictional manifest contract")
    if observation.binding is not True or observation.session!=session:
        return "unbound",(),()
    missing,bad=[],[]
    for name in names:
        actual=getattr(observation.content,name)
        if actual is None:
            missing.append(name)
        elif not token(actual):
            raise ValueError("invalid fictional observation")
        elif actual!=getattr(expected,name):
            bad.append(name)
    return ("mismatch" if bad else "unknown" if missing else "compatible",
            tuple(bad),tuple(missing))
