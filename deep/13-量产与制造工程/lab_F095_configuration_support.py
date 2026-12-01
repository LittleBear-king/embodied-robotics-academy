P0 = {
    "cfg": "DUCK-A",
    "exit": 80,
    "support_until": 110,
    "serviceables": {"calibration": 115, "firmware": 130, "fixture": 105},
    "archive_until": 140,
}
P1 = {
    "cfg": "DUCK-B",
    "exit": 90,
    "support_until": 100,
    "serviceables": {"calibration": 120, "firmware": 120, "fixture": 120},
    "archive_until": 95,
}


def check(cfg, time):
    gaps = {key for key in ("calibration", "firmware", "fixture")
            if cfg["serviceables"].get(key, -1) < time}
    if cfg["archive_until"] < time:
        gaps.add("archive")
    in_window = time <= cfg["support_until"]
    return ("out_of_support" if not in_window else "gap" if gaps else "candidate_only", gaps)


def main():
    assert 80 < 90 <= P0["support_until"]
    assert check(P0, 90) == ("candidate_only", set())
    print("PASS new-sale exit and supported service window differ")
    assert check(P0, 105) == ("candidate_only", set())
    assert check(P0, 106) == ("gap", {"fixture"})
    print("PASS inclusive availability boundary and service evidence gap")
    assert check(P1, 96) == ("gap", {"archive"})
    print("PASS live tooling cannot substitute for expired archive")
    assert check(P0, 111) == ("out_of_support", {"fixture"})
    print("PASS support cutoff does not erase tooling gaps or historical duties")
    missing = {**P1, "serviceables": {"fixture": 120, "firmware": 120}}
    assert check(missing, 91) == ("gap", {"calibration"})
    assert check(P0, 91) == ("candidate_only", set())
    print("PASS another configuration cannot supply missing evidence by name similarity")


if __name__ == "__main__":
    main()

