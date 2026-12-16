import sys
from collections import Counter

def audit(role, panel, revision, link, short, blocks):
    if role == "decor":
        return "OK" if (link, short, blocks) == ("-", "empty", []) else "DECORATIVE_CONTRACT"
    if short != "brief":
        return "SHORT_REQUIRED"
    counts = Counter(key for key, _, _ in blocks)
    if any(count > 1 for count in counts.values()):
        return "DUPLICATE"
    by_key = {key: (owner, rev) for key, owner, rev in blocks}
    if link not in by_key:
        return "UNBOUND"
    owner, rev = by_key[link]
    if owner != panel:
        return "WRONG_OWNER"
    if rev != revision:
        return "STALE"
    return "OK" if len(blocks) == 1 else "ORPHAN"

for line in sys.stdin:
    case, role, panel, rev, link, short, *raw = line.split()
    print(case, audit(role, panel, rev, link, short, [s.split(":") for s in raw]))
