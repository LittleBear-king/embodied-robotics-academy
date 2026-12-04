import unittest
from dataclasses import replace
from layers import evaluate, witnesses

class Contract(unittest.TestCase):
    def setUp(self):
        self.key,self.demo = witnesses()
    def test_exact_named_scenarios(self):
        self.assertEqual({name:(o["state"],o["boundary"]) for name,rows in self.demo.items()
                          if (o:=evaluate(rows,self.key))},
          {"full":("completed_in_fixture",None),"acceptance_only":("unconfirmed","axis"),
           "stale_generation":("unconfirmed","surface"),"same_time":("unconfirmed","surface"),
           "echo":("unconfirmed","surface"),"denied":("rejected","admission"),
           "surface_miss":("contradicted","surface"),"late":("unconfirmed","surface"),
           "ambiguous_duplicate":("unconfirmed","surface")})
    def test_delivery_evidence_never_counts_as_physical(self):
        self.assertEqual(evaluate(self.demo["acceptance_only"],self.key)["supported"],
                         ["intent","admission","delivery"])
    def test_other_boot_does_not_fill(self):
        seq=self.demo["full"]
        extra=replace(seq[-1],key=replace(self.key,boot="run-z"))
        self.assertEqual(evaluate([*seq[:-1],extra],self.key)["boundary"],"surface")
    def test_sink_no_order_dependency_in_transport(self):
        seq=self.demo["full"]
        self.assertEqual(evaluate(seq,self.key),evaluate(seq[::-1],self.key))
    def test_deterministic_cutoff(self):
        self.assertEqual(evaluate(self.demo["full"],self.key,50)["state"],"completed_in_fixture")
        self.assertEqual(evaluate(self.demo["full"],self.key,49)["boundary"],"surface")
    def test_other_channel_does_not_fill(self):
        seq=self.demo["full"]
        extra=replace(seq[-1],key=replace(self.key,channel="lip-right"))
        self.assertEqual(evaluate([*seq[:-1],extra],self.key)["boundary"],"surface")
