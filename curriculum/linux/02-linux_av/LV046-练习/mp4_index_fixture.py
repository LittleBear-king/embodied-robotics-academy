#!/usr/bin/env python3
"""Inspect only short legal flat MP4s created here; not a general MP4 reader."""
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

Box = namedtuple("Box", "kind start payload end")
LIMIT = 1024 * 1024


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tool(name, *args):
    r = subprocess.run([name, "-v", "error", *args], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"{name} returned {r.returncode}: "
                           + r.stderr.decode(errors="replace").strip())
    return r.stdout


def input_args(p):
    return "-protocol_whitelist", "file", "-i", str(p)


def make(root):
    yuv, pcm = root / "blocks.y4m", root / "blocks.pcm"
    tail, fast, frag = (root / f"{key}.mp4" for key in ("tail", "fast", "fragment"))
    frame = lambda i: b"FRAME\n" + bytes([36 + 7 * i]) * 256 + b"\x80" * 128
    yuv.write_bytes(b"YUV4MPEG2 W16 H16 F10:1 Ip A1:1 C420jpeg\n"
                    + b"".join(frame(i) for i in range(12)))
    pcm.write_bytes(struct.pack("<19200h", *(2800 if i % 16 < 8 else -2800
                                             for i in range(19200))))
    tool("ffmpeg", "-nostdin", *input_args(yuv), "-f", "s16le", "-ar", "16000", "-ac", "1",
         *input_args(pcm), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "mpeg4", "-bf", "0",
         "-g", "4", "-sc_threshold", "10000000", "-force_key_frames", "0,0.4,0.8",
         "-c:a", "aac", "-b:a", "64k", "-fflags", "+bitexact", "-flags:v", "+bitexact",
         "-threads:v", "1", "-threads:a", "1", "-video_track_timescale", "10240", str(tail))
    tool("ffmpeg", "-nostdin", *input_args(tail), "-map", "0", "-c", "copy",
         "-fflags", "+bitexact", "-video_track_timescale", "10240",
         "-movflags", "+faststart", str(fast))
    tool("ffmpeg", "-nostdin", *input_args(tail), "-map", "0:v:0", "-c", "copy",
         "-fflags", "+bitexact", "-video_track_timescale", "10240",
         "-movflags", "+empty_moov+frag_keyframe+default_base_moof", str(frag))
    return tail, fast, frag


def uint(b, pos, width, end):
    need(0 <= pos <= end <= len(b) and 0 < width <= end - pos, "field_outside_box")
    return int.from_bytes(b[pos:pos + width], "big")


def boxes(b, left, right):
    while left < right:
        size = uint(b, left, 4, right)
        kind = b[left + 4:left + 8].decode("ascii")
        need(len(kind) == 4, "short_box_type")
        header = 8
        if size == 1:
            header = 16
            size = uint(b, left + 8, 8, right)
        elif size == 0:
            size = right - left
        need(header <= size <= right - left, f"box_span:{kind}")
        yield Box(kind, left, left + header, left + size)
        left += size


def one(bs, kind):
    hits = [x for x in bs if x.kind == kind]
    need(len(hits) == 1, f"not_exactly_one:{kind}")
    return hits[0]


def children(b, parent):
    return list(boxes(b, parent.payload, parent.end))


def full(b, item):
    need(uint(b, item.payload, 4, item.end) == 0, f"unsupported_full_box:{item.kind}")
    return item.payload + 4


def table(b, item, widths):
    p = full(b, item)
    count = uint(b, p, 4, item.end)
    p += 4
    need(count <= 128 and count * sum(widths) == item.end - p, f"table_shape:{item.kind}")
    entries = []
    for _ in range(count):
        row = []
        for w in widths:
            row.append(uint(b, p, w, item.end))
            p += w
        entries.append(row)
    return entries


def sizes_of(b, stsz):
    p = full(b, stsz)
    fixed = uint(b, p, 4, stsz.end)
    n = uint(b, p + 4, 4, stsz.end)
    p += 8
    need(0 < n <= 128 and stsz.end - p == (0 if fixed else 4 * n), "stsz_shape")
    values = [fixed] * n if fixed else [uint(b, p + 4 * i, 4, stsz.end) for i in range(n)]
    need(all(values), "empty_sample_outside_profile")
    return fixed, values


def packet_view(path, selector, scale=None):
    raw = tool("ffprobe", "-select_streams", selector, "-show_packets", "-show_streams",
               "-show_data_hash", "sha256", "-show_entries",
               "packet=pts,dts,pos,size,flags,data_hash:stream=index,time_base",
               "-of", "json", *input_args(path))
    d = json.loads(raw)
    ss = d["streams"]
    need(len(ss) == 1 and (scale is None or Fraction(ss[0]["time_base"]) == Fraction(1, scale)),
         "native_stream_base")
    return d["packets"], ss[0]


def read_fixture(p):
    need(8 <= p.stat().st_size <= LIMIT, "outside_small_fixture_budget")
    b = p.read_bytes()
    return b, list(boxes(b, 0, len(b)))


def read_track(b, trak, mdats, path):
    media = children(b, one(children(b, trak), "mdia"))
    hd = one(media, "hdlr")
    need(hd.end - hd.payload >= 12, "hdlr_header")
    handler = b[hd.payload + 8:hd.payload + 12]
    need(handler in (b"vide", b"soun"), "wrong_handler")
    media_kind, selector = ("video", "v:0") if handler == b"vide" else ("audio", "a:0")
    h = one(media, "mdhd")
    version = uint(b, h.payload, 1, h.end)
    need(version in (0, 1), "mdhd_version")
    scale = uint(b, h.payload + (12 if version == 0 else 20), 4, h.end)
    need(scale > 0, "zero_media_timescale")
    stbl = one(children(b, one(media, "minf")), "stbl")
    stb = children(b, stbl)
    kinds = {x.kind for x in stb}
    need(not (kinds & {"ctts", "stz2"}), "restricted_flat_profile")
    offsets = [x for x in stb if x.kind in ("stco", "co64")]
    need(len(offsets) == 1, "offset_discriminator")
    offset_box = offsets[0]
    offsets = [x[0] for x in table(b, offset_box, (4 if offset_box.kind == "stco" else 8,))]
    stsd = one(stb, "stsd")
    descs = uint(b, full(b, stsd), 4, stsd.end)
    stsc = table(b, one(stb, "stsc"), (4, 4, 4))
    stts = table(b, one(stb, "stts"), (4, 4))
    fixed, sz = sizes_of(b, one(stb, "stsz"))
    sync = [r[0] for r in table(b, one(stb, "stss"), (4,))] if "stss" in kinds else None
    need(offsets and stsc and stsc[0][0] == 1, "empty_or_missing_first_run")
    need([r[0] for r in stsc] == sorted({r[0] for r in stsc})
         and all(1 <= c <= len(offsets) and 1 <= n <= len(sz) and 1 <= d <= descs
                 for c, n, d in stsc), "invalid_run_assignment")
    need(stts and sum(n for n, _ in stts) == len(sz)
         and all(n > 0 and dt > 0 for n, dt in stts), "decode_schedule_count")
    need(sync is None or (sync == sorted(set(sync)) and all(1 <= n <= len(sz) for n in sync)),
         "sync_sample_list")
    dt = [delta for n, delta in stts for _ in range(n)]
    rows, current, clock = [], 0, 0
    for c, base in enumerate(offsets, 1):
        if current + 1 < len(stsc) and stsc[current + 1][0] == c:
            current += 1
        _, count, desc = stsc[current]
        cursor = base
        for j in range(count):
            i = len(rows)
            need(i < len(sz), "too_many_chunk_samples")
            n = sz[i]
            need(sum(m.payload <= cursor and cursor + n <= m.end for m in mdats) == 1,
                 "sample_outside_mdat_payload")
            rows.append({"n": i + 1, "chunk": c, "within_chunk": j, "chunk_pos": base,
                         "description_index": desc, "pos": cursor, "size": n, "media_dts": clock,
                         "duration_ticks": dt[i], "hash": sha(b[cursor:cursor + n])})
            cursor += n
            clock += dt[i]
    need(len(rows) == len(sz), "too_few_chunk_samples")
    packets, stream = packet_view(path, selector, scale)
    need(len(packets) == len(rows), "native_packet_count")
    native_zero = int(packets[0]["dts"])
    for row, pk in zip(rows, packets):
        need(row["pos"] == int(pk["pos"]) and row["size"] == int(pk["size"])
             and row["hash"] == pk["data_hash"].split(":", 1)[1], "native_range_or_payload")
        need(int(pk["dts"]) - native_zero == row["media_dts"], "native_dts_relative")
        if sync is not None:
            need(("K" in pk["flags"]) == (row["n"] in sync), "native_sync_disagrees")
        row.update(pts=int(pk["pts"]), dts=int(pk["dts"]))
    return media_kind, {"stbl_start": stbl.start, "timescale": scale,
                        "native_stream_index": stream["index"], "native_time_base": stream["time_base"],
                        "offset_type": offset_box.kind, "offset_table_start": offset_box.start,
                        "offsets": offsets, "stsc": stsc, "stts": stts, "stss": sync,
                        "stsz_fixed": fixed, "matched": len(rows), "samples": rows}


def lookup_650(video):
    ticks = Fraction(65, 100) * video["timescale"]
    need(ticks.denominator == 1 and video["stss"] is not None
         and all(r["pts"] == r["dts"] == r["media_dts"] for r in video["samples"]),
         "lookup_only_zero_origin_no_composition_reorder")
    matches = [r for r in video["samples"] if r["media_dts"] <= ticks <
               r["media_dts"] + r["duration_ticks"]]
    need(len(matches) == 1, "not_one_covered_interval")
    target = matches[0]
    sync = [i for i in video["stss"] if i <= target["n"]]
    need(sync, "no_prefix_sync_point")
    access = video["samples"][sync[-1] - 1]
    return {"time_ticks": int(ticks), "containing_sample": target["n"], "containing_pos": target["pos"],
            "access_candidate": access["n"], "access_candidate_pos": access["pos"]}


def scan_flat(path):
    b, top = read_fixture(path)
    need(not any(x.kind == "moof" for x in top), "fragment_not_flat")
    moov = one(top, "moov")
    mdats = [x for x in top if x.kind == "mdat"]
    need(len(mdats) == 1, "fixture_requires_one_mdat")
    track_records = [read_track(b, x, mdats, path) for x in children(b, moov) if x.kind == "trak"]
    tracks = dict(track_records)
    need(len(track_records) == 2 and set(tracks) == {"video", "audio"}, "fixture_track_inventory")
    ordered = sorted((r["pos"], r["pos"] + r["size"])
                     for tr in tracks.values() for r in tr["samples"])
    need(all(stop <= start for (_, stop), (start, _) in zip(ordered, ordered[1:])),
         "overlapping_sample_ranges")
    return {"file_sha256": sha(b), "top": [list(x) for x in top], "mdat_payload_start": mdats[0].payload,
            **tracks, "lookup_650ms": lookup_650(tracks["video"])}


def scan_fragment(path):
    b, top = read_fixture(path)
    moovs = children(b, one(top, "moov"))
    one(moovs, "mvex")
    fragments = [x for x in top if x.kind == "moof"]
    need(fragments, "fragment_fixture_has_no_moof")
    packets, _ = packet_view(path, "v:0")
    return {"file_sha256": sha(b), "top": [list(x) for x in top],
            "flat_index_status": "FRAGMENTED_UNSUPPORTED", "fragment_count": len(fragments),
            "packet_hashes": [r["data_hash"].split(":", 1)[1] for r in packets]}


def evidence():
    with tempfile.TemporaryDirectory(prefix="lv046-media-") as d:
        t, f, g = make(Path(d))
        tail, fast, fragment = scan_flat(t), scan_flat(f), scan_fragment(g)
    return {"tail": tail, "fast": fast, "fragment": fragment,
            "sample_position_delta": fast["mdat_payload_start"] - tail["mdat_payload_start"]}


NAMES = (
    "moov-is-sample", "use-tail-offset", "mdat-relative", "chunk-is-sample",
    "ignore-prefix", "pts-is-byte", "target-is-sync", "cross-track", "wrong-file", "fragment-flat",
)


def reject(name, d):
    t, f, g = d["tail"], d["fast"], d["fragment"]
    v, a, q = t["video"], t["audio"], t["lookup_650ms"]
    v1 = v["samples"][0]
    sub = next(r for r in a["samples"] if r["within_chunk"] > 0)
    rules = (
        (241, "METADATA_NOT_MEDIA", all(x[1] != q["containing_pos"] for x in t["top"]
                                         if x[0] == "moov")),
        (242, "OFFSETS_BELONG_TO_LAYOUT", v1["pos"] != f["video"]["samples"][0]["pos"]
         and v1["hash"] == f["video"]["samples"][0]["hash"]),
        (243, "OFFSET_ALREADY_ABSOLUTE", t["mdat_payload_start"] > 0
         and v1["pos"] == v1["chunk_pos"]),
        (244, "CHUNK_CONTAINS_MULTIPLE_SAMPLES", len(a["offsets"]) < len(a["samples"])),
        (245, "WITHIN_CHUNK_PREFIX_REQUIRED", sub["pos"] > sub["chunk_pos"]),
        (246, "TIME_NOT_POSITION", q["time_ticks"] != q["containing_pos"]),
        (247, "ACCESS_CANDIDATE_PRECEDES_TARGET", q["access_candidate"] < q["containing_sample"]),
        (248, "TRACK_TABLES_NOT_INTERCHANGEABLE", v1["pos"] != a["samples"][0]["pos"]),
        (249, "FILE_IDENTITY_MISMATCH", t["file_sha256"] != f["file_sha256"]),
        (250, "FRAGMENTS_NEED_DIFFERENT_TABLES", g["flat_index_status"] == "FRAGMENTED_UNSUPPORTED"
         and g["fragment_count"] > 0 and len(g["packet_hashes"]) == len(v["samples"])),
    )
    code, why, witness = rules[NAMES.index(name)]
    need(witness, f"{name}: rejection not witnessed")
    print(f"{name}: {why}")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NAMES)
    args = ap.parse_args()
    if any(shutil.which(toolname) is None for toolname in ("ffmpeg", "ffprobe")):
        print("UNAVAILABLE: requires local ffmpeg and ffprobe", file=sys.stderr)
        return 69
    try:
        result = evidence()
        if args.reject:
            return reject(args.reject, result)
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, StopIteration,
            subprocess.SubprocessError) as e:
        print(f"UNVERIFIED: {e}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
