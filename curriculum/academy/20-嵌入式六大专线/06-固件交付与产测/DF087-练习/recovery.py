"""Offline recovery review exercise. Does not change or recover anything."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Context:
    subject: str
    change: str
    change_tick: int
    hardware: str
    config: str
    calibration: str
    peer: str


@dataclass(frozen=True)
class Backup:
    subject: str
    change: str
    captured: int
    config: str
    calibration: str
    inspected: bool


@dataclass(frozen=True)
class Authority:
    subject: str
    change: str
    image: str


def names(*values):
    return all(type(x) is str and x and x == x.strip() for x in values)


def tick(x):
    return type(x) is int and x >= 0


def evaluate(matrix, ctx, image, backup, approval, artifact_verified):
    if (not isinstance(ctx, Context)
            or not names(ctx.subject, ctx.change, ctx.hardware, ctx.config, ctx.calibration, ctx.peer, image)
            or not tick(ctx.change_tick) or type(artifact_verified) is not bool
            or any(type(row) is not tuple or len(row) != 5 or not names(*row) for row in matrix)):
        raise ValueError("invalid synthetic review context")
    if backup is not None and (
            not isinstance(backup, Backup)
            or not names(backup.subject, backup.change, backup.config, backup.calibration)
            or not tick(backup.captured) or type(backup.inspected) is not bool):
        raise ValueError("invalid synthetic backup label")
    if approval is not None and (
            not isinstance(approval, Authority) or not names(approval.subject, approval.change, approval.image)):
        raise ValueError("invalid synthetic authority label")
    if not artifact_verified:
        return "blocked", "artifact_unverified"

    direct = (ctx.hardware, image, ctx.config, ctx.calibration, ctx.peer)
    if direct in matrix:
        route = "direct_candidate"
    elif (backup and backup.inspected and (backup.subject, backup.change) == (ctx.subject, ctx.change)
          and backup.captured < ctx.change_tick
          and (ctx.hardware, image, backup.config, backup.calibration, ctx.peer) in matrix):
        route = "snapshot_candidate"
    else:
        return "blocked", "no_compatible_route"
    exact_authority = approval == Authority(ctx.subject, ctx.change, image)
    return ("ready_for_review" if exact_authority else "await_authority"), route
