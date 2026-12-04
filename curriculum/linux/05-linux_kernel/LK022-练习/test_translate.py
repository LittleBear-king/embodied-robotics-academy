import unittest
from translate import fixture, replay

class TranslationExercise(unittest.TestCase):
    def test_cases(self):
        model = fixture()
        expected = {
            "cold_then_hit": [(1,"walk","tile-red"),(2,"hit","tile-red")],
            "recency": [(1,"walk","tile-red"),(2,"walk","tile-green"),(3,"hit","tile-red"),(4,"walk","tile-blue"),(5,"hit","tile-red"),(6,"walk","tile-green")],
            "space_scope": [(1,"walk","tile-red"),(2,"walk","tile-pink"),(3,"hit","tile-red")],
            "epoch_scope": [(1,"walk","tile-red"),(2,"walk","tile-yellow"),(3,"hit","tile-red")],
            "absent_pos": [(1,"absent",None),(2,"absent",None)],
            "unseen_pos": [(1,"unknown",None)],
            "missing_table": [(1,"missing-table",None)],
            "ambiguous_table": [(1,"ambiguous-table",None)],
        }
        self.assertEqual(set(model["samples"]), set(expected) | {"bad_order","wrong_model"})
        for name, rows in expected.items():
            with self.subTest(name=name):
                self.assertEqual(replay(model,model["samples"][name]), ("modeled",tuple(rows)))
        self.assertEqual(replay(model,model["samples"]["bad_order"]), ("bad-order",()))
        self.assertEqual(replay(model,model["samples"]["wrong_model"]), ("wrong-model",()))

    def test_cache_is_not_shared_between_samples(self):
        model = fixture()
        sample = model["samples"]["cold_then_hit"]
        self.assertEqual(replay(model,sample),replay(model,sample))
        self.assertEqual(replay(model,sample)[1][0][1],"walk")
