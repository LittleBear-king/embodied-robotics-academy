#!/usr/bin/env python3
"""Scoped local container/codec evidence without devices or external inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

W = H = 16
PIXELS = W * H
SHOW_LEVELS = [36 + 12 * i for i in range(8)]
RATE = 48000
COUNT = 38400
LIMIT = 1024 * 1024


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(name, *args):
    return subprocess.run([name, "-v", "error", *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=12, check=False)


def call(name, *args):
    r = run(name, *args)
    if r.returncode:
        raise RuntimeError(f"{name} returned {r.returncode}: "
                           + r.stderr.decode(errors="replace").strip())
    return r.stdout


def owned(p):
    return "-protocol_whitelist", "file", "-i", str(p)


def enc(root):
    yuv, aud = root / "blocks.y4m", root / "tone.pcm"
    yuv.write_bytes(b"YUV4MPEG2 W16 H16 F10:1 Ip A1:1 C420jpeg\n"
                    + b"".join(b"FRAME\n" + bytes([l]) * PIXELS + b"\x80" * (PIXELS // 2)
                               for l in SHOW_LEVELS))
    aud.write_bytes(struct.pack(f"<{COUNT}h", *(
        (12000 if n % 48 < 24 else -12000) if 9600 <= n < 11520 else 0
        for n in range(COUNT))))
    files = {"mp4_base": root / "baseline.mp4", "mkv_copy": root / "same-h264.mkv",
             "suffix_alias": root / "same-h264-renamed.mp4", "mp4_high": root / "higher.mp4",
             "mp4_opus": root / "alternate-audio.mp4", "webm": root / "vp9.webm",
             "video_only": root / "no-audio.mp4"}
    raw_audio = ("-f", "s16le", "-ar", str(RATE), "-ac", "1", *owned(aud))
    both = ("-map", "0:v:0", "-map", "1:a:0")
    stable = ("-fflags", "+bitexact", "-threads:v", "1", "-threads:a", "1")
    h = ("-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-bf", "0", "-g", "4",
         "-sc_threshold", "0")
    aac = ("-c:a", "aac", "-profile:a", "aac_low", "-b:a", "64k")
    opus = ("-c:a", "libopus", "-b:a", "64k")
    t = files["mp4_base"]
    call("ffmpeg", "-nostdin", *owned(yuv), *raw_audio, *both, *h, "-profile:v", "baseline",
         "-level:v", "3.0", "-pix_fmt", "yuv420p", *aac, *stable, str(t))
    call("ffmpeg", "-nostdin", *owned(t), "-map", "0", "-c", "copy", *stable,
         str(files["mkv_copy"]))
    files["suffix_alias"].write_bytes(files["mkv_copy"].read_bytes())
    call("ffmpeg", "-nostdin", *owned(yuv), *owned(t), *both, *h, "-profile:v", "high444",
         "-pix_fmt", "yuv444p", "-c:a", "copy", *stable, str(files["mp4_high"]))
    call("ffmpeg", "-nostdin", *owned(t), *raw_audio, *both, "-c:v", "copy", *opus, *stable,
         str(files["mp4_opus"]))
    call("ffmpeg", "-nostdin", *owned(yuv), *owned(files["mp4_opus"]), *both, "-c:v",
         "libvpx-vp9", "-b:v", "0", "-crf", "18", "-deadline", "good", "-cpu-used", "4",
         "-pix_fmt", "yuv420p", "-c:a", "copy", *stable, str(files["webm"]))
    call("ffmpeg", "-nostdin", *owned(t), "-map", "0:v:0", "-c", "copy", *stable,
         str(files["video_only"]))
    return files


def vint(b, p, end, ident=False):
    need(p < end and b[p], "bounded_ebml_header")
    n = 9 - b[p].bit_length()
    need(1 <= n <= end - p, "vint_width")
    v = int.from_bytes(b[p:p + n], "big")
    return (v if ident else v & ((1 << (n * 7)) - 1)), p + n


def identify(b):
    need(12 <= len(b) <= LIMIT, "small_fixture")
    if b[4:8] == b"ftyp":
        n = int.from_bytes(b[:4], "big")
        need(16 <= n <= len(b) and n % 4 == 0, "ftyp_profile")
        return "mp4", {"ftyp_major": b[8:12].decode("ascii"), "ftyp_bytes": n}
    magic, p = vint(b, 0, len(b), True)
    need(magic == 0x1A45DFA3, "expect_ebml")
    n, p = vint(b, p, len(b))
    end = p + n
    need(end <= len(b), "ebml_header_end")
    rows = []
    while p < end:
        ident, p = vint(b, p, end, True)
        size, p = vint(b, p, end)
        need(size <= end - p, "ebml_header_child")
        if ident == 0x4282:
            rows.append(b[p:p + size].decode("ascii"))
        p += size
    need(len(rows) == 1 and rows[0] in ("matroska", "webm"), "doctype_required")
    return rows[0], {"ebml_doctype": rows[0]}


def probe(p):
    a = json.loads(call("ffprobe", "-show_format", "-show_streams", "-show_entries",
                        "format=format_name:stream=index,codec_type,codec_name,codec_tag_string,"
                        "profile,pix_fmt,level,width,height,sample_rate,channels,extradata_size",
                        "-of", "json", *owned(p)))
    v = [s for s in a["streams"] if s["codec_type"] == "video"]
    u = [s for s in a["streams"] if s["codec_type"] == "audio"]
    need(len(v) == 1 and len(u) <= 1 and len(v) + len(u) == len(a["streams"]), "track_inventory")
    return a["format"]["format_name"], v[0], u[0] if u else None


def watch(p):
    # Eight actual decoded luma planes; do not compare byte equality after lossy coding.
    raw = call("ffmpeg", "-nostdin", *owned(p), "-map", "0:v:0", "-fps_mode", "passthrough",
               "-pix_fmt", "yuv420p", "-threads:v", "1", "-f", "rawvideo", "pipe:1")
    stride = PIXELS * 3 // 2
    need(len(raw) == len(SHOW_LEVELS) * stride, "actual_decoded_video_frames")
    levels = [raw[i * stride] for i in range(len(SHOW_LEVELS))]
    max_error = max(abs(goal - level) for i, goal in enumerate(SHOW_LEVELS)
                    for level in raw[i * stride:i * stride + PIXELS])
    need(max_error <= 3, "expected_synthetic_video_marker")
    return levels, max_error


def listen(p):
    # Decode only to a local pipe with a declared 48 kHz mono consumer view; no playback.
    raw = call("ffmpeg", "-nostdin", *owned(p), "-map", "0:a:0", "-ac", "1", "-ar", str(RATE),
               "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1")
    a = [x for x, in struct.iter_unpack("<h", raw)]
    need(37000 <= len(a) <= 40000, "decoded_audio_sample_count")
    i = next((i for i, x in enumerate(a) if abs(x) >= 6000), None)
    # Content witness only: separately retain and compare exact count/index in the receipt.
    # The observed Matroska AAC view preserves one additional leading AAC frame here.
    start = 9600
    need(i is not None and start - 64 <= i <= start + 1024 + 64,
         "expected_synthetic_audio_marker")
    return len(a), i


def video_hashes(p):
    a = json.loads(call("ffprobe", "-select_streams", "v:0", "-show_packets", "-show_data_hash",
                        "sha256", "-show_entries", "packet=data_hash", "-of", "json", *owned(p)))
    pk = a["packets"]
    need(len(pk) == len(SHOW_LEVELS), "video_packet_count")
    return [s["data_hash"].split(":", 1)[1] for s in pk]


def audio_packets(p):
    a = json.loads(call("ffprobe", "-select_streams", "a:0", "-show_streams", "-show_packets",
                        "-show_data_hash", "sha256", "-show_entries",
                        "stream=time_base:packet=pts,data_hash:packet_side_data=side_data_type,skip_samples",
                        "-of", "json", *owned(p)))
    pk = a["packets"]
    need(pk and len(a["streams"]) == 1, "audio_packet_inventory")
    return {"first_pts": int(pk[0]["pts"]), "time_base": a["streams"][0]["time_base"],
            "first_skip": next((int(x["skip_samples"]) for x in pk[0].get("side_data_list", [])
                                if x.get("side_data_type") == "Skip Samples"), None),
            "hashes": [x["data_hash"].split(":", 1)[1] for x in pk]}


def policy(row, target_known=True):
    if not target_known:
        return "UNVERIFIED_TARGET"
    if row.get("family") is None:
        return "UNVERIFIED_FIELD"
    if row["family"] != "mp4":
        return "REJECT_CONTAINER"
    v, a = row["video"], row["audio"]
    for k, want, why in (
        ("codec_name", "h264", "VIDEO_CODEC"),
        ("codec_tag_string", "avc1", "VIDEO_ENTRY"),
        ("profile", "Constrained Baseline", "VIDEO_PROFILE"),
        ("pix_fmt", "yuv420p", "VIDEO_PIXFMT"),
        ("level", 30, "VIDEO_LEVEL"),
    ):
        if v.get(k) is None:
            return "UNVERIFIED_FIELD"
        if v[k] != want:
            return "REJECT_" + why
    if a is None:
        return "REJECT_REQUIRED_AUDIO"
    for k, want, why in (
        ("codec_name", "aac", "AUDIO_CODEC"),
        ("codec_tag_string", "mp4a", "AUDIO_ENTRY"),
        ("profile", "LC", "AUDIO_PROFILE"),
        ("sample_rate", str(RATE), "AUDIO_RATE"),
        ("channels", 1, "AUDIO_CHANNELS"),
    ):
        if a.get(k) is None:
            return "UNVERIFIED_FIELD"
        if a[k] != want:
            return "REJECT_" + why
    if not row.get("local_decode"):
        return "UNVERIFIED_DECODE"
    return "PASS_DECLARED_CONTRACT"


def inspect(p):
    need(p.stat().st_size <= LIMIT, "fixture_budget")
    b = p.read_bytes()
    family, box = identify(b)
    fmt, v, a = probe(p)
    levels, error = watch(p)
    samples, marker = listen(p) if a is not None else (None, None)
    row = {"family": family, "structure": box, "probe_format": fmt, "suffix": p.suffix,
           "file_hash": sha(b), "video": v, "audio": a, "video_packet_hashes": video_hashes(p),
           "local_decode": True, "observed_video_frames": len(levels),
           "observed_levels": levels, "max_luma_error": error,
           "normalized_audio_samples": samples, "observed_audio_marker": marker,
           "audio_packets": audio_packets(p) if a is not None else None,
           "runtime_target": "NOT_TESTED"}
    row["fixed_target"] = policy(row)
    return row


def refuse(root, input_path, facts):
    not_promoted = root / "mux-attempt.webm"
    a = run("ffmpeg", "-nostdin", *owned(input_path), "-map", "0", "-c", "copy",
            "-f", "webm", str(not_promoted))
    errors = a.stderr.decode(errors="replace")
    need(a.returncode != 0 and "Only VP8 or VP9 or AV1 video" in errors and
         "supported for WebM" in errors, "did_not_confirm_specific_native_mux_refusal")
    leftovers = not_promoted.stat().st_size if not_promoted.exists() else None
    return {"phase": "WEBM_MUX_REJECTED", "native_status": a.returncode,
            "codec_changed": False, "output_promoted": False, "scratch_bytes": leftovers,
            "input_families": [facts[m]["codec_name"] for m in ("video", "audio")]}


def evidence():
    with tempfile.TemporaryDirectory(prefix="lv049-media-") as d:
        root = Path(d)
        paths = enc(root)
        rows = {name: inspect(p) for name, p in paths.items()}
        base = rows["mp4_base"]
        refusal = refuse(root, paths["mp4_base"], base)
    no_profile = dict(base, video={k: v for k, v in base["video"].items() if k != "profile"})
    paper = {"missing_profile": policy(no_profile), "unknown_target": policy(base, False),
             "not_reopened": policy(dict(base, local_decode=False))}
    return {"artifacts": rows, "native_refusal": refusal, "paper_cases": paper}


NAMES = ("suffix-is-container", "alias-is-doctype", "codec-name-only", "video-only-policy",
         "copy-changes-codec", "software-is-device", "drop-audio", "missing-profile",
         "defined-target-is-everywhere", "tag-means-profile", "metadata-is-decode")


def reject(name, data):
    x, p = data["artifacts"], data["paper_cases"]
    base, mk, alias, high, op, web, silent = (x[k] for k in (
        "mp4_base", "mkv_copy", "suffix_alias", "mp4_high", "mp4_opus", "webm", "video_only"))
    rules = (
        (241, "STRUCTURE_NOT_FILENAME", alias["suffix"] == base["suffix"]
         and alias["family"] != base["family"] and mk["file_hash"] == alias["file_hash"]),
        (242, "EBML_DOCTYPE_REQUIRED", mk["probe_format"] == web["probe_format"]
         and mk["family"] != web["family"]),
        (243, "CODEC_PROFILE_REQUIRED", base["video"]["codec_name"] == high["video"]["codec_name"]
         and high["fixed_target"] == "REJECT_VIDEO_PROFILE"),
        (244, "CHECK_ALL_REQUIRED_TRACKS", base["video_packet_hashes"] == op["video_packet_hashes"]
         and op["fixed_target"] == "REJECT_AUDIO_CODEC"),
        (245, "REMUX_IS_NOT_TRANSCODE", data["native_refusal"]["phase"] == "WEBM_MUX_REJECTED"
         and mk["video_packet_hashes"] == base["video_packet_hashes"]),
        (246, "TARGET_RUNTIME_NOT_TESTED", high["local_decode"] and base["local_decode"]
         and base["runtime_target"] == "NOT_TESTED"),
        (247, "REQUIRED_TRACK_ABSENT", silent["observed_video_frames"] == 8
         and silent["fixed_target"] == "REJECT_REQUIRED_AUDIO"),
        (248, "MISSING_IS_UNVERIFIED", p["missing_profile"] == "UNVERIFIED_FIELD"),
        (249, "NO_UNKNOWN_TARGET_PASS", p["unknown_target"] == "UNVERIFIED_TARGET"),
        (250, "SAMPLE_ENTRY_NOT_PROFILE", base["video"]["codec_tag_string"] ==
         high["video"]["codec_tag_string"] and base["video"]["profile"] != high["video"]["profile"]),
        (251, "FRAME_OR_SAMPLE_WITNESS_REQUIRED", p["not_reopened"] == "UNVERIFIED_DECODE"),
    )
    code, why, seen = rules[NAMES.index(name)]
    need(seen, f"{name}: rejection not witnessed")
    print(f"{name}: {why}")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--evidence", action="store_true")
    group.add_argument("--reject", choices=NAMES)
    args = ap.parse_args()
    if any(shutil.which(k) is None for k in ("ffmpeg", "ffprobe")):
        print("UNAVAILABLE: requires local ffmpeg and ffprobe", file=sys.stderr)
        return 69
    try:
        d = evidence()
        if args.reject is not None:
            return reject(args.reject, d)
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, struct.error,
            subprocess.SubprocessError) as e:
        print(f"UNVERIFIED: {e}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
