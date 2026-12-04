import unittest
from parcels import audit, digest, load


class ParcelTests(unittest.TestCase):
    def setUp(self):
        self.doc=load()

    def test_base(self):
        self.assertEqual(audit(self.doc)[0],'paper-online-projection-only')

    def test_selection_cannot_prove_handoff(self):
        del self.doc['rows'][1]
        self.assertEqual(audit(self.doc),['missing:handoff',['select']])

    def test_online_does_not_backfill_early(self):
        del self.doc['rows'][2]
        self.assertEqual(audit(self.doc),['missing:early',['select','handoff']])

    def test_early_is_not_online(self):
        self.doc['rows'].pop()
        self.assertEqual(audit(self.doc)[0],'missing:online')

    def test_identity_fields_are_not_optional(self):
        for index in range(5):
            d=load()
            d['rows'][2][0][index]='wrong'
            self.assertEqual(audit(d)[0],'missing:early')

    def test_reference_or_projection_can_conflict(self):
        self.doc['rows'][1][-1]['reference']='other'
        self.assertEqual(audit(self.doc)[0],'projection-conflict:handoff')
        d=load()
        d['rows'][3][-1]['value']='other'
        self.assertEqual(audit(d)[0],'projection-conflict:online')

    def test_order_and_duplicate(self):
        self.doc['rows'][3][2]=25
        self.assertEqual(audit(self.doc)[0],'out-of-order:online')
        d=load()
        d['rows'].append(d['rows'][3][:])
        self.assertEqual(audit(d)[0],'ambiguous:online')

    def test_digest_is_projection_only(self):
        c=self.doc['candidate']
        self.assertEqual(digest(c),digest(dict(reversed(list(c.items())))))
        self.assertNotEqual(digest(c),digest(dict(c,value='other')))
