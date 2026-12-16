from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Sheet:
    number: str
    revision: int
    stage: str
    color: str
    accent: str | None = None


COLORS = {"blue", "yellow"}
VIEWS = {"sender", "transfer", "reader"}


def valid(sheet):
    return (bool(sheet.number) and sheet.revision in (1, 2) and sheet.stage == "classroom"
            and sheet.color in COLORS and
            (sheet.accent is None if sheet.revision == 1
             else sheet.accent in (None, "plain", "dotted")))


def read(sheet, reader_revision):
    if reader_revision == 1 and sheet.revision != 1:
        return None
    if reader_revision == 2 and sheet.revision == 1:
        return sheet.number, sheet.color, "plain"
    if reader_revision == 2 and sheet.revision == 2:
        return sheet.number, sheet.color, sheet.accent or "plain"
    if reader_revision == 1 and sheet.revision == 1:
        return sheet.number, sheet.color, None
    raise ValueError("unknown reader revision")


def audit(views, reader_revision, said=None):
    if not set(views) <= VIEWS:
        raise ValueError("unrecognized observation position")
    if "sender" not in views:
        return "source-unknown"
    src = views["sender"]
    if not valid(src):
        return "sender-boundary-invalid"
    if "transfer" not in views or "reader" not in views:
        return "handoff-unlocalized"
    if views["transfer"] != src:
        return "sender-to-transfer-disagreement"
    if views["reader"] != views["transfer"]:
        return "transfer-to-reader-disagreement"
    expected = read(views["reader"], reader_revision)
    if expected is None:
        return "reader-must-decline-version" if said is None else "unexpected-reader-acceptance"
    if said is None:
        return "reader-result-unobserved"
    if said != expected:
        return "reader-output-disagreement"
    return "paper-contract-demonstrated"


def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")


def run():
    v1 = Sheet("Card-A",1,"classroom","blue")
    v2 = Sheet("Card-B",2,"classroom","yellow","dotted")
    exact = dict.fromkeys(VIEWS,v1)
    check("old writer with new reader", audit(exact,2,("Card-A","blue","plain")), "paper-contract-demonstrated")
    check("old writer with old reader", audit(exact,1,("Card-A","blue",None)), "paper-contract-demonstrated")
    check("new writer with new reader", audit(dict.fromkeys(VIEWS,v2),2,("Card-B","yellow","dotted")),
          "paper-contract-demonstrated")
    check("decline is a valid specified result", audit(dict.fromkeys(VIEWS,v2),1),
          "reader-must-decline-version")
    check("unsupported version cannot silently pass", audit(dict.fromkeys(VIEWS,v2),1,("Card-B","yellow",None)),
          "unexpected-reader-acceptance")
    check("source gate",audit({"sender":replace(v1,color="orange")},1),"sender-boundary-invalid")
    check("missing snapshot does not localize",audit({"sender":v1,"reader":replace(v1,color="yellow")},1),
          "handoff-unlocalized")
    check("first disagreement", audit(dict(exact,transfer=replace(v1,color="yellow")),1),
          "sender-to-transfer-disagreement")
    check("second disagreement",audit(dict(exact,reader=replace(v1,color="yellow")),1),
          "transfer-to-reader-disagreement")
    check("interpretation rather than transit",audit(exact,2,("Card-A","yellow","plain")),
          "reader-output-disagreement")
    check("negative not inferred from no result",audit(exact,2),"reader-result-unobserved")
    check("source cannot be manufactured",audit({"reader": v1},1),"source-unknown")
    check("snapshot mapping reordered",audit(dict(reversed(list(exact.items()))),2,("Card-A","blue","plain")),
          "paper-contract-demonstrated")

if __name__ == "__main__":
    run()
