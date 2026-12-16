from fractions import Fraction as F
from itertools import product

IDS = ("C1","C2","C3","C4","C5","C6","R1","R2")
TRUTH = dict(zip(IDS,(0,1,0,1,0,1,0,1)))
GROUPS = {"common": IDS[:6], "rare": IDS[6:]}
TEACH = dict(zip(IDS,(0,4,1,3,0,1,3,3)))
STUDENTS = {"copy": dict(TEACH), "fix": dict(TEACH,R1=1),
            "sharp": {k:4*int(v>=2) for k,v in TEACH.items()}}


def need(test, label):
    if not test:
        raise ValueError(label)


def audit(student, group):
    need(set(student) == set(TRUTH), "ID mismatch")
    need(all(type(p) is int and 0 <= p <= 4 for p in student.values()), "score range")
    agree = good = soft = square = reference = 0
    counts = [0,0,0,0]
    for key in group:
        p, q, y = student[key], TEACH[key], TRUTH[key]
        s, t = int(p>=2), int(q>=2)
        agree += s==t
        good += s==y
        soft += abs(p-q)
        square += (p-4*y)**2
        reference += y*(4-p)**2+(1-y)*p*p
        counts[2*int(t==y)+int(s==y)] += 1
    need(square == reference and good == counts[1]+counts[3]
         and agree == counts[0]+counts[3], "decomposition")
    n = len(group)
    return F(agree,n),F(good,n),F(soft,4*n),F(square,16*n)


def main():
    expected = {
      "copy": ((1,F(5,6),0,F(11,96)),(1,F(1,2),0,F(5,16))),
      "fix": ((1,F(5,6),0,F(11,96)),(F(1,2),1,F(1,4),F(1,16))),
      "sharp": ((1,F(5,6),F(1,8),F(1,6)),(1,F(1,2),F(1,4),F(1,2))),
    }
    for name, student in STUDENTS.items():
        rows = tuple(audit(student,g) for g in GROUPS.values())
        need(rows == expected[name], "hand rows")
        for group,row in zip(GROUPS,rows):
            print(name,group,*(str(x) for x in row))
        avg = audit(student,IDS)
        need(all(v == (6*a+2*b)/8 for v,a,b in zip(avg,*rows)), "weighted")
    for scores in product(range(5), repeat=3):
        row = dict(TEACH)
        row.update(zip(IDS[:3],scores))
        need(audit(row,IDS) == audit(dict(reversed(tuple(row.items()))), IDS), "named join")
    for obj, label in (({k:v for k,v in TEACH.items() if k!="R1"},"ID mismatch"),
                       (dict(TEACH,R1=5),"score range")):
        try:
            audit(obj,IDS)
        except ValueError as exc:
            need(str(exc) == label, "wrong reason")
        else:
            raise ValueError("bad input accepted")
    need(audit(dict(TEACH,R1=2), GROUPS["rare"])[1] == F(1,2), "tie rule")
    print("125 named joins; 6 hand rows; 3 controls")


if __name__ == "__main__":
    main()
