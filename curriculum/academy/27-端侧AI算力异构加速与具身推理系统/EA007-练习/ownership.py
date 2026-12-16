"""Paper snapshots and a copy ledger; no devices, buffers, runtime or network."""
from dataclasses import dataclass

SITES = {"P", "Q"}


@dataclass(frozen=True)
class Ticket:
    number: int
    written_version: int
    source: str
    target: str
    value: str


class Ledger:
    def __init__(self, owner, value):
        check(owner in SITES, "unknown site")
        self.owner = owner
        self.current = 0
        self.copies = {owner: (0, value)}
        self.pending = {}
        self.completed = set()
        self.serial = 0
        self.accounted = 0

    def request(self, source, target):
        check(source in SITES and target in SITES and source != target, "invalid sites")
        check(source in self.copies and self.copies[source][0] == self.current, "stale source")
        version, value = self.copies[source]
        self.serial += 1
        ticket = Ticket(self.serial, version, source, target, value)
        self.pending[ticket.number] = ticket
        return ticket

    def complete(self, ticket):
        if ticket.number in self.completed:
            raise ValueError("duplicate completion")
        check(self.pending.get(ticket.number) == ticket, "foreign ticket")
        self.pending.pop(ticket.number)
        self.completed.add(ticket.number)
        self.accounted += 1
        old = self.copies.get(ticket.target)
        if old is None or old[0] <= ticket.written_version:
            self.copies[ticket.target] = (ticket.written_version, ticket.value)

    def write(self, site, value):
        check(site == self.owner, "not the owner")
        check(self.copies[site][0] == self.current, "stale writer")
        self.current += 1
        self.copies[site] = (self.current, value)

    def change_owner(self, site):
        check(site in self.copies and self.copies[site][0] == self.current, "stale successor")
        self.owner = site

    def read(self, site):
        check(site in self.copies and self.copies[site][0] == self.current, "stale or absent")
        return self.copies[site]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def rejected(callback, reason):
    try:
        callback()
    except ValueError as error:
        check(str(error) == reason, "wrong rejection")
    else:
        raise RuntimeError("missing rejection")


def main():
    data = Ledger("P", "paper-a")
    old = data.request("P", "Q")
    rejected(lambda: data.read("Q"), "stale or absent")
    data.write("P", "paper-b")
    new = data.request("P", "Q")
    data.complete(new)
    data.complete(old)
    check(data.read("Q") == (1, "paper-b"), "older completion did not overwrite")
    check(data.owner == "P" and data.accounted == 2, "copy is not ownership")
    rejected(lambda: data.complete(new), "duplicate completion")
    rejected(lambda: data.write("Q", "forbidden"), "not the owner")
    data.change_owner("Q")
    data.write("Q", "paper-c")
    rejected(lambda: data.read("P"), "stale or absent")
    rejected(lambda: data.change_owner("P"), "stale successor")
    rejected(lambda: data.request("P", "Q"), "stale source")
    back = data.request("Q", "P")
    data.complete(back)
    check(data.read("P") == (2, "paper-c") and data.owner == "Q", "final witness")
    check(data.accounted == 3, "three symbolic copy completions")
    print("pending is not readable; out-of-order older completion does not overwrite")
    print("copy does not transfer authority; explicit transfer and write invalidate old read")
    print("duplicate, non-owner, stale read/source/owner cases rejected; 3 copy completions")
    print("paper records only; no hardware, model runtime, actual traffic or network")


if __name__ == "__main__":
    main()
