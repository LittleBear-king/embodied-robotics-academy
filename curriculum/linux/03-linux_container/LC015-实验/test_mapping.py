import unittest
from mapping import fixture,review,translate,validate

class MappingTests(unittest.TestCase):
    def test_cases(self):
        expected = {
            "blue_uid_zero":("translated",(0,20,80)),
            "green_uid_zero":("translated",(0,40,100)),
            "blue_gid_zero":("translated",(0,50,110)),
            "blue_last":("translated",(3,23,83)),
            "blue_boundary":("unmapped:blue:middle",(4,)),
            "second_edge_gap":("unmapped:middle:outer",(9,41)),
            "through_middle":("translated",(9,41)),
            "readback_blue":("translated",(100,40,8)),
            "readback_green":("translated",(100,40,0)),
            "readback_gap":("unmapped:green:middle",(80,20)),
            "outside_range":("unmapped:blue:middle",(127,)),
        }
        data=fixture()
        self.assertEqual(set(data["queries"]),set(expected))
        for name,query in data["queries"].items():
            with self.subTest(name=name):
                self.assertEqual(review(data,query),expected[name])

    def test_partial_inverse_per_edge(self):
        data=fixture()
        for edge in data["spaces"].values():
            for kind in ("uid","gid"):
                rows=edge[kind]
                validate(rows,data["limit"])
                for value in range(data["limit"]):
                    result=translate(rows,value)
                    if result is not None:
                        self.assertEqual(translate(rows,result,True),value)

    def test_reject_bad_intervals(self):
        vectors=(
            ([(0,10,2),(1,20,2)],"overlap"),
            ([(0,10,2),(4,11,2)],"overlap"),
            ([(0,10,0)],"invalid interval"),
            ([(127,10,2)],"outside model"),
            ([(0,127,2)],"outside model"),
        )
        for rows,reason in vectors:
            with self.subTest(rows=rows):
                with self.assertRaisesRegex(ValueError,reason):
                    validate(rows,128)

    def test_sibling_is_not_an_ancestor(self):
        data=fixture()
        with self.assertRaisesRegex(ValueError,"not a recorded ancestor"):
            review(data,["blue","uid","green",0,False])
