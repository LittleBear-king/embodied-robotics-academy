"""Paper replay only: no device, configuration, threads, I/O or driver."""

def run(calls):
    ledger, answers = {}, []
    published = 0
    for path, slot, contract, ready in calls:
        key = path, slot
        if key in ledger:
            answers.append("replayed" if ledger[key] == contract else "conflict")
        elif ready is True:
            ledger[key] = contract
            answers.append("established")
            published += 1
        else:
            answers.append("not-ready")
    return tuple(answers), tuple((*key, value) for key, value in sorted(ledger.items())), published
