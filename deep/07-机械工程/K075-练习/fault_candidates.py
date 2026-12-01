"""Synthetic mechanical hypothesis reasoning. No real fault, repair or actions."""
import sys
import unittest

AXES=("joint_local_play","fiducial_shift","bulk_compliance")
MODELS={
    "bearing":(True,False,False),
    "fastener":(False,True,False),
    "material":(False,False,True),
}

def explain(values, same_scope=True, source_declared=True):
    if not same_scope or not source_declared:
        return "scope unresolved",(),()
    if tuple(values.keys()) != AXES or any(v is not None and type(v) is not bool for v in values.values()):
        raise ValueError("declare all toy witness roles in order")
    kept=tuple(name for name, signature in MODELS.items()
               if all(v is None or v==s for v,s in zip(values.values(),signature)))
    missing=tuple(k for k,v in values.items() if v is None)
    if not kept: state="none of the declared single-fault models explain observations"
    elif len(kept)>1: state="more than one toy explanation"
    elif missing: state="one remaining toy explanation with missing witnesses"
    else: state="one toy pattern fits; no physical attribution"
    return state,kept,missing

def what_one_witness_can_distinguish(explanations):
    return tuple(role for i,role in enumerate(AXES)
                 if len({MODELS[name][i] for name in explanations})>1)

def row(a,b,c): return dict(zip(AXES,(a,b,c)))

class Test(unittest.TestCase):
    def test_same_report_multiple_mechanisms(self):
        self.assertEqual(explain(row(None,None,None))[1],tuple(MODELS))
        self.assertEqual(what_one_witness_can_distinguish(tuple(MODELS)),AXES)
    def test_negative_is_information_missing_is_not(self):
        self.assertEqual(explain(row(False,None,False))[1],("fastener",))
        self.assertEqual(explain(row(None,None,False))[1],("bearing","fastener"))
        self.assertIn("missing witnesses",explain(row(False,None,False))[0])
    def test_single_candidates_with_distinct_witness(self):
        for name, signature in MODELS.items():
            state,found,missing=explain(row(*signature))
            self.assertEqual((found,missing),((name,),()))
            self.assertIn("no physical attribution",state)
    def test_joint_signature_and_no_in_domain_never_forced(self):
        self.assertFalse(explain(row(True,True,False))[1])
        self.assertFalse(explain(row(False,False,False))[1])
    def test_wrong_identity_and_candidates_only_mapping(self):
        self.assertEqual(explain(row(True,False,False),same_scope=False)[0],"scope unresolved")
        self.assertEqual(what_one_witness_can_distinguish(("bearing","fastener")),AXES[:2])
        with self.assertRaises(ValueError): explain(row(0,False,False))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for data in (row(None,None,None), row(False,None,False), row(False,True,False),row(True,True,False)):
            print(explain(data))
        print("All witnesses and hypotheses are fictional; no repair, approval, or hardware diagnosis.")
    else: sys.exit("use --test or no argument")
