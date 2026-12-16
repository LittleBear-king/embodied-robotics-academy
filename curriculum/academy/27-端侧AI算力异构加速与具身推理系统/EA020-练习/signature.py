import hashlib
import json
from copy import deepcopy

FILES = {"table": b"red=1\nblue=0\n", "card": b"paper-demo\n"}
CONTRACT = {"axes": ["row", "column"], "shape": [2, 3], "dtype": "int8"}
DOMAIN = b"EA020-paper-v1\x00"


def require(ok, error):
    if not ok:
        raise ValueError(error)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def signature(files, contract):
    require(set(files) == {"table", "card"}, "file roles")
    require(all(type(v) is bytes for v in files.values()), "raw bytes")
    require(set(contract) == {"axes", "shape", "dtype"}, "contract fields")
    axes, shape, dtype = (contract[k] for k in ("axes", "shape", "dtype"))
    require(type(axes) is list and len(axes) == 2 and
            all(type(a) is str for a in axes) and set(axes) == {"row", "column"},
            "axes")
    require(type(shape) is list and len(shape) == 2 and
            all(type(n) is int and 1 <= n <= 64 for n in shape), "shape")
    require(type(dtype) is str and dtype in {"int8", "int16"}, "dtype")
    envelope = {"artifacts": {key: {"bytes": len(val), "sha256": digest(val)}
                              for key, val in files.items()},
                "contract": contract, "schema": 1}
    packed = json.dumps(envelope, separators=(",", ":"), sort_keys=True,
                        ensure_ascii=True, allow_nan=False).encode("ascii")
    return digest(DOMAIN + packed), packed, envelope


def report(files, contract, note):
    return {"signature": signature(files, contract)[0], "display_note": note}


def rejects(files, contract, reason):
    try:
        signature(files, contract)
    except ValueError as exc:
        require(str(exc) == reason, "wrong refusal")
    else:
        raise ValueError("invalid material accepted")


def main():
    baseline, packed, env = signature(FILES, CONTRACT)
    require(digest(b"") == "e3b0c44298fc1c149afbf4c8996fb924"
            "27ae41e4649b934ca495991b7852b855", "sha reference")
    require(baseline == "25b21d09bb43dda73e03f67507e1c0f8f403316959df54befdd23f024ab35099", "pinned fixture")
    require(signature(dict(reversed(list(FILES.items()))),
                      dict(reversed(list(CONTRACT.items()))))[:2] ==
            (baseline, packed), "stable dict order")
    require(report(FILES, CONTRACT, "first")["signature"] ==
            report(FILES, CONTRACT, "second")["signature"], "excluded note")
    alternate = dict(FILES, table=FILES["table"].replace(b"\n", b"\r\n"))
    require(signature(alternate, CONTRACT)[0] != baseline, "raw newline")
    require(signature(FILES, dict(CONTRACT, dtype="int16"))[0] != baseline,
            "dtype binding")
    require(signature(FILES, dict(CONTRACT, axes=["column", "row"]))[0] != baseline,
            "array order binding")
    require(signature({"card": FILES["table"], "table": FILES["card"]},
                      CONTRACT)[0] != baseline, "role binding")
    bad_shape = deepcopy(CONTRACT)
    bad_shape["shape"] = [True, 3]
    rejects(FILES, bad_shape, "shape")
    rejects({"table": FILES["table"]}, CONTRACT, "file roles")
    rejects(FILES, dict(CONTRACT, hint="new"), "contract fields")
    print(json.dumps({"signature": baseline, "canonical_bytes": len(packed),
                      "artifact_records": env["artifacts"], "controls": 9},
                     sort_keys=True))


if __name__ == "__main__":
    main()
