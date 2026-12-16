"""Load only known literal assignments, then independently audit without NumPy."""
import ast
from pathlib import Path


def fixtures():
    source = Path(__file__).with_name("matrix.py")
    tree = ast.parse(source.read_text(encoding="utf8"))
    result = {}
    for item in tree.body:
        if type(item) is not ast.Assign or len(item.targets) != 1:
            continue
        field = item.targets[0]
        if type(field) is ast.Name and field.id in {"docs", "checks"}:
            if field.id in result:
                raise ValueError("duplicate fixture assignment")
            result[field.id] = ast.literal_eval(item.value)
    if result.keys() != {"docs", "checks"}:
        raise ValueError("missing fixture")
    return result["docs"], result["checks"]


def decide(actual, request):
    if len(actual) != 5 or len(request) != 4 or type(actual[-1]) is not bool:
        raise ValueError("fixture contract")
    for observed, needed, reason in zip(
        actual[:-1],
        request,
        ("PURPOSE_MISMATCH", "COUPLING_MISMATCH", "ENDPOINT_MISMATCH",
         "CONFIGURATION_MISMATCH"),
        strict=True,
    ):
        if observed != needed:
            return reason
    if actual[-1] is False:
        return "ACCEPTANCE_MISSING"
    return "MATCHED_PAPER_RECORD"


docs, checks = fixtures()
accepted = 0
for label, ptr, wanted, expected in checks:
    name, *record = docs[ptr]
    result = decide(record, wanted)
    if result != expected:
        raise RuntimeError("unexpected scalar result: " + label)
    accepted += result == "MATCHED_PAPER_RECORD"
    print(f"{label}: {name} -> {result}")
if accepted != 1:
    raise RuntimeError("unexpected match count")
# Independent nonprinting controls: explicit shape rejection and context precedence.
try:
    decide(["emission", "conducted", False], ("emission", "radiated", "other", "r2"))
except ValueError:
    pass
else:
    raise RuntimeError("shape validation did not reject")
if decide(("immunity", "conducted", "aux", "r1", False),
          ("emission", "radiated", "other", "r2")) != "PURPOSE_MISMATCH":
    raise RuntimeError("first mismatch precedence")
