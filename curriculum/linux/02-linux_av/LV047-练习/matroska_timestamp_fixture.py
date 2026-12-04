#!/usr/bin/env python3
"""Inspect clocks of two small self-generated Matroska files, not arbitrary media."""
import argparse
from collections import namedtuple
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

Element = namedtuple("Element", "id start data end")
IDS = {
    "Segment": 0x18538067, "Info": 0x1549A966, "TimestampScale": 0x2AD7B1,
    "Tracks": 0x1654AE6B, "TrackEntry": 0xAE, "TrackNumber": 0xD7,
    "TrackTimestampScale": 0x23314F, "CodecDelay": 0x56AA, "ContentEncodings": 0x6D80,
    "Cluster": 0x1F43B675, "Timestamp": 0xE7, "SimpleBlock": 0xA3, "BlockGroup": 0xA0,
    "Cues": 0x1C53BB6B, "CuePoint": 0xBB, "CueTime": 0xB3, "CueTrackPositions": 0xB7,
    "CueTrack": 0xF7, "CueClusterPosition": 0xF1, "CueRelativePosition": 0xF0,
}
LIMIT = 1024 * 1024
NS = 1_000_000_000


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tool(name, *args):
    r = subprocess.run([name, "-v", "error", *args], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12, check=False)
    if r.returncode:
        raise RuntimeError(f"{name} returned {r.returncode}: "
                           + r.stderr.decode(errors="replace").strip())
    return r.stdout


def input_args(p):
    return "-protocol_whitelist", "file", "-i", str(p)


def make(root):
    yuv, wide, tight = [root / s for s in ("own.y4m", "wide.mkv", "tight.mkv")]
    header = b"YUV4MPEG2 W16 H16 F10:1 Ip A1:1 C420jpeg\n"
    frames = [b"FRAME\n" + bytes([36 + 7 * i]) * 256 + b"\x80" * 128 for i in range(12)]
    yuv.write_bytes(header + b"".join(frames))
    tool("ffmpeg", "-nostdin", *input_args(yuv), "-map", "0:v:0", "-c:v", "mpeg4",
         "-bf", "0", "-g", "4", "-sc_threshold", "10000000", "-force_key_frames", "0,0.4,0.8",
         "-threads:v", "1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-write_crc32", "0",
         "-cluster_time_limit", "5000", "-cluster_size_limit", "65536", str(wide))
    tool("ffmpeg", "-nostdin", *input_args(wide), "-map", "0:v:0", "-c:v", "copy",
         "-fflags", "+bitexact", "-write_crc32", "0", "-cluster_time_limit", "180",
         "-cluster_size_limit", "65536", "-cues_to_front", "1", str(tight))
    return wide, tight


def vint(b, pos, end, role):
    need(0 <= pos < end <= len(b) and b[pos] != 0, "missing_vint")
    mask, size = 0x80, 1
    while not (b[pos] & mask):
        mask >>= 1
        size += 1
    need(size <= end - pos and (role != "id" or size <= 4), "vint_span")
    raw = int.from_bytes(b[pos:pos + size], "big")
    if role == "id":
        return raw, pos + size
    value = raw & ((1 << (7 * size)) - 1)
    need(role != "size" or value != (1 << (7 * size)) - 1, "unknown_size_outside_lab")
    return value, pos + size


def elements(b, left, right):
    while left < right:
        id_, p = vint(b, left, right, "id")
        size, data = vint(b, p, right, "size")
        need(size <= right - data, "element_outside_parent")
        end = data + size
        yield Element(id_, left, data, end)
        left = end


def children(b, node):
    return list(elements(b, node.data, node.end))


def item(rows, name, optional=False):
    hits = [r for r in rows if r.id == IDS[name]]
    need(len(hits) == 1 or (optional and not hits), f"not_exactly_one:{name}")
    return hits[0] if hits else None


def uint(b, e, default=None):
    if e is None:
        return default
    need(1 <= e.end - e.data <= 8, "uint_width")
    return int.from_bytes(b[e.data:e.end], "big")


def track_scale(b, e):
    if e is None:
        return Fraction(1)
    width = e.end - e.data
    need(width in (4, 8), "track_scale_width")
    return Fraction(struct.unpack(">f" if width == 4 else ">d", b[e.data:e.end])[0])


def signed_local(b):
    need(len(b) == 2, "block_relative_width")
    return int.from_bytes(b, "big", signed=True)


def pts_ns(cluster, rel, multiplier, scale, delay):
    return (cluster + rel * multiplier) * scale - delay


def native_view(p):
    z = json.loads(tool("ffprobe", "-select_streams", "v:0", "-show_streams", "-show_packets",
                        "-show_data_hash", "sha256", "-show_entries",
                        "stream=time_base:packet=pts,dts,pos,size,flags,data_hash", "-of", "json",
                        *input_args(p)))
    need(len(z["streams"]) == 1, "probe_stream_count")
    return z["streams"][0]["time_base"], z["packets"]


def scan(p):
    need(0 < p.stat().st_size <= LIMIT, "small_owned_file_only")
    b = p.read_bytes()
    s = item(elements(b, 0, len(b)), "Segment")
    nodes = children(b, s)
    info = children(b, item(nodes, "Info"))
    scale_field = item(info, "TimestampScale", optional=True)
    scale = uint(b, scale_field, 1_000_000)
    tr = children(b, item(children(b, item(nodes, "Tracks")), "TrackEntry"))
    track_num = uint(b, item(tr, "TrackNumber"))
    m = track_scale(b, item(tr, "TrackTimestampScale", optional=True))
    delay = uint(b, item(tr, "CodecDelay", optional=True), 0)
    need(scale > 0 and m == 1 and delay == 0 and not item(tr, "ContentEncodings", optional=True),
         "native_fixture_profile")
    clusters, blocks = [], []
    for c in [r for r in nodes if r.id == IDS["Cluster"]]:
        ck = children(b, c)
        ts = uint(b, item(ck, "Timestamp"))
        clusters.append({"offset": c.start, "data_offset": c.data,
                         "end": c.end, "timestamp": ts})
        need(not any(x.id == IDS["BlockGroup"] for x in ck), "block_group_outside_profile")
        for sb in [x for x in ck if x.id == IDS["SimpleBlock"]]:
            number, pos = vint(b, sb.data, sb.end, "track")
            need(number == track_num and sb.end - pos >= 4, "block_track_or_header")
            raw_tick = b[pos:pos + 2]
            rel = signed_local(raw_tick)
            flags = b[pos + 2]
            need(not (flags & 0x06), "lacing_outside_profile")
            payload = pos + 3
            instant = pts_ns(ts, rel, m, scale, delay)
            need(instant >= 0 and instant.denominator == 1, "native_ns_profile")
            blocks.append({"ordinal": len(blocks), "track": number,
                           "cluster_offset": c.start, "cluster_data_offset": c.data,
                           "cluster_tick": ts, "local_tick": rel, "local_bytes": raw_tick.hex(),
                           "timestamp_ns": int(instant), "block_offset": sb.start,
                           "block_data_offset": sb.data, "codec_offset": payload, "end": sb.end,
                           "key": bool(flags & 0x80), "hash": sha(b[payload:sb.end])})
    native_base, pk = native_view(p)
    need(len(blocks) == 12 == len(pk), "packet_or_block_count")
    q = Fraction(native_base)
    for row, packet in zip(blocks, pk):
        native_pos = int(packet["pos"])
        native_pts = int(packet["pts"])
        native_dts = int(packet["dts"])
        need(row["timestamp_ns"] == native_pts * q * NS, "native_pts_mismatch")
        need(row["block_data_offset"] == native_pos
             and row["end"] - row["codec_offset"] == int(packet["size"])
             and row["hash"] == packet["data_hash"].split(":", 1)[1]
             and row["key"] == ("K" in packet["flags"]), "native_range_or_content_mismatch")
        row.update(native_pos=native_pos, native_pts=native_pts, native_dts=native_dts)
    cu = item(nodes, "Cues")
    cue_rows = []
    for cp in children(b, cu):
        if cp.id != IDS["CuePoint"]:
            continue
        point = children(b, cp)
        tick = uint(b, item(point, "CueTime"))
        ctp = children(b, item(point, "CueTrackPositions"))
        track = uint(b, item(ctp, "CueTrack"))
        cpos = uint(b, item(ctp, "CueClusterPosition"))
        inside = uint(b, item(ctp, "CueRelativePosition"))
        c = [c for c in clusters if c["offset"] == s.data + cpos]
        need(len(c) == 1, "cue_cluster_base")
        hit = c[0]["data_offset"] + inside
        rows = [r for r in blocks if r["block_offset"] == hit and r["track"] == track
                and r["timestamp_ns"] == tick * scale and r["key"]]
        need(len(rows) == 1, "cue_block_base")
        cue_rows.append({"cue_time": tick, "cue_track": track, "cluster_segment_pos": cpos,
                         "relative_pos": inside, "cluster_offset": c[0]["offset"],
                         "resolved_block_offset": hit, "block_ordinal": rows[0]["ordinal"]})
    t = 650_000_000
    before = [c for c in cue_rows if c["cue_time"] * scale <= t and c["cue_track"] == track_num]
    need(before, "no_previous_cue")
    chosen = max(before, key=lambda c: c["cue_time"])
    subsequent = [r for r in blocks if r["ordinal"] >= chosen["block_ordinal"]
                  and r["timestamp_ns"] >= t and r["track"] == track_num]
    need(subsequent, "no_block_at_or_after")
    target = min(subsequent, key=lambda r: (r["timestamp_ns"], r["ordinal"]))
    return {"file_sha256": sha(b), "segment_id_offset": s.start, "segment_data_offset": s.data,
            "scale_ns": scale, "scale_declared": scale_field is not None, "native_base": native_base,
            "track_number": track_num, "track_scale": str(m), "codec_delay_ns": delay,
            "clusters": clusters, "blocks": blocks, "cues_offset": cu.start, "cues": cue_rows,
            "lookup": {"target_ns": t, "cue_time": chosen["cue_time"], "ordinal": target["ordinal"],
                       "block_ns": target["timestamp_ns"], "element_offset": target["block_offset"],
                       "native_pos": target["native_pos"]}}


def arithmetic_model():
    raw = bytes.fromhex("fff4")
    rel = signed_local(raw)
    r = Fraction(3, 2)
    case = {"cluster": 700, "local": rel, "unsigned": int.from_bytes(raw, "big"),
            "track_scale": str(r), "scale_ns": 500_000, "codec_delay_ns": 2_000_000,
            "pts_ns": int(pts_ns(700, rel, r, 500_000, 2_000_000))}
    checked = 0
    for c in (0, 700, 32768, 65536):
        for local in (-32768, -12, 0, 17, 32767):
            for rate, denom in ((1, 2), (1, 1), (3, 2)):
                for s in (1, 500_000, 1_000_000, 2_000_000):
                    for delay in (0, 1, 2_000_000, 50_000_000, 100_000_000):
                        reference_num = c * denom * s + local * rate * s - delay * denom
                        result = pts_ns(c, local, Fraction(rate, denom), s, delay)
                        need(result * denom == reference_num, "exact_model_mismatch")
                        checked += 1
    return {"negative_relative": case, "exact_cases": checked}


def evidence():
    with tempfile.TemporaryDirectory(prefix="lv047-media-") as d:
        paths = make(Path(d))
        wide, tight = (scan(p) for p in paths)
    return {"wide": wide, "tight": tight, "model": arithmetic_model()}


NAMES = ("local-is-global", "cluster-is-frame", "stale-byte", "segment-header-base",
         "wrong-relative-base", "cue-is-target", "cue-is-ns", "unsigned-local",
         "scale-whole-sum", "drop-delay", "pos-is-codec")


def reject(name, d):
    w, t, m = d["wide"], d["tight"], d["model"]["negative_relative"]
    first = t["blocks"][0]
    other = next(row for row in t["blocks"][1:] if row["local_tick"] == first["local_tick"])
    c = w["cues"][1]
    entry = w["blocks"][c["block_ordinal"]]
    c0 = m["cluster"]
    rel = m["local"]
    r = Fraction(m["track_scale"])
    s, delay = m["scale_ns"], m["codec_delay_ns"]
    rules = (
        (241, "CLUSTER_ORIGIN_REQUIRED", first["timestamp_ns"] != other["timestamp_ns"]),
        (242, "BLOCK_OFFSET_REQUIRED", any(b["local_tick"] and b["timestamp_ns"] !=
                                           b["cluster_tick"] * w["scale_ns"] for b in w["blocks"])),
        (243, "POSITION_BELONGS_TO_ARTIFACT", w["lookup"]["element_offset"] !=
         t["lookup"]["element_offset"] and w["blocks"][7]["hash"] == t["blocks"][7]["hash"]),
        (244, "USE_SEGMENT_DATA_ORIGIN", c["cluster_offset"] !=
         w["segment_id_offset"] + c["cluster_segment_pos"]),
        (245, "USE_CLUSTER_DATA_ORIGIN", entry["block_offset"] !=
         entry["cluster_offset"] + c["relative_pos"]),
        (246, "ACCESS_POINT_NOT_TARGET", c["block_ordinal"] != w["lookup"]["ordinal"]),
        (247, "CUE_USES_SEGMENT_TICKS", c["cue_time"] != entry["timestamp_ns"]),
        (248, "SIGNED_BLOCK_RELATIVE", m["pts_ns"] != pts_ns(c0, m["unsigned"], r, s, delay)),
        (249, "TRACK_SCALE_ONLY_LOCAL", m["pts_ns"] != (c0 + rel) * r * s - delay),
        (250, "NANOSECOND_DELAY_REQUIRED", m["pts_ns"] != pts_ns(c0, rel, r, s, 0)),
        (251, "PACKET_POS_NOT_CODEC_START", entry["native_pos"] != entry["codec_offset"]),
    )
    code, reason, witness = rules[NAMES.index(name)]
    need(witness, f"{name}: no rejection witness")
    print(f"{name}: {reason}")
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
        d = evidence()
        if args.reject:
            return reject(args.reject, d)
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, StopIteration,
            subprocess.SubprocessError) as e:
        print(f"UNVERIFIED: {e}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
