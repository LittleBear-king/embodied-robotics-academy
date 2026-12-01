"""An entirely synthetic SLAM review artifact. No hardware, I/O, or authorization."""
from copy import deepcopy
import hashlib
import json
import sys
import unittest

BASE = {
    "map": {"id": "train-map-5", "origin": 0, "resolution": 1,
            "cells": ["free", "unknown", "occupied"]},
    "data_id": "train-pinned-replay-A",
    "config": {"domain": "offline-1d", "known_model": "pure translation",
               "max_holdout_error": 0, "origin_reference_frame": "train-frame-A"},
    "odom": [1, 1, 1],
    "loops": [
        {"id": "candidate-true", "appearance": 87, "measurement": 3, "holdout": [3, 3]},
        {"id": "candidate-alias", "appearance": 99, "measurement": 0, "holdout": [0, 3]},
        {"id": "candidate-unresolved", "appearance": 95, "measurement": 3, "holdout": [3]},
    ],
}


def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(x):
    return hashlib.sha256(canonical(x).encode("utf-8")).hexdigest()


PIN = "23eefe560e6c9189544076967f8b030a2f2c163c5c43086251d889ed5e49e7ea"


def rebuild(raw):
    if digest(raw) != PIN:
        return {"state": "training-input-mismatch"}
    trajectory = [0]
    for delta in raw["odom"]:
        trajectory.append(trajectory[-1]+delta)
    tolerance = raw["config"]["max_holdout_error"]
    accepted, rejected, unresolved = [], [], []
    for c in raw["loops"]:
        counts = len(c["holdout"])
        errors = [x-c["measurement"] for x in c["holdout"]]
        facts = {"id": c["id"], "appearance": c["appearance"], "measurement": c["measurement"],
                 "holdout": list(c["holdout"]), "signed_errors": errors}
        if counts < 2:
            unresolved.append(facts)
        elif any(abs(e) > tolerance for e in errors):
            rejected.append(facts)
        elif c["measurement"] != trajectory[-1]-trajectory[0]:
            unresolved.append(facts)
        else:
            accepted.append(facts)
    return {"state": "training-package-rebuilt-not-authorized",
            "map": deepcopy(raw["map"]), "trajectory": trajectory, "bad_edges": rejected,
            "accepted_edges": accepted, "unresolved_edges": unresolved, "frozen_config": deepcopy(raw["config"]),
            "data_id": raw["data_id"], "input_digest": PIN}


def review(raw, submitted):
    expected = rebuild(raw)
    return ("training-package-consistent-not-authorized"
            if expected.get("state") == "training-package-rebuilt-not-authorized"
            and canonical(expected) == canonical(submitted) else "training-review-incomplete-or-conflicted")


class Test(unittest.TestCase):
    def test_independent_counts_and_semantics(self):
        self.assertEqual(digest(BASE), PIN)
        package = rebuild(BASE)
        self.assertEqual(package["map"]["cells"], ["free", "unknown", "occupied"])
        self.assertEqual(package["trajectory"], [0, 1, 2, 3])
        self.assertEqual(package["bad_edges"], [
            {"id": "candidate-alias", "appearance": 99, "measurement": 0,
             "holdout": [0, 3], "signed_errors": [0, 3]}])
        self.assertEqual(package["accepted_edges"][0]["id"], "candidate-true")
        self.assertEqual(package["unresolved_edges"][0]["id"], "candidate-unresolved")

    def test_reorder_keys_not_observations(self):
        reverse = dict(reversed(tuple(BASE.items())))
        self.assertEqual(review(reverse, rebuild(BASE)), "training-package-consistent-not-authorized")
        wrong = deepcopy(BASE)
        wrong["loops"][0]["holdout"].reverse()  # equal values, no content change
        self.assertEqual(digest(wrong), PIN)
        wrong["loops"][1]["holdout"].reverse()
        self.assertEqual(rebuild(wrong), {"state": "training-input-mismatch"})

    def test_wrong_map_and_wrong_config_detected(self):
        for group, key, val in (("map", "id", "train-map-6"), ("config", "max_holdout_error", 1)):
            wrong = deepcopy(BASE)
            wrong[group][key] = val
            self.assertEqual(review(wrong, rebuild(BASE)), "training-review-incomplete-or-conflicted")

    def test_missing_hard_failure_and_tampered_output(self):
        for field in ("bad_edges", "trajectory", "frozen_config"):
            package = rebuild(BASE)
            del package[field]
            self.assertEqual(review(BASE, package), "training-review-incomplete-or-conflicted")
        package = rebuild(BASE)
        package["map"]["cells"][1] = "free"
        self.assertEqual(BASE["map"]["cells"][1], "unknown")
        self.assertEqual(review(BASE, package), "training-review-incomplete-or-conflicted")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    elif sys.argv[1:] == ["--summary"]:
        print(review(BASE, rebuild(BASE)))
    elif not sys.argv[1:]:
        print(json.dumps(rebuild(BASE), ensure_ascii=False, sort_keys=True, indent=2))
    else:
        raise SystemExit("usage: slam_review.py [--test | --summary]")
