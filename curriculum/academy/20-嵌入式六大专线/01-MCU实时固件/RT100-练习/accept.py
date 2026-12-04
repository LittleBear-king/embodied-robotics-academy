"""Course-only evidence verdict; runs only five exact, trusted source copies."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from itertools import product

EXPECTED = {
    '095': ('234dfc53ce439d02196b751f360020467eacf3ba37bf60a3f6f86e8a5dd2699a',
            'c26ac97aa5fb91aa3dc408930298f749f62536488c1c642f736af1e4ef0d1129'),
    '096': ('4e4166877511b9d172bdbe19346b36eb8e7e98577780cb2b64189a28a7e55a6d',
            '68f0af6eda5fcf334b53b37b25f041255777a1eab6e168cebf35878ca6201867'),
    '097': ('3727603757cf97750a17aa8db403e1f38d2d0758ad2f877b955c14e10788089d',
            'a2fdad0926e9160e7499dd79a3b0a64e7e12fe22ee3736a4c8050726bc772e51'),
    '098': ('66574033f8a06484af95c25de525fa553f228e94ef2a254b437c8e2a596a647d',
            '4abab0be71a3d4dd02ddc3059964c6df9677c967cfd3340a847b0d98ca8d9ba8'),
    '099': ('e9646a66766a42cf656973d26d7f16ff3c7530774cbb3a9f5c94a838376de090',
            '60f1f4164120bc106869e0e7180da1b50c94d745bd8f63ef63c5c969a8fa1053'),
}

def checked(code, payload, execute):
    src, out = EXPECTED[code]
    if sha256(payload).hexdigest() != src:
        return "input-mismatch"
    if sha256(execute(payload)).hexdigest() != out:
        return "output-mismatch"
    return "matched"

def replay(payload):
    sink = StringIO()
    with redirect_stdout(sink):
        exec(compile(payload, "<frozen offline lesson>", "exec"),
             {"__name__": "__main__"})
    return sink.getvalue().encode("ascii")

STATES = ("matched", "not-run", "input-mismatch", "output-mismatch")

def decision(states):
    if any(state in STATES[2:] for state in states):
        return "paper-rejected"
    if "not-run" in states:
        return "paper-incomplete"
    return "paper-accepted"

def oracle(states):
    severity = dict(zip(STATES, (0, 1, 2, 2)))
    return ("paper-accepted", "paper-incomplete", "paper-rejected")[
        max(map(severity.get, states))]

def require(test, context):
    if not test:
        raise RuntimeError(context)

def forbidden(_):
    raise RuntimeError("changed bytes reached the execution callback")

def main():
    root = Path(__file__).resolve().parent / "frozen"
    print("scope=offline-paper hardware=not-run real-time=not-measured signature=not-run")
    count = 0
    for states in product(STATES, repeat=len(EXPECTED)):
        require(decision(states) == oracle(states), states)
        count += 1
    outcomes = []
    for code, (_, out) in EXPECTED.items():
        payload = (root / f"rt{code}.py").read_bytes()
        state = checked(code, payload, replay)
        require(state == "matched", (code,state))
        require(checked(code, payload+b"\n", forbidden) == "input-mismatch", code)
        require(checked(code, payload, lambda _: b"wrong") == "output-mismatch", code)
        outcomes.append(state)
        print(f"RT{code} {state} stdout-sha256={out}")
    print(f"replays={len(outcomes)} negatives={2*len(outcomes)} board_cases={count}")
    print("verdict="+decision(outcomes))

if __name__ == "__main__":
    main()
