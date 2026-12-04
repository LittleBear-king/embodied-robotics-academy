import unittest
from contract import MAPS, batch, load

class ContractTest(unittest.TestCase):
    def test_two_maps_one_unchanged_input(self):
        p=load()
        for m,expected in (("link_A",0.0),("tendon_B",16.0)):
            state, plans=batch([p],m,108,112,m)
            self.assertEqual(state,"planned")
            self.assertAlmostEqual(plans[0].local_degrees,expected)
            # Hand-derived independent inverse at this sample, not sensor feedback.
            q=plans[0].local_degrees
            self.assertAlmostEqual((12-q)/6 if m=="link_A" else 1+(q-4)/12,2)
        self.assertEqual(p,load())

    def reject(self, expected, changes=None, **kw):
        p=load()
        args=dict(requests=[dict(p,**(changes or {}))],m="link_A",start=108,end=112,active_map="link_A")
        args.update(kw)
        self.assertEqual(batch(**args),(expected,()))

    def test_invalid_packets(self):
        for reason,change in (("fields",{"motor_id":1}),("schema",{"schema":2}),("schema",{"schema":True}),("unsupported",{"side":"right"}),("coordinates",{"frame":"camera"}),("coordinates",{"unit":"m"}),("number",{"value":float("nan")}),("number",{"value":True}),("epoch",{"epoch":"sim-B"}),("time_type",{"until":140.0}),("id",{"id":""}),("out_of_domain",{"value":3.1})):
            with self.subTest(change=change):
                self.reject(reason,change)

    def test_time(self):
        self.reject("expired_at_handoff",end=140)
        self.reject("time_window",start=140,end=141)
        self.reject("time_window",start=99,end=103)
        self.reject("clock_reversed",end=107)
        self.assertEqual(batch([load()],"link_A",100,139,"link_A")[0],"planned")

    def test_batch_rollback_and_version(self):
        p=load()
        self.reject("out_of_domain",requests=[p,dict(p,id="second",value=-2.5)],m="tendon_B",active_map="tendon_B")
        self.reject("duplicate",requests=[p,p])
        self.reject("map_changed",active_map="tendon_B")
        self.reject("empty",requests=[])
        self.reject("map_unknown",m="typo",active_map="typo")
if __name__=="__main__": unittest.main()
