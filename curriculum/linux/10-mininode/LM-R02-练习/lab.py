from datetime import date, timedelta

rows = [
    (2014, 12, 28, "2014-W52-7"), (2014, 12, 29, "2015-W01-1"),
    (2015, 1, 4, "2015-W01-7"), (2015, 12, 31, "2015-W53-4"),
    (2016, 1, 1, "2015-W53-5"), (2016, 1, 4, "2016-W01-1"),
    (2019, 12, 30, "2020-W01-1"), (2020, 2, 29, "2020-W09-6"),
    (2020, 12, 31, "2020-W53-4"), (2021, 1, 3, "2020-W53-7"),
    (2021, 1, 4, "2021-W01-1"), (2021, 2, 29, "INVALID"),
]
for y,m,d,expected in rows:
    try:
        civil = date(y,m,d)
    except ValueError:
        label = "INVALID"
    else:
        wy,w,wd = civil.isocalendar()
        label = f"{wy:04d}-W{w:02d}-{wd}"
        if date.fromisocalendar(wy,w,wd) != civil:
            raise SystemExit("bad inverse")
    if label != expected:
        raise SystemExit(f"wrong label {y,m,d}: {label}")
    print(f"{y:04d}-{m:02d}-{d:02d}:{label}")
start = date(2000, 1, 1)
for i in range(146097):
    d = start + timedelta(days=i)
    a = d.isocalendar()
    b = d.replace(year=d.year + 400).isocalendar()
    if date.fromisocalendar(*a) != d or (a.year + 400, a.week, a.weekday) != tuple(b):
        raise SystemExit("cycle or inverse failed")
if ("2016" + "-W53-5") == rows[4][-1] or ("2021" + "-W53-7") == rows[9][-1]:
    raise SystemExit("negative not detected")
try:
    date.fromisocalendar(2021, 53, 1)
except ValueError:
    pass
else:
    raise SystemExit("impossible W53 accepted")
print("cycle:146097;negative:civil-year-label,invalid-W53")
