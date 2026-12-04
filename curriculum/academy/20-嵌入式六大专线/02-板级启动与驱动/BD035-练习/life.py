"""Synthetic staged ownership only. No device or operating system actions."""
NAMES = "ABC"


def audit(run, cards):
    active = []
    valid, withdrawing = True, False
    for scope, name, sign, done in cards:
        if scope != run:
            continue
        if name not in NAMES or len(name) != 1 or sign not in ("+", "-"):
            raise ValueError("invalid classroom event")
        if done is not True:
            continue
        if sign == "-":
            withdrawing = True
            if active and active[-1] == name:
                active.pop()
            else:
                valid = False
        elif not withdrawing and len(active) < len(NAMES) and NAMES[len(active)] == name:
            active.append(name)
        else:
            valid = False
    return valid, tuple(active)
