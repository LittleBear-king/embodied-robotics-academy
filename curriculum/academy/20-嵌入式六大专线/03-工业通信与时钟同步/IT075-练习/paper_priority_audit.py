from itertools import combinations, product

# Evidence vocabulary for a fictional gallery display; never an output command.
LIMIT_ROLE = "service_record"
OTHER_ROLE = "paper_observer"
VALID = {
    "limit": LIMIT_ROLE, "alarm": OTHER_ROLE, "effect": OTHER_ROLE,
    "clear": OTHER_ROLE, "review": OTHER_ROLE, "new_task": OTHER_ROLE,
}
TX = {
    "ALARM_RECORDED": {"effect": "EFFECT_RECORD_SEEN"},
    "EFFECT_RECORD_SEEN": {"clear": "CLEAR_RECORD_SEEN"},
    "CLEAR_RECORD_SEEN": {"review": "REVIEW_ONLY"},
    "REVIEW_ONLY": {"new_task": "NEW_TASK_RECORD_SEEN"},
}


def audit(rows, era=7):
    state = "BASELINE"
    history = []
    for generation, source, kind in rows:
        if generation != era or VALID.get(kind) != source:
            history.append((state, "OUT_OF_SCOPE"))
            continue
        if kind == "alarm":
            state = "ALARM_RECORDED"
            tag = "ALARM_EVIDENCE"
        elif kind == "limit":
            tag = "SERVICE_ONLY" if state == "BASELINE" else "DOES_NOT_CLEAR"
        elif kind not in TX.get(state, {}):
            tag = "NO_PROOF_OF_ORDER"
        else:
            state = TX[state][kind]
            tag = "WITNESSED"
        history.append((state, tag))
    return state, tuple(history)


def main():
    def row(kind, era=7, source=OTHER_ROLE):
        return era,source,kind
    def q(*kinds):
        return audit([row(k,source=VALID[k]) for k in kinds])
    chain = ("alarm","effect","clear","review","new_task")
    cases = [
        (q(), "BASELINE"),
        (q("limit"), "BASELINE"),
        (q("alarm"), "ALARM_RECORDED"),
        (q("alarm","limit"), "ALARM_RECORDED"),
        (q("alarm","clear","review","new_task"), "ALARM_RECORDED"),
        (q("effect","alarm"), "ALARM_RECORDED"),
        (q("alarm","effect"), "EFFECT_RECORD_SEEN"),
        (q("alarm","effect","review","new_task"), "EFFECT_RECORD_SEEN"),
        (q("alarm","effect","clear"), "CLEAR_RECORD_SEEN"),
        (q("alarm","effect","clear","new_task"), "CLEAR_RECORD_SEEN"),
        (q(*chain[:-1]), "REVIEW_ONLY"),
        (q(*chain[:-1],"limit"), "REVIEW_ONLY"),
        (q(*chain), "NEW_TASK_RECORD_SEEN"),
        (q(*chain,"alarm"), "ALARM_RECORDED"),
        (q("alarm","effect","alarm","clear"), "ALARM_RECORDED"),
        (audit([row("alarm",6)]), "BASELINE"),
        (audit([row("alarm",source=LIMIT_ROLE)]), "BASELINE"),
        (audit([row("alarm"),row("effect",6)]), "ALARM_RECORDED"),
        (audit([row("alarm"),row("effect",source=LIMIT_ROLE)]), "ALARM_RECORDED"),
    ]
    for i,((got,_),want) in enumerate(cases,1):
        if got!=want:
            raise AssertionError((i,got,want))
    if q("alarm","limit")[1][-1]!=("ALARM_RECORDED","DOES_NOT_CLEAR"):
        raise AssertionError("limit does not clear")
    if q("limit")[1][-1]!=("BASELINE","SERVICE_ONLY"):
        raise AssertionError("limit is service evidence")
    if q("clear","alarm")[1][0]!=("BASELINE","NO_PROOF_OF_ORDER"):
        raise AssertionError("clear cannot predate")

    marks = ("BASELINE","ALARM_RECORDED","EFFECT_RECORD_SEEN",
             "CLEAR_RECORD_SEEN","REVIEW_ONLY","NEW_TASK_RECORD_SEEN")
    order = ("effect","clear","review","new_task")
    alphabet = chain+("limit","old_effect")
    grid = 0
    for n in range(7):
        for seq in product(alphabet,repeat=n):
            ref = []
            for end in range(1,n+1):
                prefix=seq[:end]
                latest=max((j for j,k in enumerate(prefix) if k=="alarm"),default=-1)
                if latest<0:
                    ref.append(marks[0])
                    continue
                new=prefix[latest+1:]
                length=max(k for k in range(5) if any(
                    tuple(new[j] for j in offsets)==order[:k]
                    for offsets in combinations(range(len(new)),k)))
                ref.append(marks[length+1])
            rows=[row("effect",6) if k=="old_effect" else row(k,source=VALID[k]) for k in seq]
            current,history=audit(rows)
            if current!=(ref[-1] if ref else marks[0]) or [x[0] for x in history]!=ref:
                raise AssertionError((seq,current,history,ref))
            grid+=1
    print("SYNTHETIC ONLY: review labels for a paper display; no device, clock, or network")
    print(f"PASS: {len(cases)+3} fixed cases; {grid} independent prefix histories")


if __name__ == "__main__":
    main()
