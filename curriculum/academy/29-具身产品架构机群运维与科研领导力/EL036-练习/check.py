BASE = {"sleeve": "blue", "caption": "long", "seal": "circle"}
LOCAL = {"caption": "short", "seal": "circle"}
READ = {"sleeve": "green", "caption": "short"}

def compare(target, single_read):
    if single_read.keys() - target.keys():
        raise ValueError("foreign field")
    return {
        k: "unknown" if k not in single_read else "same" if target[k] == single_read[k] else "different"
        for k in target
    }

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

target = BASE | LOCAL
check("target", target, {"sleeve": "blue", "caption": "short", "seal": "circle"})
check("field projection", compare(target, READ), {"sleeve": "different", "caption": "same", "seal": "unknown"})
check("wrong baseline", compare(BASE, READ), {"sleeve": "different", "caption": "different", "seal": "unknown"})
check("valid no-seal value", compare(target, READ | {"seal": "none"})["seal"], "different")
check("new witness", compare(target, READ | {"seal": "circle"})["seal"], "same")
check("deliberate equality", ("seal" in LOCAL, LOCAL["seal"] == BASE["seal"]), (True, True))
try:
    compare(target, READ | {"label": "short"})
except ValueError:
    print("unexpected key rejected")
else:
    raise RuntimeError("unexpected key accepted")
