"""Offline preflight over simulated local capability evidence."""
EXPECTED = {"clock": ("hz", 1000000), "calibration": ("schema", 3),
            "feedback": ("period_us_max", 500), "parameter_store": ("schema", 2)}
def preflight(records):
    result = {}
    for name,(field, required) in EXPECTED.items():
        row=records.get(name)
        if row is None:
            result[name]="MISSING"
        elif row.get("state") != "ready":
            result[name]="NOT_READY"
        elif row.get("source") != "station_observation":
            result[name]="UNVERIFIED"
        elif type(row.get(field)) is not int or row[field] <= 0:
            result[name]="INVALID"
        elif ((row[field] > required) if field.endswith("_max") else (row[field] != required)):
            result[name]="MISMATCH"
        else:
            result[name]="OK"
    return result
if __name__=="__main__":
    import copy
    good={name:{"state":"ready","source":"station_observation",field:value}
          for name,(field,value) in EXPECTED.items()}
    faults=[
        ("clock",None,"MISSING"),
        ("clock",{"hz":999999},"MISMATCH"),
        ("calibration",{"schema":True},"INVALID"),
        ("calibration",{"schema":2},"MISMATCH"),
        ("feedback",{"period_us_max":501},"MISMATCH"),
        ("feedback",{"period_us_max":0},"INVALID"),
        ("feedback",{"state":"opening"},"NOT_READY"),
        ("parameter_store",{"source":"directory_listing"},"UNVERIFIED"),
        ("feedback",{"period_us_max":499},"OK"),
    ]
    assert set(preflight(good).values())=={"OK"}
    for name, changes, want in faults:
        records=copy.deepcopy(good)
        if changes is None: del records[name]
        else: records[name].update(changes)
        baseline=copy.deepcopy(records)
        got=preflight(records)
        assert got[name]==want and records==baseline
        assert all(v=="OK" for k,v in got.items() if k!=name)
        print(name,want)
