"""Reproduce a tiny fictional byte artifact; no container, build, or downloads."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import unittest


@dataclass(frozen=True)
class Manifest:
    source: str
    deps: tuple
    image: str
    arch: str


def paper_artifact(m):
    if not all((m.source, m.image, m.arch)) or not m.deps:
        raise ValueError("incomplete paper provenance")
    names = [a for a, b in m.deps if a and b]
    if len(names) != len(m.deps) or len(set(names)) != len(names):
        raise ValueError("duplicate or empty paper dependency")
    body = asdict(m)
    body["deps"] = sorted(m.deps)
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def receipt(m):
    return sha256(paper_artifact(m)).hexdigest()


class Tests(unittest.TestCase):
    case = Manifest("src-demo-r1", (("one", "paper-1"), ("two", "paper-7")),
                    "image-demo-c1", "arch-demo-a")

    def test_reordered_coordinate_same_bytes_by_contract(self):
        self.assertEqual(paper_artifact(self.case),
                         paper_artifact(replace(self.case, deps=tuple(reversed(self.case.deps)))))

    def test_each_input_part_changes_output(self):
        edits = (replace(self.case, source="src-demo-r2"),
                 replace(self.case, deps=(("one", "paper-2"), ("two", "paper-7"))),
                 replace(self.case, image="image-demo-c2"),
                 replace(self.case, arch="arch-demo-b"))
        for changed in edits:
            self.assertNotEqual(receipt(self.case), receipt(changed))

    def test_expected_known_toy_encoding(self):
        expected = (b'{"arch":"arch-demo-a","deps":[["one","paper-1"],["two","paper-7"]],'
                    b'"image":"image-demo-c1","source":"src-demo-r1"}')
        self.assertEqual(paper_artifact(self.case), expected)
        self.assertEqual(receipt(self.case), sha256(expected).hexdigest())

    def test_missing_and_duplicate_refused(self):
        for changed in (replace(self.case, source=""),
                        replace(self.case, deps=(("one", "paper-1"), ("one", "paper-8"))),
                        replace(self.case, deps=(("one", ""),))):
            with self.assertRaises(ValueError):
                paper_artifact(changed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
