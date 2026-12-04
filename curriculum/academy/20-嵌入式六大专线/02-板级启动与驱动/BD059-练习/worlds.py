"""Symbolic recovery classifications only: no actual storage or changes."""
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Observation:
    key: str
    fragments: tuple[str, ...]
    published: bool | None
    old_valid: bool

    def __post_init__(self):
        if (not self.key or any(label not in {"O", "N", "?"} for label in self.fragments)
                or (self.published is not None and type(self.published) is not bool)
                or type(self.old_valid) is not bool):
            raise ValueError("invalid symbolic evidence")


def possible(key, width, seen, ordered):
    if (not key or type(width) is not int or width <= 0
            or type(ordered) is not bool):
        raise ValueError("invalid symbolic contract")
    if seen.key != key:
        return None
    if len(seen.fragments) != width:
        raise ValueError("wrong fragment count")
    symbols = [("O", "N") if label == "?" else (label,) for label in seen.fragments]
    flags = (False, True) if seen.published is None else (seen.published,)
    accepted = set()
    for vector, published in product(product(*symbols), flags):
        all_new = all(label == "N" for label in vector)
        if published and ordered and not all_new:
            continue
        if published:
            accepted.add("new" if all_new else "unresolved")
        else:
            accepted.add("old" if seen.old_valid else "unresolved")
    return frozenset(accepted)
