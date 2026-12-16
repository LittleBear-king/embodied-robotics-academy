import re

def lookup(ranges, catalog, default):
    available = {key.lower(): value for key,value in catalog}
    if len(available) != len(catalog):
        raise ValueError("case collision")
    for tag in ranges:
        if tag == "*":
            continue
        if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*",tag):
            raise ValueError("unsupported syntax")
        parts = tag.lower().split("-")
        while parts:
            key = "-".join(parts)
            if key in available:
                return key, str(available[key]), "matched"
            parts.pop()
            while parts and len(parts[-1]) == 1:
                parts.pop()
    return "-", str(default), "default"

catalog=[("zh", "a"), ("zh-Hant","b"), ("zh-Hant-TW","c"), ("en","d"), ("de","e")]
for ranges, expected in [
    (["ZH-hant-tw"],("zh-hant-tw","c","matched")),
    (["zh-Hant-HK","en"],("zh-hant","b","matched")),
    (["zh-Hans-CN"],("zh","a","matched")),
    (["de-DE-x-goethe"],("de","e","matched")),
    (["*","en"],("en","d","matched")),
    (["fr","*"],("-","none","default")),
    (["fr","de-DE","en"],("de","e","matched")),
    ([],("-","none","default")),
]:
    actual=lookup(ranges,catalog,"none")
    if actual != expected:
        raise AssertionError((actual,expected))
    print(" ".join(actual))
for ranges, table in [(["zh_Hant"],catalog),(["en"],[("en","x"),("EN","y")])]:
    try:
        lookup(ranges,table,"none")
    except ValueError:
        print("rejected")
    else:
        raise AssertionError("accepted invalid input")
