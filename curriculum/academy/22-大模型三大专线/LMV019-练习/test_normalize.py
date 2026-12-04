from unittest import TestCase,main
from normalize import *
class T(TestCase):
    def test_base(self):
        r=evaluate(load())
        self.assertEqual((r["low"],r["high"]),((10,-10,5),(30,30,5)))
        self.assertEqual(r["test"],[[["9/2","1/4","0"],["out_of_train_range:paper-x"]],
                                    [["1/2","2","0"],["out_of_train_range:paper-y","constant_drift:fixed-code"]],
                                    [["0","0","0"],[]]])
    def test_no_refit(self):
        d=load(); old=evaluate(d);d["test"].append([999,999,17]);new=evaluate(d)
        self.assertEqual((old["low"],old["high"],old["train"],old["test"]),(new["low"],new["high"],new["train"],new["test"][:-1]))
    def test_bad_order(self):
        d=load();m=fit(d["features"],d["train"])
        with self.assertRaises(ValueError):m.apply(d["features"][::-1],d["test"][0])
    def test_missing(self):
        with self.assertRaises(ValueError):fit(["a","b"],[[0,None]])
    def test_empty(self):
        with self.assertRaises(ValueError):fit(["x"],[])
    def test_negative(self):self.assertEqual(fit(["x"],[[2],[4]]).apply(["x"],[1]),((F(-1,2),),("out_of_train_range:x",)))
    def test_bad_bool(self):
        with self.assertRaises(ValueError):fit(["a"],[[True]])
if __name__=="__main__":main()
