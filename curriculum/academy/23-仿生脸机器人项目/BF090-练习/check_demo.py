"""Independent snapshot and file identity check without loading the builder."""
import hashlib
import json
import sys
from pathlib import Path

BAD={
 "wrong_role":{"BF082":"FAIL","BF087":"UNKNOWN"}, "long_tail":{"BF083":"FAIL"},
 "stalled":{"BF087":"FAIL"}, "unseen":{"BF082":"UNKNOWN","BF087":"UNKNOWN"},
 "one_release":{"BF084":"FAIL"}, "missing_anchor":{"BF085":"UNKNOWN"},
 "asset_alias":{"BF086":"FAIL"}, "forbidden_edge":{"BF081":"FAIL"},
 "device_probe":{"BF088":"FAIL"}, "stale_commit":{"BF089":"FAIL"},
 "premature_commit":{"BF089":"FAIL"},
}
SPECIAL={
 "good":("PAPER_READY","PAPER_READY","PAPER_CANDIDATE","1.3.0-rc.1"),
 "tamper":("DIGEST_MISMATCH","PAPER_READY","STAY_BASELINE","1.2.0"),
 "wrong_identity":("IDENTITY_MISMATCH","PAPER_READY","STAY_BASELINE","1.2.0"),
 "missing_rollback":("PAPER_READY","MISSING","NO_ELIGIBLE_VERSION",None),
 "wrong_rollback":("PAPER_READY","DIGEST_MISMATCH","NO_ELIGIBLE_VERSION",None),
 "unsupported":("MODE_NOT_SUPPORTED","PAPER_READY","BLOCKED_MODE","1.2.0"),
 "startup_extra":("MANIFEST_REJECT","PAPER_READY","STAY_BASELINE","1.2.0"),
 "unsupported_omitted":("MANIFEST_REJECT","PAPER_READY","STAY_BASELINE","1.2.0"),
}
GREEN={f"BF{i:03}":"PASS" for i in range(81,90)}


def verify(path, bundle_dir=None):
    r=json.loads(path.read_text(encoding="utf-8"))
    if r["contract"]!="paper-release-v1" or [z["name"] for z in r["results"]]!=list(SPECIAL)+list(BAD):
        raise ValueError("unexpected case set")
    for key, version in (("baseline","1.2.0"),("candidate","1.3.0-rc.1")):
        d=r["bundles"][version]
        raw=(json.dumps(d,sort_keys=True,indent=2)+"\n").encode()
        if (hashlib.sha256(raw).hexdigest()!=r["inventory"][key] or d["version"]!=version or
            d["startup"]!=["paper-replay","fixed-fixture","text-report"] or
            set(d["unsupported"])!={"auto-resume","device-enumeration","device-write","live"}):
            raise ValueError("bundle identity")
        if bundle_dir is not None and (bundle_dir/(version+".json")).read_bytes()!=raw:
            raise ValueError("external bundle bytes")
    for z in r["results"]:
        name=z["name"]
        c,b=z["candidate"],z["rollback"]
        want=SPECIAL.get(name,("GATE_REJECT","PAPER_READY","STAY_BASELINE","1.2.0"))
        if (c["state"],b["state"],z["selection"],z["current"])!=want:
            raise ValueError("manual selection: "+name)
        cg=dict(GREEN,**BAD[name]) if name in BAD else GREEN if c["state"]=="PAPER_READY" else {}
        bg=GREEN if b["state"]=="PAPER_READY" else {}
        if c["gates"]!=cg or b["gates"]!=bg:
            raise ValueError("manual gates: "+name)
    print("BF090 PASS: 19 paper selections, two immutable bundles, nine independent gates")


if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(path,Path(sys.argv[2]) if len(sys.argv)>2 else None)
