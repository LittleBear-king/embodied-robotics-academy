"""Audit fixed fictional records. No hardware tests, waveforms, or controls."""
import numpy as np

# record, purpose, coupling label, endpoint, fixture, acceptance linkage
docs = [
    ("self-reported-static-event", "immunity", "contact-transient-role", "shell", "r1", True),
    ("paper-port-emission-result", "emission", "conducted", "aux", "r1", True),
    ("generic-method-note", "emission", "radiated", "whole", "r1", False),
    ("paper-field-immunity-result", "immunity", "radiated", "whole", "r2", True),
]
checks = [
    ("misuse-static-as-emission", 0, ("emission", "radiated", "whole", "r1"),
     "PURPOSE_MISMATCH"),
    ("paper-matched-row", 1, ("emission", "conducted", "aux", "r1"),
     "MATCHED_PAPER_RECORD"),
    ("method-is-not-acceptance", 2, ("emission", "radiated", "whole", "r1"),
     "ACCEPTANCE_MISSING"),
    ("assembly-not-matched", 3, ("immunity", "radiated", "whole", "r1"),
     "CONFIGURATION_MISMATCH"),
    ("same-purpose-wrong-form", 1, ("emission", "radiated", "aux", "r1"),
     "COUPLING_MISMATCH"),
    ("same-purpose-wrong-port", 1, ("emission", "conducted", "other-port", "r1"),
     "ENDPOINT_MISMATCH"),
]
labels = ("PURPOSE_MISMATCH", "COUPLING_MISMATCH", "ENDPOINT_MISMATCH",
          "CONFIGURATION_MISMATCH", "ACCEPTANCE_MISSING")


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


observed = []
for label, ptr, wanted, exact in checks:
    name, *packed = docs[ptr]
    mask = np.equal(np.asarray(packed[:4]), np.asarray(wanted))
    missing = [*np.flatnonzero(~mask), *([] if packed[4] else [4])]
    got = labels[missing[0]] if missing else "MATCHED_PAPER_RECORD"
    require(got == exact, label + " paper expected")
    observed.append(got == "MATCHED_PAPER_RECORD")
    print(f"{label}: {name} -> {got}")
require(int(np.count_nonzero(observed)) == 1, "match count")
