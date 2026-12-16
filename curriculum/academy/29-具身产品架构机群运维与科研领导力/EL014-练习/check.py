from dataclasses import dataclass, field

SHELF = {"tray-a","tray-b"}
TERMINAL = {"completed","incomplete","withdrawn"}
LEGAL = {
    "arrive": {"waiting":"checked"},
    "finish": {"checked":"completed"},
    "reject": {"waiting":"incomplete","checked":"incomplete"},
    "withdraw": {"waiting":"withdrawn","checked":"withdrawn"},
}


@dataclass
class Docket:
    trays: dict = field(default_factory=lambda: dict.fromkeys(SHELF,"unseen"))
    cards: dict = field(default_factory=dict)

    def read_tray(self, tray, observation):
        if tray not in self.trays or observation not in ("clear","occupied","unreadable"):
            raise ValueError("invalid tray observation")
        self.trays[tray] = observation

    def open_paper_attempt(self, card, attempt, tray):
        if not card or attempt < 1 or tray not in self.trays or (card,attempt) in self.cards:
            raise ValueError("invalid or duplicate attempt")
        self.cards[card,attempt] = (tray,"waiting")

    def record(self, card, attempt, tray, kind):
        if (card,attempt) not in self.cards:
            raise ValueError("unknown attempt")
        bound,state = self.cards[card,attempt]
        if tray != bound:
            raise ValueError("witness belongs to another tray")
        if state in TERMINAL or state not in LEGAL.get(kind,{}):
            raise ValueError("event not allowed from this paper state")
        self.cards[card,attempt]=(bound,LEGAL[kind][state])

    def view(self, card, attempt):
        link = self.cards.get((card,attempt))
        if link is None:
            return None,"unknown-attempt"
        tray,state = link
        return self.trays[tray],state


def check(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")


def reject(label,fn,want):
    try:
        fn()
    except ValueError as exc:
        check(label,str(exc),want)
    else:
        raise AssertionError(f"{label}: unexpected acceptance")


def run():
    p=Docket()
    p.open_paper_attempt("card-x",1,"tray-a")
    check("task known but tray unseen",p.view("card-x",1),("unseen","waiting"))
    p.read_tray("tray-a","clear")
    check("clear tray does not imply completed task",p.view("card-x",1),("clear","waiting"))
    reject("cannot skip evidence step",lambda:p.record("card-x",1,"tray-a","finish"),
           "event not allowed from this paper state")
    reject("wrong tray witness",lambda:p.record("card-x",1,"tray-b","arrive"),
           "witness belongs to another tray")
    p.record("card-x",1,"tray-a","arrive")
    p.read_tray("tray-a","occupied")
    check("occupied and checked are distinct displays",p.view("card-x",1),("occupied","checked"))
    p.record("card-x",1,"tray-a","finish")
    p.open_paper_attempt("card-y",1,"tray-a")
    check("occupied can coexist with older completed",p.view("card-x",1),("occupied","completed"))
    check("occupied does not imply other card checked",p.view("card-y",1),("occupied","waiting"))
    p.read_tray("tray-a","unreadable")
    check("new unreadable does not rewrite old completion",p.view("card-x",1),("unreadable","completed"))
    p.record("card-y",1,"tray-a","reject")
    p.open_paper_attempt("card-y",2,"tray-b")
    check("new attempt does not inherit previous",p.view("card-y",2),("unseen","waiting"))
    check("old attempt remains incomplete",p.view("card-y",1),("unreadable","incomplete"))
    reject("late evidence cannot mutate terminal attempt",lambda:p.record("card-y",1,"tray-a","finish"),
           "event not allowed from this paper state")
    check("unknown attempt differs from waiting",p.view("card-y",3),(None,"unknown-attempt"))

if __name__ == "__main__":
    run()
