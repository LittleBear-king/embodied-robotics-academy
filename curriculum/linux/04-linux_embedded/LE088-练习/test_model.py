from copy import deepcopy
from itertools import product
import unittest
from model import decide,fixture

class Readouts(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def test_reference(self):
        self.assertEqual(decide(self.f,False)["mode"],"isolated")
        s=decide(self.f,True)
        self.assertEqual((s["mode"],s["read_generation"],s["current_generation"]),("historical",8,9))

    def test_exhaustive_independent_old_image(self):
        images={(None if v is None else 4*v,False):v for v in [None,*range(-3,4)]}
        f=self.f
        for fine,tag,shadow_val,bits in product([None,*range(-12,13)],[False,True],
                [None,*range(-3,4)],product((False,True),repeat=4)):
            fresh,verified,owned,policy=bits
            sh=dict(device=f["device"] if owned else "other",generation=9 if fresh else 8,
                    coarse=shadow_val,verified=verified)
            world=(fine,tag)
            match=world in images and images[world]==shadow_val and all((fresh,verified,owned))
            r=decide(f|dict(current=dict(generation=9,fine=fine,extension=tag),latest_shadow=sh),policy)
            self.assertEqual(r["mode"],"same-generation" if match else ("historical" if policy else "isolated"))
            self.assertEqual(r["representable"],world in images)

    def test_mutation_is_not_recovery(self):
        f=deepcopy(self.f)
        a,b=decide(f,True),decide(f,True)
        self.assertEqual((a,b),(a,a))
        self.assertEqual(f,self.f)
        self.assertFalse(a["writes_allowed"] or a["runtime_verified"])

    def test_snapshot_wrong_device_or_not_verified(self):
        for x in (dict(device="other"),dict(verified=False),dict(generation=9),dict(generation=10)):
            self.assertEqual(decide(self.f|dict(snapshot=self.f["snapshot"]|x),True)["mode"],"isolated")

    def test_loss_of_extension_is_not_readback(self):
        c=self.f["current"]|dict(fine=8)
        sh=self.f["latest_shadow"]|dict(generation=9)
        self.assertEqual(decide(self.f|dict(current=c,latest_shadow=sh),False)["mode"],"same-generation")
        self.assertEqual(decide(self.f|dict(current=c|dict(extension=True),latest_shadow=sh),False)["mode"],"isolated")

    def test_bad_domains(self):
        for x in (dict(fine=True),dict(fine=13),dict(extension=1),dict(generation=True)):
            with self.assertRaises(ValueError):
                decide(self.f|dict(current=self.f["current"]|x),False)
