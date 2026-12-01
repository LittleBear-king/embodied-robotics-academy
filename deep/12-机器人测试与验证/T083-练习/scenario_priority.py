"""Paper severity and probability ledgers; no device, risk certification or actual scheduling."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest

LEVELS=("critical","high","medium","low")
@dataclass(frozen=True)
class Row:
    key: str
    severity: str
    likelihood: tuple | None
    observed: bool

ROWS=(
    Row("critical unknown","critical",None,False),
    Row("high rare","high",(Q(1,1000),Q(3,1000)),False),
    Row("medium frequent","medium",(Q(2,5),Q(3,5)),False),
    Row("low observed","low",(Q(3,5),Q(4,5)),True),
)

def plan(rows,slots):
    if type(slots)!=int or slots<0 or len({r.key for r in rows})!=len(rows):
        raise ValueError("nonnegative budget and unique IDs required")
    for r in rows:
        if not r.key or r.severity not in LEVELS or (r.likelihood is not None and
           (len(r.likelihood)!=2 or any(not isinstance(x,Q) for x in r.likelihood) or
            not 0<=r.likelihood[0]<=r.likelihood[1]<=1)):
            raise ValueError("requires valid severity and an exact bounded interval or unknown")
    required=tuple(r for r in rows if r.severity=="critical" and not r.observed)
    unknown=tuple(r.key for r in rows if r.likelihood is None)
    gaps=tuple(r.key for r in rows if not r.observed)
    if len(required)>slots:
        return "insufficient budget",(),gaps,unknown
    options=sorted((r for r in rows if not r.observed and r.severity!="critical"),
                   key=lambda x:(LEVELS.index(x.severity),x.key))
    selected=tuple(r.key for r in (*required,*options[:slots-len(required)]))
    return "paper priorities only",selected,tuple(key for key in gaps if key not in selected),unknown

class Tests(unittest.TestCase):
    def test_unknown_critical_retained_and_kept_unknown(self):
        status,selected,remaining,unknown=plan(ROWS,2)
        self.assertEqual((status,selected,remaining,unknown),
                         ("paper priorities only",("critical unknown","high rare"),
                          ("medium frequent",),("critical unknown",)))
    def test_not_left_to_later_and_no_false_completion(self):
        self.assertEqual(plan(ROWS,0)[:2],("insufficient budget",()))
        self.assertEqual(plan(ROWS,1)[1],("critical unknown",))
        self.assertFalse(ROWS[0].observed)
    def test_low_frequency_not_a_key(self):
        a=list(ROWS)
        a[1]=replace(a[1],likelihood=(Q(1),Q(1)))
        a[2]=replace(a[2],likelihood=(Q(0),Q(0)))
        self.assertEqual(plan(a,2)[1],plan(ROWS,2)[1])
    def test_independent_domain_checks(self):
        for a in (ROWS+(ROWS[0],),(replace(ROWS[0],severity="other"),),
                  (replace(ROWS[0],likelihood=(Q(1,2),Q(1,3))),)):
            with self.assertRaises(ValueError): plan(a,3)
    def test_already_observed_is_not_new_sampling(self):
        a=(replace(ROWS[0],observed=True),)+ROWS[1:]
        self.assertEqual(plan(a,1)[1],("high rare",))
        self.assertIn("critical unknown",plan(a,1)[3])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for slots in (0,1,2,3): print(slots,plan(ROWS,slots))
        print("paper only; no actual operation or safety decision")
    else: sys.exit("use --test or no argument")
