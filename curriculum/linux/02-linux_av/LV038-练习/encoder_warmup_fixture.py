"""LV038: local software encoding of our own tiny raw pixel blocks."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

FRAME_BYTES = 16*16
TARGET = 12
WARM = 4
NEGATIVES = {
    "pre-as-packet": "PACKET_WITNESS",
    "dummy-as-target": "WARMUP_IDENTITY",
    "old-session": "SESSION_SCOPE",
    "prefix-as-full": "TARGET_PREFIX",
    "mux-missing-tail": "MUX_COVERAGE",
    "same-count-duplicate": "OUTPUT_IDENTITY",
    "non-key-as-entry": "ENTRY_NOT_PROVED",
    "events-as-clock": "CLOCK_NOT_MEASURED",
    "first-as-tail": "TAIL_WITNESS",
    "rebuilt-as-retained": "CONTEXT_SCOPE",
}


class Reject(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Reject(why)


def native(ok, why):
    if not ok:
        raise RuntimeError(why)


def fixture(start, count):
    return bytes(32 + (4*x + 5*y + 3*k) % 140
                 for k in range(start, start+count) for y in range(16) for x in range(16))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def invoke(exe, args, directory):
    p = subprocess.run([exe, *args], cwd=directory, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=10, env=dict(os.environ, LC_ALL="C"),
                       check=False)
    native(p.returncode == 0 and not p.stderr.strip(),
           f"{Path(exe).name} {p.returncode}: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout


def scale_index(num, tb):
    q = Fraction(int(num)) * Fraction(tb) * 25
    native(q.denominator == 1, "FRAME_GRID")
    return int(q)


def native_run(ffmpeg, ffprobe, directory, session, warm, target, target_count):
    run = directory / session
    run.mkdir()
    combined = warm + target[:target_count*FRAME_BYTES]
    warm_count = len(warm)//FRAME_BYTES
    n = warm_count + target_count
    native(0 < n <= 16 and len(combined) == n*FRAME_BYTES, "FIXTURE_SHAPE")
    (run/"owned.gray").write_bytes(combined)
    invoke(ffmpeg, ["-v", "error", "-nostdin", "-protocol_whitelist", "file",
                   "-f", "rawvideo", "-pixel_format", "gray", "-video_size", "16x16",
                   "-framerate", "25", "-i", "owned.gray", "-map", "0:v:0",
                   "-fps_mode", "passthrough", "-enc_time_base", "1:25", "-threads", "1",
                   "-c:v", "mpeg2video", "-pix_fmt", "yuv420p", "-bf", "2", "-g", "12",
                   "-q:v", "4", "-flags:v", "+bitexact",
                   "-stats_enc_pre", "hooks.log", "-stats_enc_pre_fmt", "PRE {n} {pts} {tb}",
                   "-stats_enc_post", "hooks.log", "-stats_enc_post_fmt",
                   "POST {n} {pts} {tb} {size}",
                   "-fflags", "+bitexact", "-f", "matroska", "owned.mkv"], run)
    views = []
    pre_seen = post_seen = 0
    for line in (run/"hooks.log").read_text(encoding="ascii").splitlines():
        stage, ordinal, pts, tb, *remaining = line.split()
        pos = scale_index(pts, tb)
        native(0 <= pos < n, "PACKET_POSITION")
        event = {"stage": stage, "pts_frame": pos, "session": session,
                 "role": "warmup" if pos < warm_count else "target", "ordinal": int(ordinal)}
        if stage == "PRE":
            native(not remaining and int(ordinal) == pre_seen and pos == pre_seen, "PRE_TRACK")
            pre_seen += 1
        else:
            native(stage == "POST" and len(remaining) == 1 and int(ordinal) == post_seen,
                   "POST_TRACK")
            event["bytes"] = int(remaining[0])
            event["pre_seen"] = pre_seen
            post_seen += 1
        views.append(event)
    native(pre_seen == post_seen == n, "NATIVE_EVENT_COUNT")
    encoded = run/"owned.mkv"
    native(0 < encoded.stat().st_size < 65536, "FIXTURE_OUTPUT_SIZE")
    raw = invoke(ffprobe, ["-v", "error", "-protocol_whitelist", "file",
                           "-format_whitelist", "matroska", "-show_packets",
                           "-show_data_hash", "sha256",
                           "-show_entries", "stream=index,time_base:packet=stream_index,pts,flags,size,data_hash",
                           "-of", "json", "-i", "owned.mkv"], run)
    p = json.loads(raw)
    stream, = p["streams"]
    mx = []
    for packet in p["packets"]:
        native(packet["stream_index"] == stream["index"] == 0, "READBACK_SCOPE")
        pos = scale_index(packet["pts"], stream["time_base"])
        mx.append({"pts_frame": pos, "bytes": int(packet["size"]),
                   "key": "K" in packet["flags"], "sha": packet["data_hash"]})
    return {"views": views, "mux_packets": mx, "session": session,
            "target_input_count": target_count, "warmup_count": warm_count,
            "requested_target": TARGET, "raw_target_sha256": sha(target),
            "used_target_sha256": sha(target[:target_count*FRAME_BYTES]),
            "raw_all_sha256": sha(combined), "container_reopened": True,
            "measured_wall_clock": False}


def first_packet(report, witness, *, key_required=False):
    require(witness["session"] == report["session"], "SESSION_SCOPE")
    require(witness["stage"] == "POST", "PACKET_WITNESS")
    require(witness["role"] == "target", "WARMUP_IDENTITY")
    rows = [m for m in report["mux_packets"] if m["pts_frame"] == witness["pts_frame"]]
    require(len(rows) == 1 and rows[0]["bytes"] == witness["bytes"], "MUX_COVERAGE")
    if key_required:
        require(rows[0]["key"], "ENTRY_NOT_PROVED")
    return rows[0]


def audit(report, *, complete=False):
    v = report["views"]
    post = [e for e in v if e["stage"] == "POST"]
    pre = [e for e in v if e["stage"] == "PRE"]
    require(all(e["session"] == report["session"] for e in v), "SESSION_SCOPE")
    n = report["target_input_count"] + report["warmup_count"]
    require([e["pts_frame"] for e in pre] == list(range(n)), "INPUT_IDENTITY")
    require(sorted(e["pts_frame"] for e in post) == list(range(n)), "OUTPUT_IDENTITY")
    want = [(e["pts_frame"], e["bytes"]) for e in post]
    found = [(e["pts_frame"], e["bytes"]) for e in report["mux_packets"]]
    require(found == want and report["container_reopened"], "MUX_COVERAGE")
    if complete:
        require(report["target_input_count"] == report["requested_target"], "TARGET_PREFIX")
        require(report["tail_witness"], "TAIL_WITNESS")


def evidence(ffmpeg, ffprobe, directory, keys):
    warm = fixture(0, WARM)
    target = fixture(WARM, TARGET)
    results = {}
    for key in keys:
        prep = None
        if key == "isolated":
            r = native_run(ffmpeg, ffprobe, directory, "primer", warm, target, 0)
            audit(r)
            prep = {"session": r["session"], "frames": len(r["mux_packets"]),
                    "raw_sha256": r["raw_all_sha256"]}
        report = native_run(ffmpeg, ffprobe, directory, key,
                            warm if key == "same_session" else b"", target,
                            2 if key == "prefix" else TARGET)
        v = report["views"]
        post = [e for e in v if e["stage"] == "POST"]
        chosen = next(e for e in post if e["role"] == "target")
        last_pre = max(i for i, e in enumerate(v) if e["stage"] == "PRE")
        after = sum(e["stage"] == "POST" for e in v[last_pre+1:])
        report.update(first_target_packet=first_packet(report, chosen),
                      first_target_after_pre=chosen["pre_seen"],
                      first_global_after_pre=post[0]["pre_seen"],
                      first_global_role=post[0]["role"],
                      earliest_target_pts=report["warmup_count"],
                      mux_target_count=sum(e["role"] == "target" for e in post),
                      after_last_pre=after, tail_witness=after>0,
                      normal_complete=key != "prefix", warm_run_separate=prep)
        audit(report, complete=report["normal_complete"])
        results[key] = report
    return results


def negative(ffmpeg, ffprobe, directory, name):
    if name == "old-session":
        rows = evidence(ffmpeg, ffprobe, directory, ("cold","prefix"))
        w = next(e for e in rows["prefix"]["views"] if e["stage"] == "POST")
        first_packet(rows["cold"], w)
        return
    key = {"dummy-as-target":"same_session","non-key-as-entry":"same_session",
           "prefix-as-full":"prefix","rebuilt-as-retained":"isolated"}.get(name,"cold")
    r = evidence(ffmpeg, ffprobe, directory, (key,))[key]
    if name == "pre-as-packet":
        first_packet(r, r["views"][0])
    elif name == "dummy-as-target":
        first_packet(r, next(e for e in r["views"] if e["stage"]=="POST"))
    elif name == "non-key-as-entry":
        e = next(e for e in r["views"] if e["stage"]=="POST" and e["role"]=="target")
        first_packet(r,e,key_required=True)
    elif name == "prefix-as-full":
        audit(r,complete=True)
    elif name == "mux-missing-tail":
        del r["mux_packets"][-1]
        audit(r,complete=True)
    elif name == "same-count-duplicate":
        post = [e for e in r["views"] if e["stage"]=="POST"]
        post[-1]["pts_frame"] = post[-2]["pts_frame"]
        audit(r,complete=True)
    elif name == "events-as-clock":
        require(r["measured_wall_clock"], "CLOCK_NOT_MEASURED")
    elif name == "first-as-tail":
        r["tail_witness"] = False
        audit(r,complete=True)
    elif name == "rebuilt-as-retained":
        require(r["session"] == r["warm_run_separate"]["session"], "CONTEXT_SCOPE")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NEGATIVES)
    args = p.parse_args()
    ffmpeg, ffprobe = (shutil.which(k) for k in ("ffmpeg","ffprobe"))
    if not ffmpeg or not ffprobe:
        p.exit(69, "NATIVE UNAVAILABLE (not verified): need ffmpeg and ffprobe\n")
    ffmpeg, ffprobe = str(Path(ffmpeg).resolve()), str(Path(ffprobe).resolve())
    try:
        with tempfile.TemporaryDirectory(prefix="lv038-owned-") as temp:
            directory = Path(temp)
            if args.evidence:
                print(json.dumps(evidence(ffmpeg,ffprobe,directory,
                                          ("cold","same_session","isolated","prefix")),
                                 sort_keys=True,separators=(",",":")))
                return 0
            try:
                negative(ffmpeg, ffprobe, directory, args.reject)
            except Reject as exc:
                if str(exc) == NEGATIVES[args.reject]:
                    print(f"REJECT {args.reject} {exc}")
                    return 241 + tuple(NEGATIVES).index(args.reject)
                raise
            p.exit(1, f"UNEXPECTED ACCEPT {args.reject}\n")
    except (Reject, RuntimeError, OSError, ValueError, KeyError, StopIteration,
            subprocess.TimeoutExpired) as exc:
        p.exit(70, f"EXPERIMENT ERROR {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
