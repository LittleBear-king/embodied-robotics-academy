"""Abstract phase/evidence comparison; no protocol framing or actual I/O."""

def classify(first, data, end, payload):
    signals = first, data, end
    if any(value not in (None, "A", "N") for value in signals) or type(payload) is not bool:
        raise ValueError("invalid classroom evidence")
    rows = tuple((role, "unknown" if candidate is None else
                  "matches" if candidate == expected else "differs")
                 for role, candidate, expected in zip("PDF", signals, ("A", "A", "N")))
    statuses = {kind for _, kind in rows}
    result = ("phase-discrepancy" if "differs" in statuses else
              "phase-unverified" if "unknown" in statuses else
              "paper-supported" if payload else "payload-unverified")
    return result, rows
