"""Read-only paper evidence model; no devices, command generation, or I/O."""
from itertools import product

def report(request, latch, output, current, independent):
    if not current or not independent:
        return request, "?", "?"
    return request, latch, output

fixed = (
    ("positive_request_only", (1, "?", "?", True, True), (1, "?", "?")),
    ("remembered_but_blocked", (1, 1, 0, True, True), (1, 1, 0)),
    ("negative_request_positive_observation", (0, 1, 1, True, True), (0, 1, 1)),
    ("latch_only", (0, 1, "?", True, True), (0, 1, "?")),
    ("external_output_only", (0, "?", 0, True, True), (0, "?", 0)),
    ("obsolete", (1, 1, 1, False, True), (1, "?", "?")),
    ("echo", (1, 1, 1, True, False), (1, "?", "?")),
)
def expect(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))
for name, fields, wanted in fixed:
    expect(report(*fields), wanted)
    print(name, *wanted)

count = 0
eligible = {(True, True)}
for request, latch, output in product((0, 1, "?"), repeat=3):
    for current, independent in product((False, True), repeat=2):
        labels = {"request": request}
        if (current, independent) in eligible:
            labels.update(latch=latch, output=output)
        expect(report(request, latch, output, current, independent),
               tuple(labels.get(k, "?") for k in ("request", "latch", "output")))
        count += 1
print(f"PASS {len(fixed)} fixed, {count} independent")
