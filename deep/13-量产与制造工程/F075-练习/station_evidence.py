"""Inert paper station change records; no device, station, release or external action."""
from dataclasses import dataclass, replace

EXPECTED_SCREEN = "paper-ui-r2"
EXPECTED_FIXTURE = "paper-fixture-B"
EXPECTED_METHOD = "paper-measure-B"
EXPECTED_SESSION = "paper-window-2"


@dataclass(frozen=True)
class Seen:
    display: str | None
    fixture: str | None
    fixture_basis: str | None
    method: str | None
    session: str | None


def screen_only(obs):
    return "DISPLAY_MATCH_ONLY" if obs.display == EXPECTED_SCREEN else "DISPLAY_NOT_MATCHED"


def full(obs):
    if obs.display is None or obs.fixture is None or obs.fixture_basis is None or obs.method is None or obs.session is None:
        return "UNKNOWN"
    if obs.fixture_basis != "separate-paper-source":
        return "SOURCE_NOT_INDEPENDENT"
    if obs.session != EXPECTED_SESSION:
        return "SCOPE_STALE"
    checks = (obs.display == EXPECTED_SCREEN, obs.fixture == EXPECTED_FIXTURE,
              obs.method == EXPECTED_METHOD)
    return "PAPER_EVIDENCE_MATCH" if all(checks) else "PAPER_ROLE_MISMATCH"


def verify():
    a = Seen(EXPECTED_SCREEN, EXPECTED_FIXTURE, "separate-paper-source", EXPECTED_METHOD, EXPECTED_SESSION)
    rows = (a,
            replace(a, fixture="paper-fixture-A"),
            replace(a, method="paper-measure-A"),
            replace(a, session="paper-window-1"),
            replace(a, fixture_basis="copied-display"),
            replace(a, fixture=None),
            replace(a, display="paper-ui-r1"))
    # Independently written hand audit against the distinct required roles.
    truth = ("PAPER_EVIDENCE_MATCH", "PAPER_ROLE_MISMATCH",
             "PAPER_ROLE_MISMATCH", "SCOPE_STALE", "SOURCE_NOT_INDEPENDENT",
             "UNKNOWN", "PAPER_ROLE_MISMATCH")
    assert tuple(full(r) for r in rows) == truth
    assert tuple(screen_only(r) for r in rows) == ("DISPLAY_MATCH_ONLY",)*6 + ("DISPLAY_NOT_MATCHED",)
    assert full(replace(a, display=None)) == "UNKNOWN"
    print("PASS: same display hides wrong fixture, wrong method, stale/copy and missing")
    print("Synthetic paper role names only. No real station screening, tooling, equipment, actions or release.")


if __name__ == "__main__":
    verify()
