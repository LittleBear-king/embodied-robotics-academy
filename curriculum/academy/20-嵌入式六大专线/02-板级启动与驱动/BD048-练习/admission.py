"""Fictional dossier comparison; no system or device operations."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    key: tuple[str, str, str]
    scope: str
    accepted: bool | None


@dataclass(frozen=True)
class Case:
    expected: tuple[str, str, str]
    scope: str
    observed: Evidence | None
    operation: str
    qualified: bool | None


def known_key(key):
    return len(key) == 3 and all(isinstance(item, str) and item.strip() for item in key)


def decide(case, catalog):
    obs = case.observed
    if (obs is None or obs.accepted is not True or not case.scope
            or obs.scope != case.scope or not known_key(case.expected)
            or not known_key(obs.key) or not case.operation):
        return "unknown"
    if case.expected != obs.key:
        return "mismatch"
    if obs.key not in catalog:
        return "unlisted"
    if case.operation not in catalog[obs.key]:
        return "operation-unlisted"
    return "qualified" if case.qualified is True else "unknown"
