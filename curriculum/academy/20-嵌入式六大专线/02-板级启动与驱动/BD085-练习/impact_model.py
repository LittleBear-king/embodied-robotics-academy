"""Decision model for one fully specified, entirely fictitious erratum."""
from dataclasses import dataclass

DOMAINS = (
    frozenset(("rice", "bean")),
    frozenset(("first", "next")),
    frozenset(("compact", "wide")),
    frozenset(("batch", "single")),
)
KEY = ("rice", "first", "compact", "batch")
YES, NO, UNKNOWN = "in_scope", "excluded", "unresolved"

@dataclass(frozen=True)
class Finding:
    component: str
    path: str

def decide(candidate_columns):
    if type(candidate_columns) is not tuple or len(candidate_columns) != len(DOMAINS):
        raise ValueError("exactly four candidate columns")
    for candidates, domain in zip(candidate_columns, DOMAINS):
        if type(candidates) is not frozenset or not candidates or not candidates <= domain:
            raise ValueError("nonempty known-domain candidate column required")
    def classify(columns, key):
        if any(item not in choices for choices, item in zip(columns, key)):
            return NO
        if all(len(choices) == 1 for choices in columns):
            return YES
        return UNKNOWN
    return Finding(classify(candidate_columns[:2], KEY[:2]), classify(candidate_columns, KEY))
