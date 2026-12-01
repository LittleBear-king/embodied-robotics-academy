"""Two fictional layer diagrams, no machine or manufacturing specification."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Orientation:
    layer_normal: tuple
    hidden_faces: frozenset
    unknowns: frozenset


def compare(o, tensile_path, required_faces):
    if len(o.layer_normal) != 3 or len(tensile_path) != 3:
        raise ValueError("expected paper 3-vectors")
    if set(o.layer_normal) - {-1, 0, 1} or sum(x*x for x in o.layer_normal) != 1:
        raise ValueError("expected directed cardinal model axis")
    if sum(x*x for x in tensile_path) == 0:
        raise ValueError("nonzero fictional load direction required")
    projection = abs(sum(x*y for x, y in zip(o.layer_normal, tensile_path)))
    return projection, required_faces & o.hidden_faces, o.unknowns


REQUIRED = frozenset({"inside-face", "mount-face", "hole-edge"})
A = Orientation((0, 0, 1), frozenset({"inside-face"}), frozenset({"wall", "hole"}))
B = Orientation((1, 0, 0), frozenset({"hole-edge"}), frozenset({"wall", "hole"}))


class Tests(unittest.TestCase):
    def test_two_orientations_tradeoff(self):
        self.assertEqual(compare(A, (1, 0, 0), REQUIRED), (0, {"inside-face"}, {"wall", "hole"}))
        self.assertEqual(compare(B, (1, 0, 0), REQUIRED), (1, {"hole-edge"}, {"wall", "hole"}))

    def test_projection_depends_on_load_direction(self):
        self.assertEqual(compare(A, (0, 0, 1), REQUIRED)[0], 1)
        self.assertEqual(compare(B, (0, 0, 1), REQUIRED)[0], 0)
        self.assertEqual(compare(B, (-1, 0, 0), REQUIRED)[0], 1)

    def test_access_change_not_strength_evidence(self):
        clearer = replace(A, hidden_faces=frozenset())
        self.assertEqual(compare(clearer, (1, 0, 0), REQUIRED), (0, set(), {"wall", "hole"}))

    def test_extraneous_faces_not_required(self):
        extra = replace(B, hidden_faces=B.hidden_faces | {"decorative"})
        self.assertEqual(compare(extra, (1, 0, 0), REQUIRED)[1], {"hole-edge"})

    def test_invalid(self):
        for o, v in [(replace(A, layer_normal=(1, 0, 1)), (1, 0, 0)), (A, (0, 0, 0))]:
            with self.assertRaises(ValueError):
                compare(o, v, REQUIRED)


if __name__ == "__main__":
    unittest.main(verbosity=2)
