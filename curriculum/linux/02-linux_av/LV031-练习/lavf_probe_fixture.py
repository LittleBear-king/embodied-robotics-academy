"""LV031: only fixed, locally generated PCM and WAV, via local file or stdin."""
import argparse
from fractions import Fraction
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import wave

SAMPLES = 8192
DATA = b"".join(struct.pack("<h", (i % 13) - 6) for i in range(SAMPLES))
NEGATIVES = {
    "raw-as-auto-wav": "OPEN_REFUSED",
    "empty-auto": "OPEN_REFUSED",
    "prefix-as-complete": "PREFIX_ONLY",
    "wrong-declared-rate": "RATE_MISMATCH",
    "forced-wav-as-raw": "FORMAT_MISMATCH",
    "matching-bytes-wrong-role": "ROLE_MISMATCH",
}


class FixtureError(Exception):
    pass


def need(ok, why):
    if not ok:
        raise FixtureError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def wav(rate):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        w.writeframes(DATA)
    b = out.getvalue()
    need(b[:4] == b"RIFF" and b[8:12] == b"WAVE" and b[36:40] == b"data"
         and b[44:] == DATA, "FIXTURE_LAYOUT")
    return b


def unpack_data(dump):
    out = bytearray()
    for line in dump.splitlines():
        if not line.strip():
            continue
        pos, sep, tail = line.partition(":")
        need(bool(sep) and bool(re.fullmatch("[0-9a-fA-F]+", pos))
             and int(pos, 16) == len(out), "DUMP_OFFSET")
        cols = tail.lstrip().split("  ", 1)
        need(len(cols) == 2 and re.fullmatch("[0-9a-fA-F ]+", cols[0]), "DUMP_COLUMNS")
        out.extend(bytes.fromhex(cols[0]))
    return bytes(out)


def probe(exe, data, directory, *, source="pipe", declared_rate=None, prefix=False,
          open_only=False):
    protocol = "file" if source == "file" else "pipe"
    env = dict(os.environ, LC_ALL="C")
    cmd = [exe, "-hide_banner", "-v", "error", "-protocol_whitelist", protocol,
           "-format_whitelist", "wav" if declared_rate is None else "s16le"]
    if declared_rate is not None:
        cmd += ["-f", "s16le", "-sample_rate", str(declared_rate), "-ch_layout", "mono"]
    if open_only:
        cmd.append("-nofind_stream_info")
    else:
        cmd += ["-show_packets", "-show_data"]
        if prefix:
            cmd += ["-read_intervals", "%+#1"]
    entries = "format=format_name:stream=index,codec_name,codec_type,sample_rate,channels,time_base"
    if not open_only:
        entries += ":packet=stream_index,pts,duration,size,data"
    cmd += ["-show_entries", entries, "-print_format", "json"]
    if source == "file":
        path = directory / "owned-input.blob"
        path.write_bytes(data)
        cmd += ["-i", str(path)]
        stdin = b""
    else:
        cmd += ["-i", "pipe:0"]
        stdin = data
    done = subprocess.run(cmd, input=stdin, capture_output=True, timeout=8, env=env,
                          cwd=directory, check=False)
    # In designated negatives callers check the normal native rejection status separately.
    if done.returncode != 0:
        return {"accepted": False, "native_code": done.returncode,
                    "invalid_data": any(line.endswith(b": Invalid data found when processing input")
                                    for line in done.stderr.splitlines()),
                "input_sha256": sha(data)}
    need(not done.stderr.strip(), "NATIVE_ERROR_TEXT")
    try:
        obj = json.loads(done.stdout)
    except (UnicodeError, ValueError) as exc:
        raise FixtureError("JSON_REPORT") from exc
    streams = obj["streams"]
    need(len(streams) == 1, "STREAM_COUNT")
    stream = streams[0]
    rate = int(stream["sample_rate"])
    time_base = Fraction(stream["time_base"])
    need(rate > 0 and time_base == Fraction(1, rate) and int(stream["channels"]) == 1,
         "SAMPLE_GRID")
    packet_rows, chunks = [], []
    for packet in obj.get("packets", []):
        chunk = unpack_data(packet["data"])
        size = int(packet["size"])
        count = int(packet["duration"])
        need(len(chunk) == size == 2 * count and count > 0, "PACKET_LENGTH")
        chunks.append(chunk)
        packet_rows.append({"stream": int(packet["stream_index"]), "pts": int(packet["pts"]),
                            "samples": count, "bytes": size})
    payload = b"".join(chunks)
    sample_count = sum(p["samples"] for p in packet_rows)
    return {"accepted": True, "format": obj["format"]["format_name"], "role": stream["codec_type"],
            "codec": stream["codec_name"], "rate": rate, "time_base": str(time_base),
            "input_sha256": sha(data), "payload_sha256": sha(payload), "packets": packet_rows,
            "observed_samples": sample_count,
            "seconds": None if open_only else str(sample_count * time_base),
            "boundary": "OPEN_VIEW" if open_only else
                        "PACKET_BUDGET" if prefix else "FULL_PACKET_SCAN"}


def acceptance(report, *, rate=8000, format_name="wav", role="audio"):
    if not report["accepted"]:
        need(report["native_code"] == 1 and report["invalid_data"], "NATIVE_TOOL_FAILURE")
        return "OPEN_REFUSED"
    if report["format"] != format_name:
        return "FORMAT_MISMATCH"
    if report["role"] != role:
        return "ROLE_MISMATCH"
    if report["rate"] != rate:
        return "RATE_MISMATCH"
    if report["boundary"] != "FULL_PACKET_SCAN":
        return "PREFIX_ONLY"
    if report["observed_samples"] != SAMPLES or report["payload_sha256"] != sha(DATA):
        return "PAYLOAD_MISMATCH"
    return "PASS"


def build_report(exe, directory):
    slow = wav(8000)
    native = lambda data, **opts: probe(exe, data, directory, **opts)
    cases = {
        "wav-file": native(slow, source="file"),
        "wav-pipe": native(slow),
        "wav-header-view": native(slow, open_only=True),
        "same-bytes-prefix": native(slow, source="file", prefix=True),
        "raw-declared": native(DATA, declared_rate=8000),
        "header-as-raw": native(slow, declared_rate=8000),
        "fast-wav": native(wav(16000)),
    }
    for key in ("wav-file", "wav-pipe", "fast-wav", "raw-declared"):
        expected_format = "s16le" if key == "raw-declared" else "wav"
        need(acceptance(cases[key], rate=16000 if key == "fast-wav" else 8000,
                        format_name=expected_format) == "PASS", "BASELINE " + key)
    need(all(c["accepted"] for c in cases.values()), "NATIVE_COMPARISON")
    return {"fixture": {"sample_frames": SAMPLES, "payload_bytes": len(DATA),
                        "wav_bytes": len(slow)}, "cases": cases}


def rejection(exe, directory, name):
    slow = wav(8000)
    if name == "raw-as-auto-wav":
        return acceptance(probe(exe, DATA, directory, source="file"))
    if name == "empty-auto":
        return acceptance(probe(exe, b"", directory))
    if name == "prefix-as-complete":
        return acceptance(probe(exe, slow, directory, source="file", prefix=True))
    if name == "wrong-declared-rate":
        return acceptance(probe(exe, DATA, directory, declared_rate=16000),
                          format_name="s16le")
    if name == "forced-wav-as-raw":
        return acceptance(probe(exe, slow, directory, declared_rate=8000))
    if name == "matching-bytes-wrong-role":
        return acceptance(probe(exe, slow, directory, source="file"), role="video")
    raise FixtureError("UNKNOWN_CASE")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NEGATIVES)
    args = parser.parse_args()
    exe = shutil.which("ffprobe")
    if not exe:
        parser.exit(69, "MISSING ffprobe; native comparison was not run\n")
    exe = str(Path(exe).resolve())
    try:
        with tempfile.TemporaryDirectory(prefix="lv031-owned-") as name:
            directory = Path(name).resolve()
            if args.evidence:
                print(json.dumps(build_report(exe, directory), sort_keys=True,
                                 separators=(",", ":")))
                return 0
            reason = rejection(exe, directory, args.reject)
            if reason != NEGATIVES[args.reject]:
                parser.exit(1, f"UNEXPECTED {args.reject} {reason}\n")
            print(f"REJECT {args.reject} {reason}")
            return 241 + tuple(NEGATIVES).index(args.reject)
    except (FixtureError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
