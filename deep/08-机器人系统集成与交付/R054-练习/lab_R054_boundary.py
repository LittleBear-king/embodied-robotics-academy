"""Pure paper records. Never writes bag files, replays, or touches ROS."""
from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Row:
    family: str
    ident: str
    tick: int
    fields: dict


ALLOW = {
    "feedback": {"joint_code": str, "quality": int},
    "command": {"intent_class": str},
    "diagnostic": {"state_code": str, "count": int}
}
VOCAB = {
    "joint_code": {"J1", "J2"}, "intent_class": {"paper-A", "paper-B"},
    "state_code": {"OK", "LATE"}
}


def classify(rows):
    output={k:[] for k in ALLOW}
    rejected=[]
    seen=set()
    for r in rows:
        if (not isinstance(r.ident,str) or not (r.ident.startswith("paper-")
                and r.ident[6:].isascii() and r.ident[6:].isdigit() and len(r.ident)<13)
                or type(r.tick) is not int or r.tick<0 or (r.family,r.ident) in seen):
            raise ValueError("invalid synthetic identity or timestamp")
        seen.add((r.family,r.ident))
        schema=ALLOW.get(r.family)
        if not schema or not r.fields.keys()>=schema.keys():
            rejected.append("unknown_family_or_missing_required")
            continue
        if not all(type(r.fields[k]) is typ and
                   (r.fields[k] in VOCAB[k] if k in VOCAB else 0 <= r.fields[k] <= 255)
                   for k,typ in schema.items()):
            rejected.append("invalid_public_value")
            continue
        output[r.family].append(Row(r.family,r.ident,r.tick,{k:r.fields[k] for k in schema}))
    return output,tuple(rejected)


class Checks(unittest.TestCase):
    def test_split_and_allowlist(self):
        a=Row("feedback","paper-1",3,{"joint_code":"J1","quality":1,"secret":"DROP"})
        b=Row("command","paper-1",1,{"intent_class":"paper-A","raw":"DROP"})
        c=Row("diagnostic","paper-1",2,{"state_code":"LATE","count":1,"nested":{"private":"DROP"}})
        out,bad=classify((a,b,c))
        self.assertEqual(bad,())
        self.assertEqual({k:out[k][0].fields for k in out},
                         {"feedback":{"joint_code":"J1","quality":1},
                          "command":{"intent_class":"paper-A"},
                          "diagnostic":{"state_code":"LATE","count":1}})
        self.assertNotIn("DROP",repr(out))
        self.assertEqual(len({v[0].ident for v in out.values()}),1)

    def test_no_free_text_in_allowed_field(self):
        res,bad=classify((Row("diagnostic","paper-2",0,{"state_code":"private free text","count":2}),
                          Row("feedback","paper-3",0,{"joint_code":"J2","quality":True})))
        self.assertEqual(sum(map(len,res.values())),0)
        self.assertEqual(bad,("invalid_public_value",)*2)
        self.assertNotIn("private",repr(bad))

    def test_unknown_family_cannot_enter_any_lane(self):
        d,bad=classify((Row("alien","paper-1",0,{"joint_code":"J1","quality":0}),))
        self.assertEqual(sum(map(len,d.values())),0)
        self.assertEqual(bad,("unknown_family_or_missing_required",))

    def test_fake_identifier_must_not_be_free_text(self):
        for ident in ("device-123","paper-person","paper-１２","paper-"):
            with self.assertRaises(ValueError):
                classify((Row("feedback",ident,0,{"joint_code":"J1","quality":0}),))

    def test_invalid_time_and_duplicate(self):
        a=Row("command","paper-1",1,{"intent_class":"paper-A"})
        for data in ((a,a),(Row("command","paper-2",-1,{}),)):
            with self.assertRaises(ValueError):
                classify(data)


if __name__=="__main__":
    unittest.main(verbosity=2)
