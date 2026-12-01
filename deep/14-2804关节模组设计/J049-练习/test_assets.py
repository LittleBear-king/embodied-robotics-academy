from dataclasses import replace
from unittest import TestCase
from assets import demo, digest, verdict


class AssetTest(TestCase):
    def changed(self, part):
        ident, docs = demo()
        ident[part] = part + ":new"
        return {k for k, v in verdict(ident, docs).items() if v[0] != "match"}

    def test_baseline_content_address_id_is_not_approval(self):
        ids, records = demo()
        self.assertEqual({v[0] for v in verdict(ids, records).values()}, {"match"})

    def test_rotor_gear_and_board_impact_separate(self):
        self.assertEqual(self.changed("rotor"), {"electrical_zero", "position_proof"})
        self.assertEqual(self.changed("gearset"), {"conversion", "backlash_evidence", "position_proof"})
        self.assertEqual(self.changed("board"), {"electrical_zero", "output_reference", "position_proof"})

    def test_assembly_change_bound_to_mechanical_evidence(self):
        self.assertEqual(self.changed("assembly"), {"backlash_evidence", "position_proof"})

    def test_missing_unknown_identity_not_guessed(self):
        ids, docs = demo()
        del ids["rotor"]
        with self.assertRaisesRegex(ValueError, "identity"):
            verdict(ids, docs)

    def test_mutation_and_absence_propagate_separately(self):
        ids, docs = demo()
        docs["conversion"] = replace(docs["conversion"], payload="mutated")
        self.assertEqual(verdict(ids, docs)["conversion"], ("invalid_record", ()))
        self.assertEqual(verdict(ids, docs)["position_proof"], ("review_required", ("@conversion",)))
        del docs["conversion"]
        self.assertEqual(verdict(ids, docs)["conversion"], ("missing", ()))
        self.assertEqual(verdict(ids, docs)["position_proof"], ("review_required", ("@conversion",)))

    def test_new_valid_digest_still_invalidates_stale_reference(self):
        ids, docs = demo()
        c = docs["conversion"]
        payload = "new artifact content with same component identities"
        docs["conversion"] = replace(c, payload=payload, digest=digest(c.name, c.bindings, payload))
        self.assertEqual(verdict(ids, docs)["conversion"], ("match", ()))
        self.assertEqual(verdict(ids, docs)["position_proof"], ("review_required", ("@conversion",)))
