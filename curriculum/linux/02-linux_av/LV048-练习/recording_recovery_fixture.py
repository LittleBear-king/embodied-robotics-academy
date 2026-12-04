#!/usr/bin/env python3
"""Synthetic bounded recording checkpoints; no devices or arbitrary inputs."""
import argparse
from collections import namedtuple
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

Box = namedtuple("Box", "kind start data end")
LIMIT = 1024 * 1024
W, H = 16, 16
STRIDE = W * H * 3 // 2


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def invoke(name, *args):
    r = subprocess.run([name, "-v", "error", *args], stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12, check=False)
    if r.returncode:
        raise RuntimeError(f"{name} returned {r.returncode}: "
                           + r.stderr.decode(errors="replace").strip())
    return r.stdout


def source(p):
    return "-protocol_whitelist", "file", "-i", str(p)


def own_bytes(p):
    need(0 < p.stat().st_size <= LIMIT, "owned_file_size_budget")
    return p.read_bytes()


def box_view(b):
    boxes = []
    p = 0
    while p < len(b):
        left = len(b) - p
        if left < 8:
            return boxes, {"offset": p, "kind": None, "missing_header_bytes": 8 - left}
        n = int.from_bytes(b[p:p + 4], "big")
        kind = b[p + 4:p + 8].decode("ascii")
        h = 8
        if n == 1:
            if left < 16:
                return boxes, {"offset": p, "kind": kind, "missing_header_bytes": 16 - left}
            h = 16
            n = int.from_bytes(b[p + 8:p + 16], "big")
        need(n >= h, "outside_fixed_size_box_profile")
        if left < n:
            return boxes, {"offset": p, "kind": kind, "missing_box_bytes": n - left}
        boxes.append(Box(kind, p, p + h, p + n))
        p += n
    return boxes, None


def require_full(b):
    boxes, pending = box_view(b)
    need(pending is None, "expected_complete_fixture")
    return boxes


def fragment_checkpoint(b):
    boxes, pending = box_view(b)
    names = [q.kind for q in boxes]
    status = "INIT_NOT_PROVEN"
    safe = []
    trailer = False
    init = names[:2] == ["ftyp", "moov"]
    hanging = False
    if init:
        init_box = boxes[1]
        need(any(x.kind == "mvex" for x in require_full(b[init_box.data:init_box.end])),
             "nonfragment_initialization")
        cursor = 2
        while cursor + 1 < len(boxes) and names[cursor:cursor + 2] == ["moof", "mdat"]:
            safe.append(boxes[cursor + 1].end)
            cursor += 2
        remainder = names[cursor:]
        need(remainder in ([], ["moof"], ["mfra"]), "outside_fragment_fixture_layout")
        hanging = remainder == ["moof"]
        trailer = remainder == ["mfra"]
        status = ("TRAILER_VISIBLE" if trailer else
                  "NO_COMPLETE_FRAGMENT" if not safe else
                  "PENDING_SUFFIX" if (pending or hanging) else "EXACT_FRAGMENT_BOUNDARY")
    return {"visible_bytes": len(b), "status": status, "safe_fragments": len(safe),
            "safe_end": safe[-1] if safe else None, "trailer_seen": trailer,
            "complete_box_names": names, "incomplete_box": pending,
            "orphan_moof": hanging, "durability": "NOT_MEASURED"}


def flat_checkpoint(b):
    boxes, pending = box_view(b)
    names = [q.kind for q in boxes]
    status = ("INDEX_NOT_VISIBLE" if "moov" not in names else
              "INDEX_PRESENT_MDAT_INCOMPLETE" if "mdat" not in names else "COMPLETE_LAYOUT")
    return {"visible_bytes": len(b), "status": status, "native_attempted": False,
            "complete_box_names": names, "incomplete_box": pending,
            "durability": "NOT_MEASURED"}


def make(root):
    y4m = root / "blocks.y4m"
    tail, front, frag = (root / f"{key}.mp4" for key in ("tail", "front", "fragment"))
    data = [bytes([36 + 7 * i]) * (W * H) + b"\x80" * (W * H // 2) for i in range(12)]
    y4m.write_bytes(b"YUV4MPEG2 W16 H16 F10:1 Ip A1:1 C420jpeg\n"
                    + b"".join(b"FRAME\n" + frame for frame in data))
    invoke("ffmpeg", "-nostdin", *source(y4m), "-map", "0:v:0", "-c:v", "libx264",
           "-preset", "ultrafast", "-qp", "0", "-g", "4", "-keyint_min", "4", "-bf", "0",
           "-sc_threshold", "0", "-threads:v", "1", "-fflags", "+bitexact",
           "-video_track_timescale", "10240", str(tail))
    for p, flags in ((front, "+faststart"), (frag, "+empty_moov+frag_keyframe+default_base_moof")):
        invoke("ffmpeg", "-nostdin", *source(tail), "-map", "0:v:0", "-c", "copy",
               "-fflags", "+bitexact", "-video_track_timescale", "10240", "-movflags", flags, str(p))
    return tail, front, frag, data


def read_native(p, expect):
    a = json.loads(invoke("ffprobe", "-select_streams", "v:0", "-show_streams", "-show_packets",
                          "-show_entries", "stream=time_base:packet=pts,duration,pos,size,flags",
                          "-of", "json", *source(p)))
    need(len(a["streams"]) == 1, "native_stream")
    base = Fraction(a["streams"][0]["time_base"])
    need(base == Fraction(1, 10240), "native_timebase")
    packets = a["packets"]
    video = invoke("ffmpeg", "-nostdin", *source(p), "-map", "0:v:0", "-fps_mode", "passthrough",
                   "-pix_fmt", "yuv420p", "-threads:v", "1", "-f", "rawvideo", "pipe:1")
    need(len(video) == STRIDE * len(expect) and len(packets) == len(expect), "decoded_frame_count")
    pkt_pts = [int(q["pts"]) for q in packets]
    frame_info = json.loads(invoke("ffprobe", "-select_streams", "v:0", "-show_frames",
                                   "-show_entries", "frame=pts", "-of", "json", *source(p)))
    frame_pts = [int(q["pts"]) for q in frame_info["frames"]]
    need(frame_pts == pkt_pts, "native_frame_pts_disagrees")
    widths = [int(q["duration"]) for q in packets]
    need(all(w == 1024 for w in widths) and frame_pts == list(range(0, len(expect) * 1024, 1024)),
         "unexpected_pts_or_duration")
    clips = [video[i:i + STRIDE] for i in range(0, len(video), STRIDE)]
    need(clips == expect, "expected_luma_chroma_pixels")
    return {"base": str(base), "pts_ticks": frame_pts, "levels": [f[0] for f in clips],
            "decoded_frames": len(clips), "end_exclusive_ms": int((frame_pts[-1] + widths[-1])
                                                                  * base * 1000),
            "raw_sha256": digest(video)}, packets


def recover(root, view, row, expect):
    safe_end = row["safe_end"]
    count = row["safe_fragments"]
    need(safe_end is not None and safe_end <= len(view) and count > 0, "recovery_past_visibility")
    prefix = view[:safe_end]
    names = [x.kind for x in require_full(prefix)]
    need(names == ["ftyp", "moov"] + ["moof", "mdat"] * count, "not_a_legal_complete_prefix")
    p = root / f"verified-{count}.mp4"
    out = root / f"recovered-{count}.mp4"
    with p.open("xb") as sink:
        sink.write(prefix)
    first, pk = read_native(p, expect[:count * 4])
    need(all(("K" in q["flags"]) == (i % 4 == 0) for i, q in enumerate(pk)), "fragment_key_context")
    invoke("ffmpeg", "-nostdin", *source(p), "-map", "0:v:0", "-c", "copy", "-fflags", "+bitexact",
           "-video_track_timescale", "10240", "-movflags", "+faststart", str(out))
    published, _ = read_native(out, expect[:count * 4])
    need(first == published and require_full(own_bytes(out))[1].kind == "moov",
         "independent_recovered_output")
    first["checked_prefix_sha256"] = digest(prefix)
    first["matched_source_frames"] = len(expect[:count * 4])
    first["matched_remux_frames"] = published["decoded_frames"]
    first["derived_file_sha256"] = digest(own_bytes(out))
    first["separate_output"] = p != out and out.name.startswith("recovered-")
    return first


def evidence():
    with tempfile.TemporaryDirectory(prefix="lv048-media-") as d:
        root = Path(d)
        tail, front, frag, expect = make(root)
        flat = {}
        for label, p in (("tail", tail), ("front", front)):
            b = own_bytes(p)
            boxes = require_full(b)
            names = [q.kind for q in boxes]
            need(names == (["ftyp", "free", "mdat", "moov"] if label == "tail" else
                           ["ftyp", "moov", "free", "mdat"]), "flat_fixture_order")
            m = next(x for x in boxes if x.kind == "mdat")
            cut = m.end if label == "tail" else m.end - 1
            full, _ = read_native(p, expect)
            flat[label] = {"full": full, "cut": flat_checkpoint(b[:cut]),
                           "top": [list(q) for q in boxes]}
        b = own_bytes(frag)
        original_hash = digest(b)
        boxes = require_full(b)
        need([q.kind for q in boxes] == ["ftyp", "moov"] + ["moof", "mdat"] * 3 + ["mfra"],
             "fragment_fixture_order")
        _, packets = read_native(frag, expect)
        init_end, first, second, third = (boxes[i].end for i in (1, 3, 5, 7))
        oracle_end = [int(packets[i]["pos"]) + int(packets[i]["size"]) for i in (3, 7, 11)]
        need(oracle_end == [first, second, third], "test_uncorroborated_box_boundaries")
        cutpoints = {
            "init_short": init_end - 1, "init_only": init_end,
            "fragment_one": first, "second_header_short": first + 4,
            "second_metadata_only": boxes[4].end, "second_payload_short": second - 1,
            "fragment_two": second, "third_payload_short": third - 1,
            "all_media_no_tail": third, "trailer_short": len(b) - 1, "sealed": len(b),
        }
        # Recovery receives only each visible slice; full master is an oracle, not a fallback input.
        recovered, receipts = {}, {}
        for label, n in cutpoints.items():
            view = b[:n]
            r = fragment_checkpoint(view)
            k = r["safe_fragments"]
            if k and k not in receipts:
                receipts[k] = recover(root, view, r, expect)
            read = receipts.get(k)
            checked_sha = digest(view[:r["safe_end"]]) if k else None
            if read:
                need(read["checked_prefix_sha256"] == checked_sha, "reused_receipt_wrong_bytes")
            r.update(verified_prefix_sha256=checked_sha,
                     decoded_frames=None if read is None else read["decoded_frames"],
                     media_end_ms=None if read is None else read["end_exclusive_ms"])
            recovered[label] = r
        for n in range(len(b) + 1):
            r = fragment_checkpoint(b[:n])
            enclosed = [j for j in oracle_end if j <= n]
            need(r["safe_fragments"] == len(enclosed)
                 and r["safe_end"] == (enclosed[-1] if enclosed else None),
                 "visible_prefix_oracle_mismatch")
        whole = sum(int(pk["pos"]) + int(pk["size"]) <= cutpoints["second_payload_short"]
                    for pk in packets)
        after = digest(own_bytes(frag))
    return {"master_bytes": len(b), "master_hash_before": original_hash, "master_hash_after": after,
            "source_unchanged": after == original_hash,
            "top": [list(q) for q in boxes], "fragment_ends": oracle_end,
            "fragment_cuts": recovered, "flat": flat, "frame_receipts": receipts,
            "model": {"exhaustive_offsets": len(b) + 1,
                      "whole_packets_at_second_payload_short": whole}}


NAMES = ("full-init-is-video", "orphan-moof-is-fragment", "partial-mdat-is-fragment",
         "use-hidden-suffix", "false-duration", "missing-tail-means-zero", "visible-means-durable",
         "tail-payload-is-index", "index-means-data", "overwrite-recovery", "no-pixel-verification")


def reject(name, d):
    x = d["fragment_cuts"]
    full = x["sealed"]
    second = x["second_payload_short"]
    frame = d["frame_receipts"][2]
    same_num_wrong_tail = frame["levels"][:-1] + [frame["levels"][-2]]
    rules = (
        (241, "INITIALIZATION_NOT_MEDIA", x["init_only"]["decoded_frames"] is None),
        (242, "NEED_COMPLETE_COMPANION_MDAT", x["second_metadata_only"]["orphan_moof"]
         and x["second_metadata_only"]["safe_fragments"] == 1),
        (243, "CHECKPOINT_STOPS_AT_PRIOR_PAIR", second["safe_fragments"] == 1
         and d["model"]["whole_packets_at_second_payload_short"] > second["decoded_frames"]),
        (244, "RESCUE_MUST_USE_VISIBLE_BYTES", d["fragment_ends"][1] > second["visible_bytes"]),
        (245, "END_EXCLUSIVE_FROM_RECOVERED_FRAMES", second["media_end_ms"] < full["media_end_ms"]),
        (246, "TRAILER_NOT_MEDIA", not x["all_media_no_tail"]["trailer_seen"]
         and x["all_media_no_tail"]["decoded_frames"] == full["decoded_frames"]),
        (247, "NO_DURABILITY_OBSERVATION", full["durability"] == "NOT_MEASURED"),
        (248, "MEDIA_DOES_NOT_RECREATE_INDEX", d["flat"]["tail"]["cut"]["status"] == "INDEX_NOT_VISIBLE"
         and "mdat" in d["flat"]["tail"]["cut"]["complete_box_names"]),
        (249, "INDEX_DOES_NOT_RECREATE_MEDIA", d["flat"]["front"]["cut"]["status"]
         == "INDEX_PRESENT_MDAT_INCOMPLETE"),
        (250, "SOURCE_MUST_STAY_UNCHANGED", d["source_unchanged"] and frame["separate_output"]),
        (251, "VERIFY_LAST_CONTENT_NOT_ONLY_COUNT", len(same_num_wrong_tail) == len(frame["levels"])
         and same_num_wrong_tail[-1] != frame["levels"][-1]),
    )
    code, reason, witness = rules[NAMES.index(name)]
    need(witness, f"{name}: rejection not witnessed")
    print(f"{name}: {reason}")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--evidence", action="store_true")
    g.add_argument("--reject", choices=NAMES)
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
    except (RuntimeError, ValueError, OSError, KeyError, IndexError, StopIteration,
            subprocess.SubprocessError) as exc:
        print(f"UNVERIFIED: {exc}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
