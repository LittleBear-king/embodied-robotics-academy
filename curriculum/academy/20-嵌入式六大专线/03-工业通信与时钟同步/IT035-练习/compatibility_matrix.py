"""Paper-choice audit only: no device, network, frame, or live negotiation."""
from dataclasses import dataclass, replace
from typing import Optional


CLASSIC, FD, FAST = ("classic", "iso_fd_plain", "iso_fd_brs")
MODES = {CLASSIC, FD, FAST}


@dataclass(frozen=True)
class Node:
    label: str
    epoch: str = "inventory-7"
    classic: Optional[bool] = True
    fd_class: Optional[str] = "active"
    fd_edition: Optional[str] = "iso"
    brs_endpoint: Optional[bool] = True
    brs_noninterference: Optional[bool] = True
    host_modes: Optional[tuple] = (CLASSIC, FD, FAST)
    app: Optional[tuple] = ((CLASSIC, "contract-c"), (FD, "contract-f"),
                            (FAST, "contract-f"))


@dataclass(frozen=True)
class Segment:
    members: tuple
    epoch: str = "inventory-7"
    complete: Optional[bool] = True
    physical: tuple = ((CLASSIC, True), (FD, True), (FAST, True))


@dataclass(frozen=True)
class Policy:
    src: str = "producer"
    dst: str = "consumer"
    order: tuple = ((FAST, "contract-f"),)
    fallback_authorized: bool = False


def assess(s, p, mode, app_contract):
    if mode not in MODES or not isinstance(app_contract, str) or not app_contract:
        raise ValueError("unknown candidate contract")
    if p.src == p.dst:
        raise ValueError("need two distinct classroom endpoint labels")
    by_name = {m.label: m for m in s.members}
    if len(by_name) != len(s.members):
        raise ValueError("unresolved duplicate node label")
    blocked, unknown = [], []

    def requirement(value, key):
        if value is False:
            blocked.append(key)
        elif value is not True:
            unknown.append(key)

    if s.complete is not True:
        unknown.append("membership_not_proved")
    requirement(dict(s.physical).get(mode), "physical:" + mode)
    for role in (p.src, p.dst):
        if role not in by_name:
            (blocked if s.complete is True else unknown).append(role + ":endpoint_missing")
    for n in s.members:
        name = n.label + ":"
        endpoint = n.label in (p.src, p.dst)
        if not s.epoch or n.epoch != s.epoch:
            unknown.append(name + "stale_or_unlinked_epoch")
            continue
        if mode == CLASSIC:
            requirement(n.classic, name + "classic")
        elif n.fd_class == "legacy":
            blocked.append(name + "legacy_fd_disturbance_risk")
        elif n.fd_class == "tolerant":
            if endpoint:
                blocked.append(name + "tolerant_not_endpoint")
        elif n.fd_class == "active":
            if n.fd_edition != "iso":
                (blocked if n.fd_edition == "non_iso" else unknown).append(name + "fd_edition")
            if endpoint and mode == FAST:
                requirement(n.brs_endpoint, name + "brs_endpoint")
        else:
            unknown.append(name + "fd_class")
        if mode == FAST and not endpoint and n.fd_class in ("active", "tolerant"):
            requirement(n.brs_noninterference, name + "brs_noninterference")
        if endpoint:
            if n.host_modes is None:
                unknown.append(name + "host_modes")
            else:
                requirement(mode in n.host_modes, name + "host_mode")
            app = None if n.app is None else dict(n.app).get(mode)
            if app is None:
                unknown.append(name + "app_contract")
            elif app != app_contract:
                blocked.append(name + "app_contract")
    state = "blocked" if blocked else "unproved" if unknown else "qualified_on_paper"
    return state, tuple(sorted(blocked)), tuple(sorted(unknown))


def select(s, p):
    if not p.order or len({mode for mode, _ in p.order}) != len(p.order):
        raise ValueError("empty or ambiguous approved order")
    trials = []
    choices = p.order if p.fallback_authorized is True else p.order[:1]
    for mode, contract in choices:
        result = assess(s, p, mode, contract)
        trials.append((mode, result))
        if result[0] == "qualified_on_paper":
            return mode, tuple(trials)
    return None, tuple(trials)


def check():
    a, b, observer = Node("producer"), Node("consumer"), Node("observer")
    s, p = Segment((a, b, observer)), Policy()
    legacy = replace(observer, fd_class="legacy")
    tolerant = replace(observer, fd_class="tolerant")
    with_legacy = replace(s, members=(a, b, legacy))
    with_tolerant = replace(s, members=(a, b, tolerant))
    b_tol = replace(s, members=(a, replace(b, fd_class="tolerant"), observer))
    fall = replace(p, order=((FAST, "contract-f"), (FD, "contract-f"),
                             (CLASSIC, "contract-c")), fallback_authorized=True)
    speed = replace(s, physical=((CLASSIC, True), (FD, True), (FAST, None)))
    app_mismatch = replace(s, members=(a, replace(b, app=((CLASSIC, "old-c"),
                         (FD, "contract-f"), (FAST, "contract-f"))), legacy))
    small = [
        (assess(s, p, CLASSIC, "contract-c"), ("qualified_on_paper", (), ())),
        (assess(s, p, FD, "contract-f"), ("qualified_on_paper", (), ())),
        (assess(s, p, FAST, "contract-f"), ("qualified_on_paper", (), ())),
        (assess(with_legacy, p, FD, "contract-f")[1], ("observer:legacy_fd_disturbance_risk",)),
        (assess(with_legacy, p, FAST, "contract-f")[0], "blocked"),
        (assess(with_legacy, p, CLASSIC, "contract-c")[0], "qualified_on_paper"),
        (assess(with_tolerant, p, FAST, "contract-f")[0], "qualified_on_paper"),
        (assess(replace(s, members=(a, b, replace(tolerant, brs_noninterference=None))),
                p, FAST, "contract-f")[2], ("observer:brs_noninterference",)),
        (assess(replace(s, members=(a, b, replace(observer, brs_noninterference=False))),
                p, FAST, "contract-f")[1], ("observer:brs_noninterference",)),
        (assess(b_tol, p, FD, "contract-f")[1], ("consumer:tolerant_not_endpoint",)),
        (assess(speed, p, FAST, "contract-f")[2], ("physical:iso_fd_brs",)),
        (assess(speed, p, FD, "contract-f")[0], "qualified_on_paper"),
        (select(s, fall)[0], FAST),
        (select(speed, fall)[0], FD),
        (select(with_legacy, fall)[0], CLASSIC),
        (select(with_legacy, replace(fall, fallback_authorized=False))[0], None),
        (len(select(with_legacy, replace(fall, fallback_authorized=False))[1]), 1),
        (select(app_mismatch, fall)[0], None),
        (assess(app_mismatch, p, CLASSIC, "contract-c")[1], ("consumer:app_contract",)),
        (assess(replace(s, complete=False), p, FD, "contract-f")[2], ("membership_not_proved",)),
        (assess(replace(s, members=(a, b, replace(observer, epoch="inventory-6"))),
                p, FD, "contract-f")[2], ("observer:stale_or_unlinked_epoch",)),
        (assess(replace(s, members=(a, b, replace(observer, fd_class=None))),
                p, FD, "contract-f")[0], "unproved"),
        (assess(replace(s, members=(a, b, replace(observer, fd_edition="non_iso"))),
                p, FD, "contract-f")[1], ("observer:fd_edition",)),
        (assess(replace(s, members=(a, b, replace(observer, fd_edition=None))),
                p, FD, "contract-f")[2], ("observer:fd_edition",)),
        (assess(replace(s, members=(a, replace(b, brs_endpoint=False), observer)),
                p, FAST, "contract-f")[1], ("consumer:brs_endpoint",)),
        (assess(replace(s, members=(a, replace(b, brs_endpoint=None), observer)),
                p, FAST, "contract-f")[2], ("consumer:brs_endpoint",)),
        (assess(replace(with_legacy, physical=((FAST, None),)), p, FAST, "contract-f"),
         ("blocked", ("observer:legacy_fd_disturbance_risk",), ("physical:iso_fd_brs",))),
        (assess(replace(s, members=(a, replace(b, host_modes=(CLASSIC,)), observer)),
                p, FD, "contract-f")[1], ("consumer:host_mode",)),
        (assess(replace(s, members=(a, replace(b, app=None), observer)),
                p, FD, "contract-f")[2], ("consumer:app_contract",)),
        (assess(replace(s, members=(a,), complete=True), p, FD, "contract-f")[0], "blocked"),
        (assess(replace(s, members=(a,), complete=None), p, FD, "contract-f")[0], "unproved"),
        (assess(replace(s, members=(a, b, replace(observer, host_modes=None, app=None))),
                p, FD, "contract-f")[0], "qualified_on_paper"),
    ]
    for n, (got, expected) in enumerate(small, 1):
        assert got == expected, (n, got, expected)
    from itertools import permutations, product
    explored = 0
    for fd_class, edition, covered, physics in product(
        ("active", "legacy", "tolerant", None), ("iso", "non_iso", None),
        (True, None), (True, False, None),
    ):
        temp = replace(s, complete=covered, physical=((FD, physics),),
                       members=(a, b, replace(observer, fd_class=fd_class, fd_edition=edition)))
        verdict = assess(temp, p, FD, "contract-f")
        expected = (covered is True and physics is True and (
            fd_class == "tolerant" or (fd_class == "active" and edition == "iso")))
        assert (verdict[0] == "qualified_on_paper") == expected
        for ordering in permutations(temp.members):
            assert assess(replace(temp, members=ordering), p, FD, "contract-f") == verdict
            explored += 1
    print(f"PASS: {len(small)} fixed checks and {explored} static matrix permutations")
    print("no fast qualification:", select(speed, fall))
    print("legacy bystander:", select(with_legacy, fall))
    print("classic fallback lacks common semantics:", select(app_mismatch, fall))


if __name__ == "__main__":
    check()
