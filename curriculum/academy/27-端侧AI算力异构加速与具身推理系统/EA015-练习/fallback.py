import json

CASES = (
    ("low", -4, -4), ("lower-edge", -3, -4), ("middle", 0, 2),
    ("upper-edge", 3, 8), ("high", 4, 8),
)


def require(test, name):
    if not test:
        raise RuntimeError(name)


def candidate(x, allow=True, fault="none"):
    if type(x) is not int:
        return "INVALID_INPUT", None, []
    trace = ["scale:preferred"]
    z = 2 * x
    if not allow:
        return "NO_ROUTE", None, trace
    if fault == "identity":
        y = z
    else:
        y = min(6, max(-6, z))
    trace.append("limit:preferred" if fault == "mislabel" else "limit:reference")
    return "OK", y + 2, trace + ["shift:preferred"]


def verify_case(row, expected):
    status, output, trace = row
    return {
        "result_ok": status == "OK" and output == expected,
        "route_ok": trace == ["scale:preferred", "limit:reference", "shift:preferred"],
    }


def main():
    report = []
    for name, x, expected in CASES:
        row = candidate(x)
        verdict = verify_case(row, expected)
        require(all(verdict.values()), name)
        report.append({"case": name, "input": x, "output": row[1], **verdict})
    require(verify_case(candidate(0, fault="identity"), 2) ==
            {"result_ok": True, "route_ok": True}, "insufficient witness")
    require(verify_case(candidate(-4, fault="identity"), -4) ==
            {"result_ok": False, "route_ok": True}, "semantic negative")
    require(verify_case(candidate(4, fault="identity"), 8) ==
            {"result_ok": False, "route_ok": True}, "upper semantic negative")
    require(verify_case(candidate(0, fault="mislabel"), 2) ==
            {"result_ok": True, "route_ok": False}, "route negative")
    require(candidate(4, allow=False) == ("NO_ROUTE", None, ["scale:preferred"]),
            "policy negative")
    require(candidate(True) == ("INVALID_INPUT", None, []), "input negative")
    print(json.dumps({"cases": report, "negative_checks": 6}, sort_keys=True))


if __name__ == "__main__":
    main()
