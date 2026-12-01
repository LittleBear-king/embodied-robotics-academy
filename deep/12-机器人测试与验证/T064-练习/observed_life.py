"""Synthetic unit-ledger exercise only; no real failure/lifetime tests."""
from dataclasses import dataclass
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Record:
    unit: str
    attempt: int
    until: int
    status: str


BASE=(Record("A",1,2,"event"),Record("B",1,3,"lost"),Record("C",1,4,"event"),
      Record("D",1,4,"end"),Record("E",1,5,"end"),Record("A",2,5,"end"))


def first_only(rows):
    if (len({(r.unit,r.attempt) for r in rows})!=len(rows)
        or any(type(r.until) is not int or r.until<0 or type(r.attempt) is not int or r.attempt<1
               or r.status not in ("event","lost","end","policy stop") for r in rows)):
        raise ValueError("invalid synthetic ledger")
    first=tuple(r for r in rows if r.attempt==1)
    if not first or {r.unit for r in rows}!={r.unit for r in first}:
        raise ValueError("missing first history")
    return first


def product_limit(rows):
    data=first_only(rows)
    survival=Q(1)
    result=[]
    for t in sorted({r.until for r in data}):
        risk=sum(r.until>=t for r in data)
        events=sum(r.until==t and r.status=="event" for r in data)
        non_events=sum(r.until==t and r.status!="event" for r in data)
        survival*=Q(risk-events,risk)
        result.append((t,risk,events,non_events,survival))
    return tuple(result)


def fixed_cutoff_bounds(rows, deadline):
    first=first_only(rows)
    n=len(first)
    event=sum(r.until<=deadline and r.status=="event" for r in first)
    unknown=sum(r.until<deadline and r.status!="event" for r in first)
    # A non-event row means known event-free through its recorded time.
    return n,event,unknown,(Q(event,n),Q(event+unknown,n))


class Checks(unittest.TestCase):
    def test_hand_table(self):
        self.assertEqual(product_limit(BASE),(
            (2,5,1,0,Q(4,5)),(3,4,0,1,Q(4,5)),(4,3,1,1,Q(8,15)),(5,1,0,1,Q(8,15))))

    def test_fixed_bounds_not_survival_estimate(self):
        self.assertEqual(fixed_cutoff_bounds(BASE,4),(5,2,1,(Q(2,5),Q(3,5))))
        self.assertEqual(fixed_cutoff_bounds(BASE,5),(5,2,2,(Q(2,5),Q(4,5))))

    def test_retries_and_order(self):
        self.assertEqual(product_limit(BASE),product_limit(BASE[:-1]))
        self.assertEqual(product_limit(BASE),product_limit(BASE[::-1]))
        with self.assertRaises(ValueError): product_limit(BASE+(BASE[0],))

    def test_final_event_differs_from_open_end(self):
        event=BASE[:4]+(Record("E",1,5,"event"),)+BASE[5:]
        self.assertEqual(product_limit(event)[:-1],product_limit(BASE)[:-1])
        self.assertEqual(product_limit(event)[-1],(5,1,1,0,0))
        self.assertEqual(product_limit(BASE)[-1][-1],Q(8,15))

    def test_risk_conservation_uses_tied_outcomes(self):
        table=product_limit(BASE)
        for a,b in zip(table,table[1:]):
            self.assertEqual(a[1]-a[2]-a[3],b[1])

    def test_stop_and_lost_stay_visible(self):
        other=BASE[:1]+(Record("B",1,3,"policy stop"),)+BASE[2:]
        self.assertEqual(product_limit(BASE),product_limit(other))
        self.assertNotEqual(first_only(BASE),first_only(other))
        with self.assertRaises(ValueError): product_limit(BASE[1:])

if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("first attempts",first_only(BASE))
        for line in product_limit(BASE): print(line)
        print("deadline 4",fixed_cutoff_bounds(BASE,4))
        print("Paper product-limit only; unknown stopping law is not proven independent.")
    else:
        sys.exit("use --test or no argument")
