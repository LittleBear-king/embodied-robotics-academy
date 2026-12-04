"""LV037: private synthetic S16 arrays, native swresample, no device or file IO."""
import argparse
from contextlib import contextmanager
import ctypes as C
from fractions import Fraction
import hashlib
import json
import struct

I_RATE, O_RATE, N = 48000, 16000, 4800
CHUNKS = (137, 293, 997, 11, 3362)
TONE = (0, 522, 1035, 1531, 2000, 2435, 2828, 3173, 3464, 3696, 3864, 3966,
        4000, 3966, 3864, 3696, 3464, 3173, 2828, 2435, 2000, 1531, 1035, 522)
NEGATIVES = {
    "wrong-rate": "RATE_MISMATCH", "wrong-layout": "LAYOUT_MISMATCH",
    "input-gap": "INPUT_IDENTITY", "capacity-as-valid": "BYTE_COUNT",
    "interleaved-as-frames": "OUTPUT_COUNT", "round-per-block": "RATIO_COUNT",
    "source-prefix-as-complete": "INPUT_INCOMPLETE", "delay-as-terminal": "DRAIN_NOT_PROVED",
    "dropped-tail-as-complete": "PUBLICATION_INCOMPLETE", "overlapping-output": "OUTPUT_IDENTITY",
}


class Invalid(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Invalid(reason)


def native(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def f(lib, name, ret, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = ret, args
    return fn


class API:
    def __init__(self):
        swr, av = [C.CDLL(n) for n in ("libswresample.so.4", "libavutil.so.58")]
        p, i, s = C.c_void_p, C.c_int, C.c_char_p
        pp = C.POINTER(p)
        self.versions = [f(lib, ver, C.c_uint)()
                         for lib, ver in ((swr, "swresample_version"), (av, "avutil_version"))]
        native([v >> 16 for v in self.versions] == [4, 58], "UNSUPPORTED_ABI")
        self.alloc = f(swr, "swr_alloc", p)
        self.init = f(swr, "swr_init", i, p)
        self.free = f(swr, "swr_free", None, pp)
        self.delay = f(swr, "swr_get_delay", C.c_int64, p, C.c_int64)
        self.upper = f(swr, "swr_get_out_samples", i, p, i)
        self.convert = f(swr, "swr_convert", i, p, pp, i, pp, i)
        self.set = f(av, "av_opt_set", i, p, s, s, i)
        self.read_int = f(av, "av_opt_get_int", i, p, s, i, C.POINTER(C.c_int64))
        f(av, "av_log_set_level", None, i)(-8)

    @contextmanager
    def context(self, chans):
        ctx = C.c_void_p(self.alloc())
        native(ctx.value, "ALLOC_CONTEXT")
        layout = b"mono" if chans == 1 else b"stereo"
        try:
            for k, v in ((b"in_chlayout", layout), (b"out_chlayout", layout),
                         (b"in_sample_rate", b"48000"), (b"out_sample_rate", b"16000"),
                         (b"in_sample_fmt", b"s16"), (b"out_sample_fmt", b"s16")):
                native(self.set(ctx, k, v, 0) == 0, f"OPTION {k}")
            native(self.init(ctx) == 0, "SWR_INIT")
            for k, wanted in ((b"in_sample_rate", I_RATE), (b"out_sample_rate", O_RATE)):
                val = C.c_int64()
                native(self.read_int(ctx, k, 0, C.byref(val)) == 0 and val.value == wanted,
                       f"RATE_READBACK {k}")
            yield ctx
        finally:
            self.free(C.byref(ctx))
            native(not ctx.value, "FREE_CONTEXT")


def pcm(mode):
    base = TONE + tuple(-v for v in TONE)
    low = base * (N // len(base))
    if mode == "high":
        return (0, 4000, 0, -4000) * (N//4), 1
    if mode == "stereo":
        return tuple(v for x in low for v in (6000, x)), 2
    return low, 1


def digest(values):
    return hashlib.sha256(struct.pack(f"<{len(values)}h", *values)).hexdigest()


def avg_square(numbers):
    return sum(x*x for x in numbers) // len(numbers) if numbers else None


def audit(report, complete=False):
    need = report["input_rate"] == I_RATE and report["output_rate"] == O_RATE
    require(need, "RATE_MISMATCH")
    channels = report["channels"]
    require((channels, report["layout"]) in ((1,"mono"), (2,"stereo")), "LAYOUT_MISMATCH")
    source = output = 0
    terminated = flushing = False
    for x in report["steps"]:
        require(x["input_start"] == source, "INPUT_IDENTITY")
        require(x["output_start"] == output, "OUTPUT_IDENTITY")
        require(not terminated, "DRAIN_SEQUENCE")
        if x["op"] == "feed":
            require(not flushing and x["input_count"] > 0, "INPUT_IDENTITY")
        else:
            require(x["op"] == "drain" and x["input_count"] == 0, "DRAIN_SEQUENCE")
            flushing = True
            terminated = x["returned"] == 0
        require(0 <= x["returned"] <= x["capacity"], "OUTPUT_COUNT")
        require(x["valid_bytes"] == x["returned"] * channels * 2, "BYTE_COUNT")
        source += x["input_count"]
        output += x["returned"]
    require(source == report["input_frames"] <= N, "INPUT_IDENTITY")
    require(output == report["output_frames"], "OUTPUT_COUNT")
    require(report["bytes"] == output * channels * 2, "BYTE_COUNT")
    require((source == N) == report["source_complete"], "INPUT_IDENTITY")
    require(terminated == report["terminal_zero"], "DRAIN_NOT_PROVED")
    require(Fraction(source * O_RATE, I_RATE) == report["ratio_frames"], "RATIO_COUNT")
    intervals = sorted(report["delivered"] + report["discarded"])
    if output:
        cursor = 0
        for low, high in intervals:
            require(low == cursor and low < high <= output, "OUTPUT_IDENTITY")
            cursor = high
        require(cursor == output, "OUTPUT_IDENTITY")
    else:
        require(not intervals, "OUTPUT_IDENTITY")
    if complete:
        require(source == N, "INPUT_INCOMPLETE")
        require(terminated, "DRAIN_NOT_PROVED")
        require(output == report["ratio_frames"], "RATIO_COUNT")
        require(not report["discarded"], "PUBLICATION_INCOMPLETE")


def execute(api, mode):
    samples, channels = pcm(mode)
    chunks = CHUNKS if mode == "split" else (1440,) if mode == "prefix" else (N,)
    flush = mode != "undrained"
    source = output = 0
    all_values = []
    steps = []
    terminal = False
    with api.context(channels) as ctx:
        def convert(n, draining):
            nonlocal source, output
            upper = api.upper(ctx, n)
            native(0 <= upper <= N*2, "CAPACITY_BOUND")
            capacity = max(1, upper)
            bank = (C.c_int16 * (capacity * channels))()
            outs = (C.c_void_p * 1)(C.addressof(bank))
            if draining:
                native(n == 0, "DRAIN_INPUT")
                ins = None
            else:
                native(n > 0 and source+n <= N, "OWNED_INPUT")
                xs = samples[source*channels:(source+n)*channels]
                data = (C.c_int16 * len(xs))(*xs)
                ins = (C.c_void_p * 1)(C.addressof(data))
            before = api.delay(ctx, I_RATE)
            got = api.convert(ctx, outs, capacity, ins, n)
            native(0 <= got <= capacity, f"SWR_CONVERT {got}")
            after = api.delay(ctx, I_RATE)
            native(0 <= before <= N and 0 <= after <= N, "DELAY_RANGE")
            steps.append({"op": "drain" if draining else "feed", "input_start": source,
                          "input_count": n, "capacity": capacity, "returned": got,
                          "output_start": output, "valid_bytes": got*channels*2,
                          "delay_before_in_units": before, "delay_after_in_units": after})
            all_values.extend(bank[:got*channels])
            source += n
            output += got
            return got

        for count in chunks:
            convert(count, False)
        feed = output
        if flush:
            for _ in range(8):
                if convert(0, True) == 0:
                    terminal = True
                    break
            native(terminal, "DRAIN_LOOP_LIMIT")

    center = all_values[100*channels:1500*channels]
    naive = [samples[i*channels+j] for i in range(0, source, 3) for j in range(channels)]
    ncenter = naive[100*channels:1500*channels]
    expected = Fraction(source*O_RATE, I_RATE)
    native(expected.denominator == 1, "FIXTURE_INTEGER_TOTAL")
    delivered = [[0, feed if mode == "lost_tail" else output]]
    discarded = [[feed, output]] if mode == "lost_tail" else []
    evidence = {
        "input_rate": I_RATE, "output_rate": O_RATE, "versions": api.versions,
        "channels": channels, "layout": "mono" if channels == 1 else "stereo",
        "input_sha256": digest(samples), "fed_sha256": digest(samples[:source*channels]),
        "output_sha256": digest(all_values),
        "input_frames": source, "output_frames": output, "ratio_frames": int(expected),
        "feed_frames": feed, "drain_frames": output-feed, "source_complete": source == N,
        "terminal_zero": terminal, "normal_drain": mode in ("whole","split","high","stereo"),
        "bytes": len(all_values)*2, "delivered": delivered, "discarded": discarded,
        "center_mse": [avg_square(center[j::channels]) for j in range(channels)],
        "naive_center_mse": [avg_square(ncenter[j::channels]) for j in range(channels)],
        "center_channel0_range": [min(center[0::channels]), max(center[0::channels])],
        "steps": steps,
    }
    audit(evidence, complete=evidence["normal_drain"])
    return evidence


def negative(api, name):
    modes = {"wrong-layout":"stereo","interleaved-as-frames":"stereo",
             "round-per-block":"split","source-prefix-as-complete":"prefix",
             "delay-as-terminal":"undrained","dropped-tail-as-complete":"lost_tail"}
    d = execute(api, modes.get(name, "whole"))
    if name == "wrong-rate":
        d["output_rate"] = I_RATE
    elif name == "wrong-layout":
        d["layout"] = "mono"
    elif name == "input-gap":
        d["steps"][0]["input_start"] += 1
    elif name == "capacity-as-valid":
        step = d["steps"][0]
        native(step["capacity"] > step["returned"], "CAPACITY_FIXTURE")
        step["valid_bytes"] = step["capacity"] * d["channels"] * 2
    elif name == "interleaved-as-frames":
        d["output_frames"] *= d["channels"]
    elif name == "round-per-block":
        d["ratio_frames"] = sum(x // 3 for x in CHUNKS)
    elif name == "overlapping-output":
        d["delivered"] = [[0, 800], [799, 1599]]
    audit(d, complete=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence", action="store_true")
    g.add_argument("--reject", choices=NEGATIVES)
    args = p.parse_args()
    try:
        api = API()
    except (AttributeError, OSError, RuntimeError) as exc:
        p.exit(69, f"NATIVE UNAVAILABLE (not verified): {exc}\n")
    try:
        if args.evidence:
            keys = ("whole","split","undrained","prefix","lost_tail","high","stereo")
            print(json.dumps({k: execute(api,k) for k in keys},
                             sort_keys=True, separators=(",", ":")))
            return 0
        try:
            negative(api, args.reject)
        except Invalid as exc:
            if str(exc) == NEGATIVES[args.reject]:
                print(f"REJECT {args.reject} {exc}")
                return 241 + tuple(NEGATIVES).index(args.reject)
            raise
        p.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Invalid, RuntimeError, OSError) as exc:
        p.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
