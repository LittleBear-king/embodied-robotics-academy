"""Read-only replay of a synthetic coursework archive."""
FLOW = {
    None: {"received"},
    "received": {"assembled", "scrapped"},
    "assembled": {"tested_good", "tested_bad"},
    "tested_bad": {"reworked", "scrapped", "quarantined"},
    "reworked": {"retested_good", "quarantined"},
    "tested_good": {"shipped"},
    "retested_good": {"shipped"},
    "shipped": {"returned"},
    "returned": {"quarantined"},
}
ARCHIVE = (
    ("U1", 1, "received", "L1"), ("U1", 2, "assembled", "L1"),
    ("U1", 3, "tested_good", "L1"), ("U1", 4, "shipped", "L1"),
    ("U2", 1, "received", "L1"), ("U2", 2, "assembled", "L1"),
    ("U2", 3, "tested_bad", "L1"), ("U2", 4, "reworked", "L1"),
    ("U2", 5, "retested_good", "L1"), ("U2", 6, "shipped", "L1"),
    ("U2", 7, "returned", "L1"), ("U2", 8, "quarantined", "L1"),
    ("U3", 1, "received", "L2"), ("U3", 2, "scrapped", "L2"),
)

def replay(rows, declared_ids):
    seen, errors = {}, []
    expected = set(declared_ids)
    for ident, ordinal, event, lot in rows:
        if ident not in expected:
            errors.append((ident, "outside_manifest"))
            continue
        prior, prior_ord, prior_lot = seen.get(ident, (None, 0, lot))
        if type(ordinal) is not int or ordinal != prior_ord + 1:
            errors.append((ident, "order_gap_or_duplicate"))
            continue
        if not lot or lot != prior_lot:
            errors.append((ident, "lot_changed_or_missing"))
            continue
        if event not in FLOW.get(prior, set()):
            errors.append((ident, "unproved_transition"))
            continue
        seen[ident] = (event, ordinal, lot)
    for ident in sorted(expected - seen.keys()):
        errors.append((ident, "manifest_unit_missing"))
    current = {ident:v[0] for ident,v in seen.items()}
    return {"current":current,"errors":errors,"offline_candidate":not errors,
            "real_ship_authorized":False,"real_system_changed":False}

def main():
    ids = ("U1", "U2", "U3")
    r = replay(ARCHIVE, ids)
    assert r["offline_candidate"] and r["current"] == {"U1":"shipped", "U2":"quarantined", "U3":"scrapped"}
    assert not r["real_ship_authorized"] and not r["real_system_changed"]
    print("PASS 3 received = 1 currently shipped + 1 quarantined + 1 scrapped")
    bad = ARCHIVE[:2] + (("U1",3,"shipped","L1"),) + ARCHIVE[3:]
    assert ("U1","unproved_transition") in replay(bad,ids)["errors"]
    print("PASS skipped required test rejected even with same intended terminal state")
    bad = ARCHIVE[:5] + (("U2",2,"assembled","L2"),) + ARCHIVE[6:]
    assert ("U2","lot_changed_or_missing") in replay(bad,ids)["errors"]
    print("PASS lot identity mismatch")
    bad = ARCHIVE[:4] + (ARCHIVE[3],) + ARCHIVE[4:]
    assert ("U1","order_gap_or_duplicate") in replay(bad,ids)["errors"]
    print("PASS duplicate ordinal cannot count an extra shipment")
    assert ("U4","manifest_unit_missing") in replay(ARCHIVE,ids+("U4",))["errors"]
    assert ("U3","outside_manifest") in replay(ARCHIVE,ids[:2])["errors"]
    print("PASS manifest absence and outside manifest distinguishable")
    good = sum(event=="tested_good" for _,_,event,_ in ARCHIVE)
    first = sum(event in ("tested_good","tested_bad") for _,_,event,_ in ARCHIVE)
    shipped = sum(event=="shipped" for _,_,event,_ in ARCHIVE)
    assert (good,first,shipped)==(1,2,2) and sum(v=="shipped" for v in r["current"].values())==1
    print("PASS 1/2 first-pass, 2 historic shipped, 1 still shipped")

if __name__=="__main__":
    main()
