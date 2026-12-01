"""Offline pseudo-replication worksheet; no real devices, dates, or inference claims."""
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
import sys
import unittest


@dataclass(frozen=True)
class Device:
    key: str
    count: int
    successes: int


BALANCED=(Device("A",100,100),Device("B",100,100),Device("C",100,0),Device("D",100,0))
UNBALANCED=(Device("A",100,100),Device("B",100,100),Device("C",10,0),Device("D",10,0))


def compare(devices):
    if (not devices or len({d.key for d in devices})!=len(devices)
        or any(type(d.count) is not int or type(d.successes) is not int
               or d.count<=0 or not 0<=d.successes<=d.count for d in devices)):
        raise ValueError("invalid cluster ledger")
    n=len(devices)
    m=sum(d.count for d in devices)
    weighted=Q(sum(d.successes for d in devices),m)
    rates=tuple(Q(d.successes,d.count) for d in devices)
    equal=sum(rates)/n
    return {"frames":m,"devices":n,"frame mean":weighted,"device mean":equal,
            "frame iid variance proxy":weighted*(1-weighted)/m,
            "device bootstrap variance":sum((rate-equal)**2 for rate in rates)/n**2}


def exact_cluster_variance(devices):
    means=[sum(Q(d.successes,d.count) for d in seq)/len(devices)
           for seq in product(devices,repeat=len(devices))]
    mu=sum(means)/len(means)
    return sum((x-mu)**2 for x in means)/len(means)


class Checks(unittest.TestCase):
    def test_balanced_agree_mean_not_variance(self):
        x=compare(BALANCED)
        self.assertEqual((x["frames"],x["devices"]),(400,4))
        self.assertEqual(x["frame mean"],x["device mean"])
        self.assertEqual(x["device bootstrap variance"],Q(1,16))
        self.assertEqual(x["frame iid variance proxy"],Q(1,1600))

    def test_exhaustive_resampling(self):
        self.assertEqual(exact_cluster_variance(BALANCED),Q(1,16))
        self.assertEqual(exact_cluster_variance(UNBALANCED),compare(UNBALANCED)["device bootstrap variance"])

    def test_duplicate_frames_false_precision(self):
        more=tuple(Device(d.key,d.count*4,d.successes*4) for d in BALANCED)
        x=compare(more)
        self.assertEqual(x["device bootstrap variance"],Q(1,16))
        self.assertEqual(x["frame iid variance proxy"],Q(1,6400))

    def test_unbalanced_changes_estimand(self):
        y=compare(UNBALANCED)
        self.assertEqual((y["frame mean"],y["device mean"]),(Q(10,11),Q(1,2)))

    def test_a_new_device_is_not_a_duplicate_frame(self):
        group=BALANCED+(Device("E",100,50),)
        z=compare(group)
        self.assertEqual((z["devices"],z["frames"]),(5,500))
        self.assertEqual(z["device mean"],Q(1,2))
        self.assertEqual(z["device bootstrap variance"],Q(1,25))
        self.assertEqual(exact_cluster_variance(group),Q(1,25))
        self.assertEqual(compare(group[::-1]),z)

    def test_validation(self):
        for data in ((),BALANCED+BALANCED[:1],(Device("Z",0,0),),(Device("Z",2,3),)):
            with self.assertRaises(ValueError):
                compare(data)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for key,ds in (("balanced",BALANCED),("unbalanced",UNBALANCED)):
            print(key,compare(ds))
    else:
        sys.exit("use --test or no argument")
