import json
import sys
from pathlib import Path

def same(actual, expected, case):
    if actual != expected:
        raise SystemExit("independent table mismatch: "+case)

data=json.loads(Path(sys.argv[1]).read_bytes())
table={
    "baseline":("ABCDE","public",[],[],True),
    "changed_bytes":("ABCDE","public",[["C","digest_mismatch"]],[],False),
    "no_pin":("ABCDE","public",[["B","missing_pin"]],[],False),
    "restricted_public":("ABCDE","public",[],[["E","denied"]],False),
    "same_restriction_internal":("ABCDE","internal",[],[],True),
    "unknown_public":("ABCDE","public",[],[["E","unknown_purpose"]],False),
    "missing_notice":("ABCDE","public",[],[["D","notice_missing"]],False),
    "undeclared_edge":("ABCDEQ","public",[["Q","undeclared"]],[["Q","unknown_node"]],False),
}
same(set(data),set(table),"scenario set")
for k,(scope,purpose,technical,rights,eligible) in table.items():
    want={"scope":list(scope),"purpose":purpose,"technical":technical,
          "rights_on_declared":rights,"eligible":eligible}
    same(data[k],want,k)
print("eight independent closure/purpose rows passed")
