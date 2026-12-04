#!/usr/bin/env python3
"""Native random seek on owned synthetic fixtures; no arbitrary media input."""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

LIMIT = 1024 * 1024
Q = (1200, 401, 0, 650, 399, 400, 801, 800, 1199, 1500, 1501, 1599, 1600, 1601, 1, -1, 1201)
SMALL_Q = (650, 1501, 1199, 1200, 1600, 1)
MS = 1000
STRIDE = 384


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def tool(name, *args):
    r = subprocess.run([name, "-v", "error", *args], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12, check=False)
    if r.returncode:
        raise RuntimeError(f"{name} returned {r.returncode}: "
                           + r.stderr.decode(errors="replace").strip())
    return r.stdout


def inp(p):
    return "-protocol_whitelist", "file", "-i", str(p)


def data(p):
    need(8 <= p.stat().st_size <= LIMIT, "owned_fixture_budget")
    return p.read_bytes()


def boxes(b):
    p, rows = 0, []
    while len(b) - p >= 8:
        n = int.from_bytes(b[p:p + 4], "big")
        k = b[p + 4:p + 8].decode("ascii")
        need(n >= 8, "unsupported_box_width")
        if n > len(b) - p:
            break
        rows.append((k, p, p + 8, p + n))
        p += n
    return rows, len(b) - p


def vint(b, p, end, id_=False):
    need(0 <= p < end <= len(b) and b[p] != 0, "bounded_ebml")
    width = 9 - b[p].bit_length()
    need(width <= end - p, "vint_width")
    x = int.from_bytes(b[p:p + width], "big")
    return (x if id_ else x & ((1 << (7 * width)) - 1)), p + width


def ebml(b, p, end):
    while p < end:
        start = p
        k, p = vint(b, p, end, True)
        size, at = vint(b, p, end)
        need(size <= end - at, "unexpected_ebml_extent")
        p = at + size
        yield k, start, at, p


def mkv_layout(b):
    top = list(ebml(b, 0, len(b)))
    need([r[0] for r in top] == [0x1A45DFA3, 0x18538067], "fixture_ebml_inventory")
    head, seg = top
    typ = [b[v:e].decode("ascii") for k, _, v, e in ebml(b, head[2], head[3]) if k == 0x4282]
    need(typ == ["matroska"], "fixture_matroska_doctype")
    elements = list(ebml(b, seg[2], seg[3]))
    cluster = [[p, d, e] for k, p, d, e in elements if k == 0x1F43B675]
    cues = [p for k, p, _, _ in elements if k == 0x1C53BB6B]
    need(len(cues) == 1 and cluster, "fixture_cues_and_clusters")
    return {"doctype": typ[0], "segment_data": seg[2], "clusters": cluster, "cues_offset": cues[0]}


def source_frames():
    return [bytes(32 + i * 9 + (x + 3*y) % 3 for y in range(16) for x in range(16))
            + b"\x80" * 128 for i in range(16)]


def make(root):
    y, m, k, f, p, r = (root / name for name in (
        "source.y4m", "full.mp4", "full.mkv", "fragments.mp4", "complete-prefix.mp4", "recovered.mp4"))
    raw = source_frames()
    y.write_bytes(b"YUV4MPEG2 W16 H16 F10:1 Ip A1:1 C420jpeg\n"
                  + b"".join(b"FRAME\n"+f for f in raw))
    stable = ("-fflags", "+bitexact", "-video_track_timescale", "10240")
    tool("ffmpeg", "-nostdin", *inp(y), "-map", "0:v:0", "-c:v", "libx264",
         "-qp", "0", "-preset", "ultrafast", "-g", "4", "-bf", "0", "-sc_threshold", "0",
         "-x264-params", "open-gop=0", "-threads:v", "1", *stable, "-movflags", "+faststart", str(m))
    tool("ffmpeg", "-nostdin", *inp(m), "-map", "0:v:0", "-c", "copy", "-fflags", "+bitexact",
         "-write_crc32", "0", "-cluster_time_limit", "300", str(k))
    tool("ffmpeg", "-nostdin", *inp(m), "-map", "0:v:0", "-c", "copy", *stable,
         "-movflags", "+empty_moov+frag_keyframe+default_base_moof", str(f))
    orig = data(f)
    rows, tail = boxes(orig)
    need(tail == 0 and [row[0] for row in rows] == ["ftyp","moov"] + ["moof","mdat"] * 4 + ["mfra"],
         "fixture_four_fragment_pairs")
    ends = [row[3] for row in rows if row[0] == "mdat"]
    visible = orig[:ends[2] + 7]
    retained, pending = boxes(visible)
    need(pending == 7 and [row[0] for row in retained] == ["ftyp","moov"] + ["moof","mdat"] * 3,
         "fixture_complete_pairs_in_visible_prefix")
    safe_end = retained[-1][3]
    # Native reads only the complete legal initialization + fragment pairs, not the pending bytes.
    with p.open("xb") as out:
        out.write(visible[:safe_end])
    tool("ffmpeg", "-nostdin", *inp(p), "-map", "0:v:0", "-c", "copy", *stable,
         "-movflags", "+faststart", str(r))
    return {"mp4": m, "mkv": k, "recovered": r}, raw, {
        "source_pairs": len(ends), "closed_pairs_used": (len(retained) - 2) // 2,
        "visible_bytes": len(visible), "safe_end": safe_end, "original_bytes": len(orig),
        "source_unchanged": orig == data(f), "unchecked_suffix_bytes": pending,
        "verified_prefix_sha256": sha(data(p)),
        "durability": "NOT_TESTED"}


def ffprobe(p, *options):
    return json.loads(tool("ffprobe", *options, "-of", "json", *inp(p)))


def stream_probe(p):
    z = ffprobe(p, "-show_streams", "-show_format", "-show_entries",
                "format=format_name,duration:stream=index,codec_type,codec_name,profile,pix_fmt,time_base")
    streams = z["streams"]
    need(len(streams) == 1 and streams[0]["codec_type"] == "video"
         and streams[0]["codec_name"] == "h264" and streams[0]["pix_fmt"] == "yuv420p",
         "expected_declared_video_only_profile")
    return z["format"], streams[0]


def packet_probe(p, intervals=None):
    opts = ("-read_intervals", intervals) if intervals else ()
    d = ffprobe(p, *opts, "-select_streams", "v:0", "-show_packets", "-show_data_hash", "sha256",
                "-show_entries", "packet=pts,dts,pos,size,flags,data_hash")
    return [{"pts": int(a["pts"]), "dts": int(a["dts"]), "pos": int(a["pos"]),
             "size": int(a["size"]), "key": "K" in a["flags"],
             "hash": a["data_hash"].split(":", 1)[1]} for a in d.get("packets", [])]


def time_ms(t, base):
    ms = t * base * MS
    need(ms.denominator == 1, "this_fixture_requires_exact_ms")
    return int(ms)


def sec_text(q):
    return f"{q//1000}.{q%1000:03d}"


def decode_rows(p, q=None, accurate=True):
    opts = () if q is None else (
        "-accurate_seek" if accurate else "-noaccurate_seek", "-ss", sec_text(q))
    cap = () if q is None else ("-frames:v", "1")
    z = tool("ffmpeg", "-nostdin", "-copyts", *opts, *inp(p), "-map", "0:v:0",
             *cap, "-pix_fmt", "yuv420p", "-c:v", "rawvideo", "-threads:v", "1",
             "-fps_mode", "passthrough", "-enc_time_base", "1:10240",
             "-f", "framehash", "-hash", "sha256", "pipe:1").decode("ascii")
    base, rows = None, []
    for line in z.splitlines():
        if line.startswith("#tb 0:"):
            base = Fraction(line.split(":", 1)[1].strip())
        elif line and not line.startswith("#"):
            row = line.split(",")
            need(len(row) == 6 and base is not None and int(row[0]) == 0
                 and int(row[4]) == STRIDE, "unexpected_framehash_shape")
            t, size, h = time_ms(int(row[2]), base), int(row[4]), row[5].strip()
            rows.append({"ms": t, "hash": h, "raw_bytes": size, "hash_time_base": str(base)})
    return rows


def match_target(rows, target):
    if target is None:
        return not rows
    return len(rows) == 1 and all(rows[0].get(k) == target[k] for k in ("ms", "hash", "raw_bytes"))


def check_layout(p, family, packets):
    b = data(p)
    if family == "mkv":
        k = mkv_layout(b)
        hits = all(sum(start < q["pos"] < end for start, _, end in k["clusters"]) == 1
                   for q in packets)
        need(hits, "native_packet_position_not_in_known_cluster")
        return k
    top, rem = boxes(b)
    need(rem == 0 and [r[0] for r in top] == ["ftyp","moov","free","mdat"], "flat_fixture_layout")
    _, _, left, right = top[-1]
    need(all(left <= q["pos"] and q["pos"] + q["size"] <= right
             and sha(b[q["pos"]:q["pos"]+q["size"]]) == q["hash"] for q in packets),
         "flat_direct_sample_range_certificate")
    return {"top_types": [r[0] for r in top], "moov_offset": top[1][1],
            "mdat_data": left, "mdat_end": right}


def inspect(p, family, expected, quick):
    fmt, stream = stream_probe(p)
    base = Fraction(stream["time_base"])
    end = len(expected) * 100
    duration = Fraction(fmt["duration"]) * MS
    need(duration == end, "fixture_native_duration")
    packets = packet_probe(p)
    series = decode_rows(p)
    need(len(series) == len(expected) == len(packets), "golden_frame_count")
    golden, by_pos = [], {}
    for i, (frame, packet, raw) in enumerate(zip(series, packets, expected)):
        need(frame["ms"] == time_ms(packet["pts"], base) == i * 100
             and packet["dts"] == packet["pts"] and frame["hash"] == sha(raw)
             and packet["key"] == (i % 4 == 0), "independent_golden_frame")
        golden.append(dict(frame, ordinal=i, marker=raw[0]))
        by_pos[packet["pos"]] = (i, packet)
    need(len(by_pos) == len(packets), "ambiguous_packet_position")
    out = {}
    for q in SMALL_Q if quick else Q:
        if not 0 <= q < end:
            out[str(q)] = {"status": "BEFORE_MEDIA" if q < 0 else "OUTSIDE_MEDIA",
                           "native_attempted": False, "target": None, "observed": None}
            continue
        entry = packet_probe(p, sec_text(q) + "%+#1")
        need(len(entry) == 1 and entry[0]["pos"] in by_pos, "lookup_one_known_packet")
        ordinal, full = by_pos[entry[0]["pos"]]
        need(full == entry[0] and full["key"], "entry_not_a_known_key_packet")
        landing = time_ms(full["pts"], base)
        target = next((r for r in golden if r["ms"] >= q), None)
        actual = decode_rows(p, q)
        need(landing <= q and match_target(actual, target), f"actual_seek_output_at:{family}:{q}")
        out[str(q)] = {"status": "VERIFIED" if target else "NO_FRAME_AT_OR_AFTER",
                       "native_attempted": True, "land_ms": landing,
                       "land_ticks": full["pts"], "land_pos": full["pos"], "land_ordinal": ordinal,
                       "land_hash": full["hash"], "target": target,
                       "observed": actual[0] if actual else None,
                       "overshoot_ms": target["ms"]-q if target else None}
    approximate = decode_rows(p, 650, accurate=False)
    need(match_target(approximate, golden[4]), "approximate_seek_witness")
    order = [800, 0, 401, 400] if end == 1200 else [1200, 0, 801, 400]
    shared = packet_probe(p, ",".join(sec_text(q) + "%+#1" for q in order))
    need(len(shared) == len(order) and all(by_pos.get(r["pos"], (None,None))[1] == r for r in shared),
         "same_open_probe_requests")
    return {"file_hash": sha(data(p)), "native_format": fmt["format_name"], "time_base": str(base),
            "layout": check_layout(p, family, packets), "profile": stream["profile"],
            "audio_tracks": 0, "runtime_device": "NOT_TESTED", "decoded_count": len(golden),
            "media_end_exclusive_ms": end, "native_duration_ms": int(duration),
            "key_ms": [time_ms(q["pts"], base) for q in packets if q["key"]],
            "golden": golden, "codec_packets": [r["hash"] for r in packets],
            "native_reposition": [time_ms(r["pts"], base) for r in shared],
            "native_approx_650": {"land_ms": out["650"]["land_ms"],
                                  "frame_ms": approximate[0]["ms"], "ordinal": 4},
            "request_order_ms": list(SMALL_Q if quick else Q), "requests": out}


def accept_contract(facts, digest, required_audio, raw_witness):
    if digest != facts["file_hash"]:
        return "WRONG_ARTIFACT"
    if required_audio and not facts["audio_tracks"]:
        return "SCOPE_REJECT_AUDIO_REQUIRED"
    if not raw_witness:
        return "UNVERIFIED_OUTPUT"
    return "VERIFIED_SINGLE_VIDEO_ONLY"


def evidence(quick=False):
    with tempfile.TemporaryDirectory(prefix="lv050-media-") as d:
        paths, raw, recovery = make(Path(d))
        a = {family: inspect(p, family, raw[:12] if family == "recovered" else raw, quick)
             for family, p in paths.items()}
    g = a["mp4"]
    return {"artifacts": a, "recovery": recovery,
            "paper_cases": {"missing_audio": accept_contract(g, g["file_hash"], True, True),
                            "metadata_only": accept_contract(g, g["file_hash"], False, False),
                            "stale_digest": accept_contract(a["mkv"], g["file_hash"], False, True)}}


NAMES = ("entry-is-target", "restore-at-keyframe", "clamp-to-last-picture", "duration-as-last-start",
         "container-pos-reused", "wrong-timebase", "timestamp-without-content", "same-picture-without-time",
         "source-duration-on-recovery", "missing-required-audio", "local-is-device")


def reject(name, d):
    x = d["artifacts"]
    m, k, r = x["mp4"], x["mkv"], x["recovered"]
    c, w = m["requests"]["650"], k["requests"]["650"]
    real = c["target"]
    wrong_picture = dict(real, hash=m["golden"][6]["hash"])
    wrong_time = dict(real, ms=600)
    rules = (
        (241, "LANDING_NOT_OUTPUT", c["land_ms"] != real["ms"]),
        (242, "NOACCURATE_SEEK_RETURNS_PREROLL", m["native_approx_650"]["frame_ms"] != real["ms"]),
        (243, "ABSENT_IS_NOT_LAST_FRAME", m["requests"]["1501"]["target"] is None
         and m["golden"][-1]["ms"] == 1500),
        (244, "RIGHT_BOUNDARY_EXCLUSIVE", m["media_end_exclusive_ms"] == 1600
         and m["requests"]["1600"]["status"] == "OUTSIDE_MEDIA"),
        (245, "INDEX_BELONGS_TO_ARTIFACT", c["land_pos"] != w["land_pos"]
         and c["land_hash"] == w["land_hash"] and d["paper_cases"]["stale_digest"] == "WRONG_ARTIFACT"),
        (246, "CONVERT_TICKS_BEFORE_COMPARING", c["land_ticks"] != w["land_ticks"]
         and c["land_ms"] == w["land_ms"]),
        (247, "TARGET_PAYLOAD_IDENTITY_REQUIRED", wrong_picture["ms"] == real["ms"]
         and not match_target([wrong_picture], real)),
        (248, "TARGET_TIMESTAMP_REQUIRED", wrong_time["hash"] == real["hash"]
         and not match_target([wrong_time], real)),
        (249, "RECOVERED_SCOPE_NOT_SOURCE", r["media_end_exclusive_ms"] == 1200
         and r["requests"]["1200"]["status"] == "OUTSIDE_MEDIA"
         and m["requests"]["1200"]["status"] == "VERIFIED"),
        (250, "VIDEO_PASSES_ONLY_DECLARED_SCOPE", d["paper_cases"]["missing_audio"]
         == "SCOPE_REJECT_AUDIO_REQUIRED"),
        (251, "ACTUAL_TARGET_NOT_TESTED", m["decoded_count"] == 16
         and m["runtime_device"] == "NOT_TESTED"),
    )
    code, why, witnessed = rules[NAMES.index(name)]
    need(witnessed, f"{name}: rejection not witnessed")
    print(f"{name}: {why}")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NAMES)
    args = ap.parse_args()
    if any(shutil.which(name) is None for name in ("ffmpeg", "ffprobe")):
        print("UNAVAILABLE: requires local ffmpeg and ffprobe", file=sys.stderr)
        return 69
    try:
        d = evidence(quick=args.reject is not None)
        if args.reject is not None:
            return reject(args.reject, d)
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return 0
    except (RuntimeError, ValueError, OSError, KeyError, IndexError, subprocess.SubprocessError) as e:
        print(f"UNVERIFIED: {e}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
