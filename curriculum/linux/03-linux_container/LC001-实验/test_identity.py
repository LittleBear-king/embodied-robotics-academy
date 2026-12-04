import unittest
import identity as i


class Evidence(unittest.TestCase):
    def test_name_parenthesis(self):
        r = i.stat_record("42 (a ) b()) S 7 " + "0 "*17 + "950")
        self.assertEqual((r["pid"],r["name"],r["ppid"],r["ticks"]), (42,"a ) b()",7,950))

    def test_short_record(self):
        with self.assertRaises(ValueError): i.stat_record("2 (hi) S")

    def test_comparison(self):
        r = dict(pid=8,ticks=4,namespace=[1,2],boot="a")
        for k, v in (("pid",7),("ticks",99),("namespace",[1,3]),("boot","b")):
            self.assertEqual(i.compare(r,{**r,k:v}),"different-key")
        self.assertEqual(i.compare(r,{**r,"name":"other"}),"compatible")
        self.assertEqual(i.compare(r,{"pid":8}),"unknown")

    def test_views(self):
        self.assertEqual(i.synthetic_views(401,388)["inner"],{"child":2,"parent":1})

    def test_transaction(self):
        r=i.run()
        self.assertEqual(r["lifecycle"],["observed_before_init","READY sum=45","wait=0"])
        if r["pidfd"]["supported"]:
            self.assertFalse(r["pidfd"]["readable_before"])
            self.assertTrue(r["pidfd"]["readable_after"])


if __name__ == "__main__": unittest.main()
