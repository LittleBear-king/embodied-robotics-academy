"""Re-run only fixed accepted RA021–029 bytes, in memory and isolated modes."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS = (
    ("RA021-练习/mc_return.py", "49d2053517b9e348e91812007f8c21737121f50a5a1659c03d850f72051bae5a"),
    ("RA022-练习/first_visit.py", "79da2d957b33b1d6606b37e5c87fc03714a288bf0dc05b770bd9f9d1d71a6763"),
    ("RA023-练习/every_visit.py", "d553dcd64b3655971f1b43fd79007db807ed113c9ff7bd61ade173e03b396373"),
    ("RA024-练习/td_error.py", "fcf5c3d2f38bf4e55ce29a91e1599928e4cd67d019518f79b5c6e3de40836a43"),
    ("RA025-练习/bootstrap_bias.py", "06329818a3b4e3bd86c3c74fa78e8a6c86c57a310cf8179ecd12c328a9532d54"),
    ("RA026-练习/nstep_return.py", "b4e78ec6c3391cdddf8c920e3297c010b44eb7a94f2f681ae869db931553e696"),
    ("RA027-练习/eligibility.py", "5a006a760a073ed503e8ad4bbace3fd9b87f53c4ce63882f75cbba7657a3922e"),
    ("RA028-练习/terminal_masks.py", "905e3e21b5c9249b88a23ee2bbeace65d1a5619fe19446a8e977f19e03326d6e"),
    ("RA029-练习/estimator_variance.py", "3c8f47f9aacd9ddedc49e0e34a9671935b7ec305bf525775f9f1467eaba15d44"),
)
DEFAULT = Path(__file__).resolve().parents[1]


def invoke(blob, flag, args=()):
    return subprocess.run([sys.executable, flag, "-", *args], input=blob,
                          capture_output=True, check=True, timeout=35).stdout


def stage(base=DEFAULT):
    prepared = []
    for rel, digest in PINS:
        blob = (base/rel).read_bytes()
        if sha256(blob).hexdigest() != digest:
            raise ValueError("fixed offline digest mismatch: "+rel)
        prepared.append((rel, digest, blob))
    results = {}
    for rel, digest, blob in prepared:
        for mode in ("-IB", "-IOB"):
            invoke(blob, mode)
        a = invoke(blob, "-IB", ("report",))
        b = invoke(blob, "-IOB", ("report",))
        if not a or a != b or not isinstance(json.loads(a), dict):
            raise ValueError("mode report invalid: "+rel)
        results[rel.split("-", 1)[0]] = {"input_sha256": digest,
                                        "report_sha256": sha256(a).hexdigest(),
                                        "both_modes_passed": True}
    return {"suite": "RA021-029-frozen-v1", "fixtures": results,
            "physical_authorized": False, "hardware_validated": False}


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("at most one fixed course-root argument")
    print(json.dumps(stage(Path(sys.argv[1]) if len(sys.argv) == 2 else DEFAULT), sort_keys=True))
