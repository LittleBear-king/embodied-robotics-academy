"""Synthetic code-switch mapping only. The opaque codes are not IPA or recognition results."""
from dataclasses import dataclass, replace

PHONES = {
    ("cmn", "toy-v1"): {"P": "seal", "U": "round", "C": "tooth_lip"},
    ("en", "toy-v1"): {"B": "seal", "U": "open", "F": "tooth_lip"},
    ("cmn", "toy-v2"): {"P": "seal", "U": "open", "R": "round", "C": "tooth_lip"},
}


@dataclass(frozen=True)
class Event:
    start_ms: int
    stop_ms: int
    language: str
    symbol_set: str
    kind: str
    token: str | None
    source_id: str


def resolve(e):
    if not e.source_id or type(e.start_ms) is not int or type(e.stop_ms) is not int or (
            not 0 <= e.start_ms < e.stop_ms):
        raise ValueError("bad event identity/span")
    if e.kind == "phone":
        if not isinstance(e.token, str) or not e.token:
            raise ValueError("phone event lacks a symbol")
    elif e.kind in ("unknown_word", "marked_silence"):
        if e.token is not None:
            raise ValueError("non-phone event claims a symbol")
    else:
        raise ValueError("unknown input kind")
    if e.language not in {k[0] for k in PHONES}:
        return "language_untrusted", None
    domain = PHONES.get((e.language, e.symbol_set))
    if domain is None:
        return "symbol_set_unsupported", None
    if e.kind == "unknown_word":
        return "unknown_word", "neutral"
    if e.kind == "marked_silence":
        return "marked_silence", "neutral"
    target = domain.get(e.token)
    return ("mapped", target) if target is not None else ("unknown_phone", "neutral")


def replay(events):
    rows = sorted(events, key=lambda e: e.start_ms)
    if len({e.source_id for e in rows}) != len(rows):
        raise ValueError("duplicate source event")
    previous_stop = 0
    out = []
    for e in rows:
        reason, target = resolve(e)
        if e.start_ms < previous_stop:
            raise ValueError("overlap")
        out.append((e, reason, target))
        previous_stop = e.stop_ms
    return tuple(out)


FIXTURE = (
    Event(0, 20, "cmn", "toy-v1", "phone", "P", "A"),
    Event(20, 45, "cmn", "toy-v1", "phone", "U", "B"),
    Event(45, 65, "en", "toy-v1", "phone", "B", "C"),
    Event(65, 90, "en", "toy-v1", "phone", "U", "D"),
    Event(90, 125, "en", "toy-v1", "unknown_word", None, "E"),
    Event(125, 145, "en", "toy-v1", "phone", "W", "F"),
    Event(145, 155, "en", "toy-v1", "marked_silence", None, "G"),
    Event(155, 175, "cmn", "toy-v9", "phone", "P", "H"),
    Event(175, 190, "und", "toy-v1", "phone", "U", "I"),
    Event(190, 215, "cmn", "toy-v2", "phone", "U", "J"),
    Event(215, 240, "cmn", "toy-v1", "phone", "C", "K"),
    Event(240, 265, "en", "toy-v1", "phone", "F", "L"),
)


def audit():
    rows = replay(FIXTURE)
    assert rows == replay(FIXTURE[::-1])
    assert tuple(r[1:] for r in rows) == (
        ("mapped", "seal"), ("mapped", "round"),
        ("mapped", "seal"), ("mapped", "open"),
        ("unknown_word", "neutral"), ("unknown_phone", "neutral"),
        ("marked_silence", "neutral"), ("symbol_set_unsupported", None),
        ("language_untrusted", None), ("mapped", "open"),
        ("mapped", "tooth_lip"), ("mapped", "tooth_lip"))
    assert resolve(replace(FIXTURE[0], language="en")) == ("unknown_phone", "neutral")
    assert resolve(replace(FIXTURE[1], language="en")) == ("mapped", "open")
    assert resolve(replace(FIXTURE[1], token="u")) == ("unknown_phone", "neutral")
    assert resolve(replace(FIXTURE[1], symbol_set="toy-v2")) == ("mapped", "open")
    for bad in (
        FIXTURE + (replace(FIXTURE[1], source_id="M", start_ms=19),),
        FIXTURE + (replace(FIXTURE[0], start_ms=265, stop_ms=275),),
        (replace(FIXTURE[4], token="U"),),
        (replace(FIXTURE[3], token=""),),
        (replace(FIXTURE[0], stop_ms=0),),
        (replace(FIXTURE[0], kind="guessed"),),
    ):
        try:
            replay(bad)
        except ValueError:
            continue
        raise AssertionError("bad mapping event accepted")
    return rows


if __name__ == "__main__":
    print("SYNTHETIC CODE SWITCH FIXTURE - no audio or recognition")
    print("id\tstart_ms\tstop_ms\tlanguage\tsymbol_set\tkind\ttoken\tresult\tviseme")
    for e, status, v in audit():
        print(e.source_id, e.start_ms, e.stop_ms, e.language, e.symbol_set,
              e.kind, e.token, status, v, sep="\t")
    print("checks passed")
