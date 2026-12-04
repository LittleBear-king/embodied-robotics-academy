"""Stateless classroom classifier: integer cards only, no I/O."""


def conclude(run, cards):
    primary, backup = [], []
    for stamp, role, tick in cards:
        if stamp != run:
            continue
        if type(tick) is not int or tick < 0 or role not in ("primary", "backup"):
            raise ValueError("invalid classroom card")
        if role == "primary" and tick <= 4:
            primary.append(tick)
        if role == "backup" and 4 < tick <= 7:
            backup.append(tick)
    if primary:
        return "primary", min(primary)
    if backup:
        return "limited", min(backup)
    return "unproven", 7
