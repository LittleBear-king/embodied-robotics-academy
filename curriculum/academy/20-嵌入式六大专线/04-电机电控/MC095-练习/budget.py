"""Integer budget for paper paths. No timing measurement, device or control."""
from itertools import product

def bound(mode, trace, interference, deadline):
    stages = {"ordinary": 6, "fallback": 10, "exit": 3}
    if mode not in stages or interference is None:
        return None, "UNKNOWN"
    total = 4 + stages[mode] + (3 if trace else 0) + interference
    return total, "WITHIN" if total <= deadline else "OVER"

def check(a, b):
    if a != b:
        raise AssertionError((a,b))

fixed = [
    (("ordinary", False, 0, 17), (10, "WITHIN")),
    (("fallback", True, 0, 17), (17, "WITHIN")),
    (("fallback", True, 1, 17), (18, "OVER")),
    (("exit", True, 1, 17), (11, "WITHIN")),
    (("ordinary", True, None, 17), (None, "UNKNOWN")),
    (("invented", False, 0, 17), (None, "UNKNOWN")),
]
for inputs, want in fixed:
    check(bound(*inputs),want)
    print(*inputs,"->",*want)

# Independent timetable constructed as contiguous occupied tick sets.
words = {"ordinary": "aaaaooobbb", "fallback": "aaaaffffffffff",
         "exit": "aaaaxxx"}
count = 0
for mode, trace, delay, horizon in product(words,(False,True),range(5),range(8,24)):
    line = words[mode] + "ttt"*trace + "i"*delay
    crossed = any(t >= horizon for t,_ in enumerate(line))
    check(bound(mode,trace,delay,horizon),
          (len(line), {True:"OVER", False:"WITHIN"}[crossed]))
    count += 1
print(f"PASS {len(fixed)} fixed, {count} independent")
