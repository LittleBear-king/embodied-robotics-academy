import itertools
import json
from pathlib import Path
import unittest
from audit_handoff import ROLES,check_integrity,digest,read_json
from paper_replay import replay

HERE=Path(__file__).resolve().parent
TRUSTED="682e055eebdae843afea50e58590e3cdf2a0bc4e9620b3c3e9965e7df438b7d3"

class Independent(unittest.TestCase):
    def read_bundle(self):
        return (HERE/"manifest.json").read_bytes(),{k:(HERE/k).read_bytes() for k in ROLES}
    def test_known_envelope(self):
        w,files=self.read_bundle()
        self.assertEqual(check_integrity(w,files,TRUSTED),"integrity-ok")
        out=replay(read_json(files["raw_trials.json"]),read_json(files["paper_spec.json"]))
        self.assertEqual(out,files["expected_report.json"])
        self.assertEqual(json.loads(out),{"fail":1,"passed":1,"unknown":1,"max_abs":3,
                                         "rows":[["a","pass",1],["b","fail",3],["c","unknown",None]]})
        self.assertEqual(check_integrity(w+b"\n",files,TRUSTED),"manifest-mismatch")
        for name in files:
            self.assertEqual(check_integrity(w,{**files,name:files[name]+b" "},TRUSTED),"asset-hash-mismatch")
            shorter={k:v for k,v in files.items() if k!=name}
            self.assertEqual(check_integrity(w,shorter,TRUSTED),"asset-set-mismatch")
        self.assertEqual(check_integrity(w,{**files,"extra":b""},TRUSTED),"asset-set-mismatch")
    def test_provenance_is_not_ground_truth(self):
        wire,files=self.read_bundle()
        fake=dict(files)
        fake["expected_report.json"]=b'{}\n'
        spec=read_json(wire)
        spec["assets"]["expected_report.json"]["sha256"]=digest(fake["expected_report.json"])
        substituted=json.dumps(spec,sort_keys=True).encode()
        self.assertEqual(check_integrity(substituted,fake,TRUSTED),"manifest-mismatch")
        self.assertEqual(check_integrity(substituted,fake,digest(substituted)),"integrity-ok")
        self.assertNotEqual(replay(read_json(fake["raw_trials.json"]),read_json(fake["paper_spec.json"])),
                            fake["expected_report.json"])
        with self.assertRaises(ValueError): read_json(b'{"label":0,"label":1}')
        with self.assertRaises(ValueError): read_json(b'{"label":NaN}')
    def test_finite_oracle(self):
        opts=tuple(itertools.product((None,-1,0,1,2),(-1,0,1)))
        for a,b in itertools.product(opts,repeat=2):
            for limit in (0,1,2):
                raw=dict(id="paper-run-r17",trials=[dict(name=k,observed=x,target=y)
                         for k,(x,y) in zip("bac",(b,a,(None,1)))])
                got=json.loads(replay(raw,dict(version="paper-spec-1",unit="paper-mm",threshold=limit)))
                expected=[]
                for name,(x,y) in zip("abc",(a,b,(None,1))):
                    if x is None:
                        expected.append([name,"unknown",None])
                    else:
                        valid=set(range(y-limit,y+limit+1))
                        span=len(range(min(x,y),max(x,y)))
                        expected.append([name,"pass" if x in valid else "fail",span])
                self.assertEqual(got["rows"],expected)
                self.assertEqual(got["max_abs"],max([row[2] for row in expected if row[2] is not None],default=None))
                for label,key in (("pass","passed"),("fail","fail"),("unknown","unknown")):
                    self.assertEqual(got[key],[r[1] for r in expected].count(label))
        with self.assertRaises(ValueError): replay(dict(id="paper-run-r17",trials=[]),
               dict(version="paper-spec-1",unit="paper-mm",threshold=2))
