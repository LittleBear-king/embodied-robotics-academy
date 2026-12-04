"""LV032: inventory, explicit policy, native stream copy, and per-input drain."""
import argparse
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

TRACKS = ("foreign-main", "target-main", "target-note")
BASE = {name: (kind + 1) * 130 for kind, name in enumerate(TRACKS)}
ORDER_A = TRACKS
ORDER_B = ("target-note", "foreign-main", "target-main")
NEGATIVES = {
    "no-language": "NO_CANDIDATE",
    "duplicate-language": "AMBIGUOUS",
    "video-as-audio": "WRONG_ROLE",
    "stale-input": "WRONG_SCOPE",
    "ordinal-as-index": "WRONG_TRACK",
    "budget-as-eof": "PREFIX_ONLY",
    "default-as-target": "WRONG_TRACK",
    "equal-time-wrong-payload": "PAYLOAD_MISMATCH",
    "duplicate-index": "INVENTORY_IDENTITY",
}


class Reject(Exception):
    """A designated policy or receipt violation, not a tool failure."""


def require(value, reason):
    if not value:
        raise Reject(reason)


def native(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audio_data(track):
    return b"".join((BASE[track] + i % 19).to_bytes(2, "little", signed=True)
                    for i in range(8192))


def create_inputs(directory):
    grid = directory / "grid.gray"
    grid.write_bytes(bytes((23 * i + j) % 256 for i in range(8) for j in range(16)))
    for track in TRACKS:
        with wave.open(str(directory / f"{track}.wav"), "wb") as w:
            w.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            w.writeframes(audio_data(track))


def run(tool, args, directory):
    result = subprocess.run([tool, *args], cwd=directory, capture_output=True,
                            stdin=subprocess.DEVNULL, env=dict(os.environ, LC_ALL="C"),
                            timeout=8, check=False)
    native(result.returncode == 0 and not result.stderr.strip(),
           f"{Path(tool).name} exit {result.returncode}: "
           f"{result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def mux(ffmpeg, directory, name, order):
    args = ["-nostdin", "-hide_banner", "-v", "error", "-protocol_whitelist", "file",
            "-f", "rawvideo", "-pixel_format", "gray", "-video_size", "4x4", "-framerate", "8",
            "-i", "grid.gray"]
    for track in order:
        args += ["-protocol_whitelist", "file", "-f", "wav", "-i", f"{track}.wav"]
    args += ["-map", "0:v:0", "-map", "1:a:0", "-map", "2:a:0", "-map", "3:a:0",
             "-map_metadata", "-1", "-c:v", "ffv1", "-flags:v", "+bitexact",
             "-c:a", "copy", "-metadata:s:v:0", "title=grid"]
    for i, track in enumerate(order):
        args += [f"-metadata:s:a:{i}", f"title={track}",
                 f"-metadata:s:a:{i}", "language=jpn" if track == "foreign-main" else "language=eng",
                 f"-disposition:a:{i}", "default" if track == "foreign-main" else "0"]
    args += ["-fflags", "+bitexact", "-threads", "1", "-f", "matroska", name]
    run(ffmpeg, args, directory)


def inspect(ffprobe, directory, name, prefix=False):
    args = ["-hide_banner", "-v", "error", "-protocol_whitelist", "file",
            "-format_whitelist", "matroska", "-show_packets", "-show_data_hash", "sha256",
            "-show_entries", "stream=index,codec_type,codec_name,channels,sample_rate,time_base"
            ":stream_tags=language,title:stream_disposition=default"
            ":packet=stream_index,pts,duration,size,data_hash",
            "-of", "json"]
    if prefix:
        args += ["-read_intervals", "%+#1"]
    args += ["-i", name]
    native_json = json.loads(run(ffprobe, args, directory))
    streams = []
    for s in native_json["streams"]:
        streams.append({"index": s["index"], "role": s["codec_type"], "codec": s["codec_name"],
                        "rate": int(s["sample_rate"]) if "sample_rate" in s else None,
                        "channels": s.get("channels"), "track": s.get("tags", {}).get("title"),
                        "language": s.get("tags", {}).get("language"),
                        "default": s["disposition"]["default"] == 1,
                        "time_base": s["time_base"]})
    lookup = validate_inventory(streams)
    packets = []
    for p in native_json["packets"]:
        idx = p["stream_index"]
        native(idx in lookup, "PACKET_INDEX")
        scale = Fraction(lookup[idx]["time_base"]) * 1000
        pts = int(p["pts"]) * scale
        dur = int(p["duration"]) * scale
        digest = p["data_hash"].removeprefix("SHA256:").lower()
        native(pts.denominator == dur.denominator == 1 and dur > 0 and
               bool(re.fullmatch("[a-f0-9]{64}", digest)), "PACKET_STRUCTURE")
        packets.append({"index": idx, "pts_ms": int(pts), "duration_ms": int(dur),
                        "bytes": int(p["size"]), "sha": digest})
    return {"scope": sha((directory / name).read_bytes()), "inventory": streams,
            "packets": packets, "boundary": "PACKET_BUDGET" if prefix else "FULL_PACKET_SCAN"}


def validate_inventory(streams):
    lookup = {row["index"]: row for row in streams}
    require(len(lookup) == len(streams) and sorted(lookup) == list(range(len(streams))),
            "INVENTORY_IDENTITY")
    return lookup


def select(report, *, language="eng", track="target-main"):
    lookup = validate_inventory(report["inventory"])
    audio = [s for i, s in sorted(lookup.items()) if s["role"] == "audio"]
    candidates = [s for s in audio if s["language"] == language
                  and (track is None or s["track"] == track)
                  and s["codec"] == "pcm_s16le" and s["rate"] == 8000 and s["channels"] == 1]
    require(candidates, "NO_CANDIDATE")
    require(len(candidates) == 1, "AMBIGUOUS")
    chosen, = candidates
    return {"scope": report["scope"], "index": chosen["index"], "track": chosen["track"],
            "audio_ordinal": audio.index(chosen)}


def bind(report, ticket, *, index=None):
    require(report["scope"] == ticket["scope"], "WRONG_SCOPE")
    lookup = validate_inventory(report["inventory"])
    index = ticket["index"] if index is None else index
    row = lookup.get(index)
    require(row and row["role"] == "audio", "WRONG_ROLE")
    require(index == ticket["index"] and row["track"] == ticket["track"], "WRONG_TRACK")
    return index


def account(report, ticket, *, complete):
    index = bind(report, ticket)
    require(not complete or report["boundary"] == "FULL_PACKET_SCAN", "PREFIX_ONLY")
    selected = [p for p in report["packets"] if p["index"] == index]
    return selected, len(report["packets"]) - len(selected)


def prove_payload(packet_rows, expected):
    cursor = 0
    for row in packet_rows:
        size = row["bytes"]
        require(size > 0 and size % 2 == 0 and cursor + size <= len(expected),
                "PAYLOAD_MISMATCH")
        require(row["sha"] == sha(expected[cursor:cursor+size]), "PAYLOAD_MISMATCH")
        cursor += size
    require(cursor == len(expected), "PAYLOAD_MISMATCH")


def remux(ffmpeg, directory, input_name, index, output_name):
    run(ffmpeg, ["-nostdin", "-hide_banner", "-v", "error",
                 "-protocol_whitelist", "file", "-format_whitelist", "matroska",
                 "-i", input_name, "-map", f"0:{index}", "-c", "copy",
                 "-fflags", "+bitexact", "-f", "matroska", output_name], directory)


def case(ffmpeg, ffprobe, directory, name):
    report = inspect(ffprobe, directory, name)
    ticket = select(report)
    selected, other = account(report, ticket, complete=True)
    prove_payload(selected, audio_data(ticket["track"]))
    default, = [s["index"] for s in report["inventory"] if s["role"] == "audio"
                and s["default"]]
    output = "projected-" + name
    remux(ffmpeg, directory, name, bind(report, ticket), output)
    output_report = inspect(ffprobe, directory, output)
    prove_payload(output_report["packets"], audio_data(ticket["track"]))
    return {**report, "selection": ticket, "candidate_indices": [ticket["index"]],
            "default_index": default, "selected_count": len(selected), "other_count": other,
            "output_inventory": output_report["inventory"],
            "output_packets": output_report["packets"]}


def evidence(ffmpeg, ffprobe, directory):
    a = case(ffmpeg, ffprobe, directory, "a.mkv")
    b = case(ffmpeg, ffprobe, directory, "b.mkv")
    prefix = inspect(ffprobe, directory, "a.mkv", prefix=True)
    part, other = account(prefix, a["selection"], complete=False)
    return {"original": a, "reordered": b, "prefix": {**prefix,
            "selected_count": len(part), "other_count": other}}


def negative(ffprobe, directory, name):
    a = inspect(ffprobe, directory, "a.mkv")
    if name == "no-language":
        select(a, language="deu")
        return
    if name == "duplicate-language":
        select(a, track=None)
        return
    ticket = select(a)
    if name == "video-as-audio":
        bind(a, ticket, index=0)
    elif name == "stale-input":
        b = inspect(ffprobe, directory, "b.mkv")
        bind(b, ticket)
    elif name == "ordinal-as-index":
        bind(a, ticket, index=ticket["audio_ordinal"])
    elif name == "budget-as-eof":
        prefix = inspect(ffprobe, directory, "a.mkv", prefix=True)
        account(prefix, ticket, complete=True)
    elif name == "default-as-target":
        b = inspect(ffprobe, directory, "b.mkv")
        default, = [s["index"] for s in b["inventory"] if s["default"] and s["role"] == "audio"]
        bind(b, select(b), index=default)
    elif name == "equal-time-wrong-payload":
        alternate = [p for p in a["packets"] if p["index"] == 1]
        prove_payload(alternate, audio_data(ticket["track"]))
    elif name == "duplicate-index":
        broken = deepcopy(a)
        broken["inventory"][-1]["index"] = ticket["index"]
        select(broken)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NEGATIVES)
    args = parser.parse_args()
    executables = [shutil.which(x) for x in ("ffmpeg", "ffprobe")]
    if not all(executables):
        parser.exit(69, "MISSING ffmpeg or ffprobe; native selection was not tested\n")
    ffmpeg, ffprobe = [str(Path(x).resolve()) for x in executables]
    try:
        with tempfile.TemporaryDirectory(prefix="lv032-owned-") as name:
            directory = Path(name)
            create_inputs(directory)
            mux(ffmpeg, directory, "a.mkv", ORDER_A)
            if args.evidence or args.reject in ("default-as-target", "stale-input"):
                mux(ffmpeg, directory, "b.mkv", ORDER_B)
            if args.evidence:
                print(json.dumps(evidence(ffmpeg, ffprobe, directory), sort_keys=True,
                                 separators=(",", ":")))
                return 0
            try:
                negative(ffprobe, directory, args.reject)
            except Reject as exc:
                if str(exc) == NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241 + tuple(NEGATIVES).index(args.reject)
                raise
            parser.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Reject, ValueError, KeyError, RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
