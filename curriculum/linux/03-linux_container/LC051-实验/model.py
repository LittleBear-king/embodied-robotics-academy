import json
from pathlib import Path

STATES = ("shown", "hidden")
MAX_RETRIES = 3
MAX_AGE = 2


def replay(rows):
    last_t = -1
    generation, target, obs = None, None, None
    attempted, next_at = 0, 0
    trace = []
    for row in rows:
        t, tag, *args = row
        if type(t) is not int or t < 0 or t < last_t:
            raise ValueError("event order")
        last_t = t
        if tag == "wish":
            g, value = args
            if (type(g) is not int or g < 1 or value not in STATES or
                    (generation is not None and (g < generation or
                    (g == generation and value != target)))):
                raise ValueError("wish identity")
            if g != generation:
                generation, target, obs = g, value, None
                attempted, next_at = 0, t
            trace.append([t, tag, generation, target])
        elif tag == "sample":
            g, s, value = args
            if (type(g) is not int or g < 1 or type(s) is not int or
                    not 0 <= s <= t or value not in STATES):
                raise ValueError("sample shape")
            if g != generation:
                result = "wrong-generation"
            elif obs is not None and s == obs[0]:
                result = "duplicate" if value == obs[1] else "conflict"
                if result == "conflict":
                    obs = (s, None)
            elif obs is not None and s < obs[0]:
                result = "out-of-order"
            else:
                obs = (s, value)
                result = "stored"
            trace.append([t, tag, result])
        elif tag == "tick":
            key = None
            if generation is None or obs is None or obs[1] is None or t-obs[0] > MAX_AGE:
                difference, decision = "unknown", "hold"
            elif obs[1] == target:
                difference, decision = "equal", "quiet"
            elif attempted >= MAX_RETRIES:
                difference, decision = "different", "exhausted"
            elif t < next_at:
                difference, decision = "different", "wait"
            else:
                difference, decision = "different", "ask"
                attempted += 1
                next_at = t + attempted
                key = [generation, target]
            trace.append([t, tag, difference, decision, attempted, key])
        else:
            raise ValueError("unknown event")
    return trace


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for case in load():
        print(case["name"], json.dumps(replay(case["rows"])))
