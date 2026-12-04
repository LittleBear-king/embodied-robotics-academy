"""Run only this lesson's frozen synthetic byte packet; no hardware or networking."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PIN = "3c5e18479c7611f2388c05306e7650089ff5ae6a547aaf93a28b2f43da04fb38"
EXPECTED = b'{"holes":{"busy":3,"max":1,"service":3},"overlap":{"busy":7,"max":3,"service":13}}\n'


def measure(intervals):
    if not isinstance(intervals, list):
        raise ValueError("bad interval list")
    points = {}
    for pair in intervals:
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(v) is not int for v in pair) or not 0 <= pair[0] <= pair[1]):
            raise ValueError("bad interval")
        left, right = pair
        points[left] = points.get(left, 0) + 1
        points[right] = points.get(right, 0) - 1
    previous = current = busy = service = peak = 0
    for endpoint, delta in sorted(points.items()):
        width = endpoint - previous
        if width > 0 and current:
            busy += width
            service += width * current
            peak = max(peak, current)
        current += delta
        previous = endpoint
    return dict(busy=busy, service=service, max=peak)


def report(raw):
    cards = json.loads(raw)
    if not isinstance(cards, dict) or set(cards) != {"overlap", "holes"}:
        raise ValueError("bad card names")
    result = {name: measure(rows) for name, rows in cards.items()}
    return (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def input_matches(raw):
    return sha256(raw).hexdigest() == PIN


def classify(matches, normal, optimized):
    if not matches:
        return "input"
    if normal is None or optimized is None:
        return "missing"
    if normal[0] != 0 or optimized[0] != 0:
        return "exit"
    if normal[1] or optimized[1]:
        return "diagnostic"
    if normal[2] != optimized[2]:
        return "diff"
    if normal[2] != EXPECTED:
        return "expectation"
    return "pass"


def launch(raw, optimized):
    args = [sys.executable, "-IOB" if optimized else "-IB",
            str(Path(__file__).resolve()), "--opt-worker" if optimized else "--worker"]
    try:
        result = subprocess.run(args, input=raw, capture_output=True, timeout=4, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (result.returncode, result.stderr, result.stdout)


def main(argv):
    if argv in (["--worker"], ["--opt-worker"]):
        if sys.flags.optimize != (1 if argv == ["--opt-worker"] else 0):
            print("worker mode mismatch", file=sys.stderr)
            return 2
        try:
            output = report(sys.stdin.buffer.read())
        except (ValueError, UnicodeError):
            print("invalid paper input", file=sys.stderr)
            return 2
        sys.stdout.buffer.write(output)
        return 0
    if argv:
        return 2
    try:
        raw = Path(__file__).with_name("cases.json").read_bytes()
    except OSError:
        print("replay: input unavailable", file=sys.stderr)
        return 2
    matched = input_matches(raw)
    normal, optimized = (launch(raw, False), launch(raw, True)) if matched else (None, None)
    result = classify(matched, normal, optimized)
    if result != "pass":
        print("replay: " + result, file=sys.stderr)
        return 2
    sys.stdout.buffer.write(normal[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
