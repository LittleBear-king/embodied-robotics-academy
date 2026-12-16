"""Immutable mock revision records for a static classroom paper catalog."""
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import product
import json


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def digest(value):
    text = json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    return sha256(text.encode("ascii")).hexdigest()


def canonical(rows):
    result = tuple(sorted(rows))
    if len({k for k,v in result}) != len(result):
        raise ValueError("duplicate paper key")
    return result


@dataclass(frozen=True)
class Edit:
    parent: str
    key: str
    old: int
    new: int


@dataclass(frozen=True)
class Leaf:
    pages: tuple
    edit: Edit | None

    @property
    def content_id(self):
        return digest(("paper-v1",self.pages))

    @property
    def version_id(self):
        edge = None if self.edit is None else (
            self.edit.parent,self.edit.key,self.edit.old,self.edit.new)
        return digest(("leaf-v1",self.content_id,edge))


def apply(parent, edit):
    if edit.parent != parent.version_id:
        raise ValueError("wrong paper parent")
    pages = dict(parent.pages)
    if edit.key not in pages or pages[edit.key] != edit.old:
        raise ValueError("wrong old paper value")
    pages[edit.key] = edit.new
    return Leaf(canonical(pages.items()),edit)


def reproduce(root,suffix):
    current = root
    for recorded in suffix:
        current = apply(current,recorded.edit)
        require(current == recorded, "content did not reconstruct from recorded parent")
    return current


def combine(base,left,right):
    if not len(base) == len(left) == len(right):
        raise ValueError("different worksheet keys")
    agreed, conflicts = [], []
    for i,(b,l,r) in enumerate(zip(base,left,right)):
        if l == r:
            agreed.append(l)
        elif l == b:
            agreed.append(r)
        elif r == b:
            agreed.append(l)
        else:
            agreed.append(None)
            conflicts.append((i,b,l,r))
    return tuple(agreed),tuple(conflicts)


def independent(base,left,right,universe):
    constraints = [(i,new) for branch in (left,right)
                   for i,(old,new) in enumerate(zip(base,branch)) if old != new]
    changed = {i for i,v in constraints}
    constraints.extend((i,b) for i,b in enumerate(base) if i not in changed)
    return [candidate for candidate in universe if all(candidate[i] == v for i,v in constraints)]


def main():
    root = Leaf(canonical((("a",1),("b",2),("c",3))),None)
    p = Edit(root.version_id,"a",1,4)
    q = Edit(root.version_id,"b",2,5)
    left,right = apply(root,p),apply(root,q)
    left_first = apply(left,replace(q,parent=left.version_id))
    right_first = apply(right,replace(p,parent=right.version_id))
    require(left_first.pages == right_first.pages == (("a",4),("b",5),("c",3)),
            "same paper content")
    require(left_first.content_id == right_first.content_id and
            left_first.version_id != right_first.version_id, "distinct lineage")
    require(reproduce(root,(left,left_first)) == left_first and
            reproduce(root,(right,right_first)) == right_first, "both histories")
    undo = apply(left,Edit(left.version_id,"a",4,1))
    require(undo.pages == root.pages and undo.version_id != root.version_id, "recorded undo")
    require(canonical(reversed(root.pages)) == root.pages, "normal form")
    for parent, invalid in ((left,q),(left,p),(root,replace(q,old=3))):
        try:
            apply(parent,invalid)
        except ValueError:
            continue
        raise RuntimeError("accepted inconsistent worksheet change")
    try:
        canonical((("a",1),("a",2)))
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted duplicate page identity")
    require(combine((1,2,3),(4,2,9),(7,5,9)) ==
            ((None,5,9),((0,1,4,7),)), "partial settled values")
    possibilities = tuple(product(range(3),repeat=2))
    trials = 0
    for base,l,r in product(possibilities,repeat=3):
        accepted, conflicts = combine(base,l,r)
        exhaustive = independent(base,l,r,possibilities)
        require(exhaustive == ([] if conflicts else [accepted]), "three-way witness")
        trials += 1
    print("PAPER contents=4,5,3 equal_content=true distinct_history=true undo_returns_content=true")
    print(f"PASS exhaustive_three_way={trials} independent_routes=2")


if __name__ == "__main__":
    main()
