"""Deterministic toy Mandarin text-normalization trace. Never synthesizes speech."""
from dataclasses import dataclass
import json
import re

RULESET = "bf211-lab-v1"
DIGITS = "零一二三四五六七八九"
UNITS = {"kg": "千克", "g": "克"}
# Fictional examples with a classroom-provided editorial instruction.
NAMES = {"岑叙甲": ("cen2 xu4 jia3", "fictional-card-A-v1")}
YEAR = re.compile(r"[1-9][0-9]{3}年")
MASS = re.compile(r"(0|[1-9][0-9]{0,3})(?:\.([0-9]{1,4}))?[ ]?(kg|g)")


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    kind: str
    expect: str


def zh_digits(value):
    return "".join(DIGITS[int(x)] for x in value)


def cardinal(value):
    if value == "0":
        return "零"
    parts, zero = [], False
    for i, x in enumerate(value):
        n, place = int(x), len(value) - i - 1
        if n == 0:
            zero = bool(parts)
            continue
        if zero:
            parts.append("零")
            zero = False
        if not (n == 1 and place == 1 and not parts):
            parts.append(DIGITS[n])
        parts.append(("", "十", "百", "千")[place])
    return "".join(parts)


def interpret(kind, raw):
    if kind == "year":
        if YEAR.fullmatch(raw):
            return zh_digits(raw[:-1]) + "年", "rule_applied", "year.digits", {}
        return raw, "needs_review", "year.unsupported_shape", {}
    if kind == "mass":
        m = MASS.fullmatch(raw)
        if not m:
            return raw, "needs_review", "mass.unsupported_syntax_or_unit", {}
        integer, fraction, unit = m.groups()
        written = cardinal(integer) + ("点" + zh_digits(fraction) if fraction else "")
        return (written + UNITS[unit], "rule_applied", "mass.si_render",
                {"decimal_text": integer + ("." + fraction if fraction else ""), "unit": unit})
    if kind == "name":
        if raw in NAMES:
            pronunciation, source = NAMES[raw]
            return raw, "editor_confirmed", "name.fixture_override", {
                "pronunciation_hint": pronunciation, "review_source": source}
        return raw, "needs_review", "name.no_confirmed_pronunciation", {}
    raise ValueError("unknown annotation kind")


def normalize(text, spans):
    checked = sorted(spans, key=lambda s: (s.start, s.end))
    rows, output, i, j = [], [], 0, 0

    def append(start, end, spoken, status, rule, data):
        nonlocal j
        if start == end:
            return
        rows.append({"source_span": [start, end], "source": text[start:end],
                     "output_span": [j, j+len(spoken)], "written_for_speech": spoken,
                     "status": status, "rule": rule, "meta": data})
        output.append(spoken)
        j += len(spoken)

    def copied(start, end):
        raw = text[start:end]
        issue = any(x.isdigit() for x in raw)
        append(start, end, raw, "needs_review" if issue else "copied",
               "context.unannotated_digit" if issue else "context.copy", {})

    for s in checked:
        if not (type(s.start) is int and type(s.end) is int and
                i <= s.start < s.end <= len(text) and text[s.start:s.end] == s.expect):
            raise ValueError("overlap, malformed span or source mismatch")
        copied(i, s.start)
        append(s.start, s.end, *interpret(s.kind, s.expect))
        i = s.end
    copied(i, len(text))
    return {"rule_set": RULESET, "source_text": text, "draft_text": "".join(output),
            "trace": rows, "exceptions": [r for r in rows if r["status"] == "needs_review"],
            "no_pending_items_in_this_lab": all(r["status"] != "needs_review" for r in rows)}


def span(text, kind, raw):
    assert text.count(raw) == 1
    start = text.index(raw)  # fixtures only; production annotation must be explicit
    return Span(start, start + len(raw), kind, raw)


def check_trace(result):
    i = j = 0
    for row in result["trace"]:
        a, b = row["source_span"]
        c, d = row["output_span"]
        assert a == i and c == j
        assert result["source_text"][a:b] == row["source"]
        assert result["draft_text"][c:d] == row["written_for_speech"]
        i, j = b, d
    assert (i, j) == (len(result["source_text"]), len(result["draft_text"]))


def audit():
    a = "🧩岑叙甲在2028年搬运12.050 kg，另有5 g。"
    slots_a = tuple(span(a, k, r) for k, r in (
        ("name", "岑叙甲"), ("year", "2028年"), ("mass", "12.050 kg"), ("mass", "5 g")))
    b = "虚构角色宁岚乙记下28年和03.5 kg、3 lb、件号7。"
    slots_b = tuple(span(b, k, r) for k, r in (
        ("name", "宁岚乙"), ("year", "28年"), ("mass", "03.5 kg"), ("mass", "3 lb")))
    ra, rb = normalize(a, slots_a), normalize(b, slots_b)
    assert ra == normalize(a, slots_a[::-1])
    check_trace(ra)
    check_trace(rb)
    assert ra["draft_text"] == "🧩岑叙甲在二零二八年搬运十二点零五零千克，另有五克。"
    assert ra["trace"][1]["source_span"] == [1, 4]
    hint = next(r["meta"] for r in ra["trace"] if r["status"] == "editor_confirmed")
    assert hint["pronunciation_hint"] == "cen2 xu4 jia3"
    parsed = next(r["meta"] for r in ra["trace"] if r["source"] == "12.050 kg")
    assert parsed == {"decimal_text": "12.050", "unit": "kg"}
    assert ra["no_pending_items_in_this_lab"] and not ra["exceptions"]
    assert rb["draft_text"] == b and not rb["no_pending_items_in_this_lab"]
    assert [r["rule"] for r in rb["exceptions"]] == [
        "name.no_confirmed_pronunciation", "year.unsupported_shape",
        "mass.unsupported_syntax_or_unit", "mass.unsupported_syntax_or_unit",
        "context.unannotated_digit"]
    for raw, expected in (("10 kg", "十千克"), ("1010 g", "一千零一十克"),
                          ("0.0100 g", "零点零一零零克")):
        assert normalize(raw, (span(raw, "mass", raw),))["draft_text"] == expected
    for invalid in (slots_a + (Span(1, 3, "name", a[1:3]),),
                    (Span(1, 4, "name", "stale"),),
                    (Span(-1, 4, "name", a[:4]),),
                    (Span(1, 4, "planet", a[1:4]),)):
        try:
            normalize(a, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid source annotation accepted")
    return ra, rb


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
    print("checks passed")
