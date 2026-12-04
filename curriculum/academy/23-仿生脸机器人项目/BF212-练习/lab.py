"""BF212: toy phrase lexicon and source-bound manual readings; no speech output."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re

LEXICON_VERSION = "bf212-v1"
AUTO = {
    "重新": ("chong2", "xin1"),
    "重量": ("zhong4", "liang4"),
    "银行": ("yin2", "hang2"),
    "行走": ("xing2", "zou3"),
    "行长": ("hang2", "zhang3"),
    "银行家": ("yin2", "hang2", "jia1"),
    "你好": ("ni3", "hao3"),
}
AMBIGUOUS = {
    "重": ("chong2", "zhong4"),
    "行": ("hang2", "xing2"),
    "长": ("chang2", "zhang3"),
}
SYLLABLE = re.compile(r"[a-z]+[1-5]")


def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Override:
    doc_id: str
    version: str
    sha: str
    start: int
    stop: int
    expect: str
    lexical: tuple
    receipt: str


def annotate(doc_id, version, text, overrides=()):
    for o in overrides:
        if (o.doc_id, o.version, o.sha) != (doc_id, version, fingerprint(text)):
            raise ValueError("stale or wrong source")
        if (type(o.start) is not int or type(o.stop) is not int or
                not 0 <= o.start < o.stop <= len(text) or text[o.start:o.stop] != o.expect or
                not o.receipt):
            raise ValueError("invalid override span or provenance")
        if (len(o.lexical) != len(o.expect) or
                any(not isinstance(p, str) or not SYLLABLE.fullmatch(p) for p in o.lexical)):
            raise ValueError("invalid lexical format")
    ordered = sorted(overrides, key=lambda r: r.start)
    if any(a.stop > b.start for a, b in zip(ordered, ordered[1:])):
        raise ValueError("overlapping overrides")
    rows, i, cursor = [], 0, 0

    def emit(stop, status, lexical=(), receipt=None):
        nonlocal i
        source = text[i:stop]
        rows.append({"span": [i, stop], "source": source, "status": status,
                     "lexical": lexical, "candidates": AMBIGUOUS.get(source, ()) if status == "needs_review" else (),
                     "source_of_decision": receipt})
        i = stop

    while i < len(text):
        manual = ordered[cursor] if cursor < len(ordered) else None
        if manual is not None and i == manual.start:
            emit(manual.stop, "editor_override", manual.lexical, manual.receipt)
            cursor += 1
            continue
        cap = manual.start if manual is not None else len(text)
        matches = [word for word in AUTO if text.startswith(word, i, cap)]
        if matches:
            word = max(matches, key=len)
            emit(i + len(word), "lexicon", AUTO[word], LEXICON_VERSION)
        elif text[i] in AMBIGUOUS:
            emit(i + 1, "needs_review")
        else:
            emit(i + 1, "outside_toy_lexicon")
    return {"document": doc_id, "version": version, "text": text,
            "sha256": fingerprint(text), "lexicon_version": LEXICON_VERSION, "rows": rows}


def audit():
    text = "请重新核对重量，再到银行门口行走。银行家问行长：排成一行，行吗？你好。"
    first = text.index("一行") + 1
    second = text.index("行吗")
    choices = (Override("scene-A", "v1", fingerprint(text), first, first+1, "行",
                        ("hang2",), "synthetic-editor-card-row"),
               Override("scene-A", "v1", fingerprint(text), second, second+1, "行",
                        ("xing2",), "synthetic-editor-card-okay"))
    baseline = annotate("scene-A", "v1", text)
    whole = "银行家"
    cap = Override("boundary", "v1", fingerprint(whole), 1, 2, "行",
                   ("hang2",), "synthetic-editor-card-boundary")
    assert [r["source"] for r in annotate("boundary", "v1", whole)["rows"]] == [whole]
    assert [r["status"] for r in annotate("boundary", "v1", whole, (cap,))["rows"]] == [
        "outside_toy_lexicon", "editor_override", "outside_toy_lexicon"]
    adjacent = ("行行", (
        Override("adjacent", "v1", fingerprint("行行"), 0, 1, "行", ("hang2",), "card-a"),
        Override("adjacent", "v1", fingerprint("行行"), 1, 2, "行", ("xing2",), "card-b")))
    assert all(r["status"] == "editor_override"
               for r in annotate("adjacent", "v1", *adjacent)["rows"])
    result = annotate("scene-A", "v1", text, choices)
    assert result == annotate("scene-A", "v1", text, choices[::-1])
    for analysis in (baseline, result):
        j = 0
        for row in analysis["rows"]:
            a, b = row["span"]
            assert a == j and text[a:b] == row["source"]
            j = b
        assert j == len(text)
    auto = [(r["source"], r["lexical"]) for r in result["rows"] if r["status"] == "lexicon"]
    assert auto == [
        ("重新", ("chong2", "xin1")), ("重量", ("zhong4", "liang4")),
        ("银行", ("yin2", "hang2")), ("行走", ("xing2", "zou3")),
        ("银行家", ("yin2", "hang2", "jia1")), ("行长", ("hang2", "zhang3")),
        ("你好", ("ni3", "hao3")),
    ]
    assert [r["span"][0] for r in baseline["rows"] if r["status"] == "needs_review"] == [first, second]
    rows = [r for r in result["rows"] if r["status"] == "editor_override"]
    assert [r["lexical"] for r in rows] == [("hang2",), ("xing2",)]
    # Any global char-to-single-reading replacement fails the two anchors.
    for global_reading in ("hang2", "xing2"):
        assert sum(r["lexical"] == (global_reading,) for r in rows) == 1
    for doc_id, version, src, patch in (
        ("other-doc", "v1", text, choices),
        ("scene-A", "v2", text, choices),
        ("scene-A", "v1", text.replace("请", "先"), choices),
        ("scene-A", "v1", "请" + text, choices),
        ("scene-A", "v1", text, choices + (choices[0],)),
        ("scene-A", "v1", text, (replace(choices[0], expect="重"),)),
        ("scene-A", "v1", text, (replace(choices[0], lexical=("hang",)),)),
        ("scene-A", "v1", text, (replace(choices[0], receipt=""),)),
    ):
        try:
            annotate(doc_id, version, src, patch)
        except ValueError:
            continue
        raise AssertionError("invalid override accepted")
    return {"before": baseline, "after": result}


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
    print("checks passed")
