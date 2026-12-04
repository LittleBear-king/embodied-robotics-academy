#!/usr/bin/env python3
"""LV045: native local mux/probe/decode of fixed legal synthetic fixtures."""
import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

RATE = 16000
COUNT = 6400
PIXELS = 16 * 16
AUDIO_THRESHOLD = 4000
VISUAL_THRESHOLD = 80
MS = Fraction(1, 1000)
CASES = {
    "aligned": (0, 1600),
    "placement": (80, 1600),
    "silent_lead": (0, 2880),
    "combined": (80, 2880),
    "no_marker": (0, None),
}


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def tool(program, *args):
    run = subprocess.run(
        [program, "-v", "error", *args], stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12, check=False,
    )
    if run.returncode:
        raise RuntimeError(f"{program} returned {run.returncode}: "
                           + run.stderr.decode(errors="replace").strip())
    return run.stdout


def input_args(p):
    # Fixed owned paths only.  The CLI exposes no user-supplied input/path.
    return ("-protocol_whitelist", "file", "-i", str(p))


def probe(p, *args):
    return json.loads(tool("ffprobe", *args, "-of", "json", *input_args(p)))


def field(d, name):
    value = d.get(name)
    return None if value in (None, "N/A") else int(value)


def ms(t):
    if t is None:
        return None
    z = t / MS
    return z.numerator if z.denominator == 1 else str(z)


def stamp(row, key, base):
    value = field(row, key)
    return None if value is None else value * base


def digest(b):
    return hashlib.sha256(b).hexdigest()


def pcm(index):
    # 20 ms of a simple artificial sign-alternating marker, no recording.
    x = [0] * COUNT
    if index is not None:
        x[index:index + 320] = [6000 if n % 16 < 8 else -6000 for n in range(320)]
    return struct.pack(f"<{COUNT}h", *x)


def pictures():
    head = b"YUV4MPEG2 W16 H16 F10:1 Ip A1:1 C420jpeg\n"
    uv = bytes([128]) * (PIXELS // 2)
    return head + b"".join(b"FRAME\n" + bytes([v]) * PIXELS + uv
                           for v in (44, 100, 56, 68))


def mux(root, kind, offset, marker, aac=False):
    video = root / "blocks.y4m"
    audio = root / "blocks.pcm"
    media = root / (kind + (".mp4" if aac else ".mkv"))
    audio.write_bytes(pcm(marker))
    # Keep one shared controlled movie reference; choose a fixed matching time origin.
    offset_s = f"0.{offset:03d}"
    codecs = ("-c:v", "mpeg4", "-bf", "0", "-c:a", "aac", "-b:a", "64k") if aac else (
        "-c:v", "ffv1", "-c:a", "pcm_s16le")
    tool("ffmpeg", "-nostdin", *input_args(video), "-itsoffset", offset_s,
         "-f", "s16le", "-ar", str(RATE), "-ac", "1", *input_args(audio),
         "-map", "0:v:0", "-map", "1:a:0", "-fflags", "+bitexact",
         "-threads:v", "1", "-threads:a", "1", *codecs, "-y", str(media))
    return media


def frames(p, selector):
    out = probe(p, "-select_streams", selector, "-show_frames",
                "-show_entries", "frame=pts,nb_samples,pkt_pos")
    return out["frames"]


def decoded(p, selector, fmt):
    controls = ("-c:a", "pcm_s16le") if selector == "0:a:0" else (
        "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-threads:v", "1")
    return tool("ffmpeg", "-nostdin", *input_args(p), "-map", selector,
                *controls, "-f", fmt, "pipe:1")


def inspect(path, aac=False):
    info = probe(path, "-show_format", "-show_streams", "-show_entries",
                 "format=start_time,format_name:stream=index,codec_type,codec_name,"
                 "time_base,start_pts,sample_rate,channels")
    streams = {row["codec_type"]: row for row in info["streams"]}
    need(set(streams) == {"audio", "video"} and len(info["streams"]) == 2, "track_set")
    audio, video = streams["audio"], streams["video"]
    ab, vb = Fraction(audio["time_base"]), Fraction(video["time_base"])
    need(int(audio["sample_rate"]) == RATE and audio["channels"] == 1, "pcm_format")
    need(audio["codec_name"] == ("aac" if aac else "pcm_s16le"), "audio_codec")
    pk = probe(path, "-select_streams", "a:0", "-show_packets")["packets"]
    af, vf = frames(path, "a:0"), frames(path, "v:0")
    need(pk and af and len(vf) == 4, "packet_or_frame_population")
    raw_a = decoded(path, "0:a:0", "s16le")
    raw_v = decoded(path, "0:v:0", "rawvideo")
    samples = tuple(x for x, in struct.iter_unpack("<h", raw_a))
    stride = PIXELS * 3 // 2
    need(len(raw_v) == len(vf) * stride, "video_byte_count")
    levels = [raw_v[i * stride] for i in range(len(vf))]
    refs = [i for i, v in enumerate(levels) if v >= VISUAL_THRESHOLD]
    need(len(refs) == 1, "unique_video_marker")
    ref = stamp(vf[refs[0]], "pts", vb)
    astart = stamp(audio, "start_pts", ab)
    origin = stamp(af[0], "pts", ab)
    need(ref is not None and origin is not None, "missing_native_anchor")
    total = 0
    ledger = []
    for row in af:
        n = field(row, "nb_samples")
        t = stamp(row, "pts", ab)
        need(n is not None and n > 0 and t == origin + Fraction(total, RATE),
             "noncontinuous_decoded_audio")
        ledger.append({"pts": field(row, "pts"), "samples": n, "pcm_index": total})
        total += n
    need(total == len(samples), "audio_sample_count")
    hits = [i for i, x in enumerate(samples) if abs(x) >= AUDIO_THRESHOLD]
    index = hits[0] if hits else None
    at = None if index is None else origin + Fraction(index, RATE)
    pkt = pk[0]
    if aac:
        side = [row for row in pkt.get("side_data_list", [])
                if row.get("side_data_type") == "Skip Samples"]
        need(len(side) == 1, "aac_side_data_profile")
        return {
            "format_start_s": info["format"]["start_time"], "audio_base": str(ab),
            "first_packet_pts": field(pkt, "pts"), "first_packet_dts": field(pkt, "dts"),
            "first_packet_file_pos": field(pkt, "pos"),
            "first_packet_skip_samples": field(side[0], "skip_samples"),
            "first_packet_discard_padding": field(side[0], "discard_padding"),
            "audio_start_pts": field(audio, "start_pts"), "decoded_first_pts": field(af[0], "pts"),
            "decoded_count": len(samples), "expected_input_samples": COUNT,
            "last_packet_pts": field(pk[-1], "pts"),
            "last_packet_duration_ticks": field(pk[-1], "duration"),
            "threshold_marker_sample": index, "threshold_marker_ms": ms(at),
            "video_marker_ms": ms(ref),
            "av_marker_skew_ms": ms(None if at is None else at - ref),
            "marker_at_exact_input_value": samples[1600] == 6000,
            "decoded_sample_at_input_marker": samples[1600],
            "decoded_frame_ledger": ledger,
        }
    need(astart is not None, "missing_audio_track_start")
    packet_pos = {field(row, "pos"): field(row, "pts") for row in pk}
    need(None not in packet_pos and len(packet_pos) == len(pk), "ambiguous_packet_position")
    marker_frame_pos = None if index is None else field(af[max(
        i for i, row in enumerate(ledger) if row["pcm_index"] <= index)], "pkt_pos")
    if index is not None:
        need(marker_frame_pos in packet_pos and marker_frame_pos is not None,
             "marker_without_packet_association")
    return {
        "format_start_s": info["format"]["start_time"], "format_name": info["format"]["format_name"],
        "audio_base": str(ab), "audio_track_start_pts": field(audio, "start_pts"),
        "audio_track_start_ms": ms(astart), "decode_origin_ms": ms(origin),
        "first_packet_pts": field(pkt, "pts"), "first_packet_file_pos": field(pkt, "pos"),
        "marker_packet_pos": marker_frame_pos, "marker_packet_pts": packet_pos.get(marker_frame_pos),
        "video_base": str(vb), "video_marker_pts": field(vf[refs[0]], "pts"),
        "video_marker_ms": ms(ref), "video_values": levels,
        "audio_sha256": digest(raw_a), "video_sha256": digest(raw_v),
        "sample_rate": RATE, "sample_count": len(samples),
        "marker_sample": index, "marker_ms": ms(at), "skew_ms": ms(None if at is None else at - ref),
        "threshold": AUDIO_THRESHOLD, "decoded_frame_ledger": ledger,
        "observed_pcm_end_exclusive_ms": ms(origin + Fraction(len(samples), RATE)),
    }


def classify(reference, row):
    if row["marker_sample"] is None:
        return "NO_MARKER_IN_WINDOW"
    delta_placement = row["decode_origin_ms"] - reference["decode_origin_ms"]
    delta_payload = Fraction(row["marker_sample"] - reference["marker_sample"], RATE) / MS
    need(row["audio_track_start_ms"] == row["decode_origin_ms"], "track_vs_frame_origin")
    need(row["skew_ms"] - reference["skew_ms"] == delta_placement + delta_payload,
         "skew_components_do_not_sum")
    return {(False, False): "ALIGNED", (True, False): "TRACK_PLACEMENT",
            (False, True): "PAYLOAD_LEAD", (True, True): "BOTH"
            }[bool(delta_placement), bool(delta_payload)]


def evidence():
    with tempfile.TemporaryDirectory(prefix="lv045-media-") as scratch:
        root = Path(scratch)
        (root / "blocks.y4m").write_bytes(pictures())
        rows = {}
        for kind, (offset, marker) in CASES.items():
            row = inspect(mux(root, kind, offset, marker))
            need(row["sample_count"] == COUNT and row["audio_sha256"] == digest(pcm(marker)),
                 f"{kind}: pcm_round_trip")
            row["status"] = classify(rows.get("aligned", row), row)
            rows[kind] = row
        aac = inspect(mux(root, "codec_priming", 0, 1600, aac=True), aac=True)
    return {"pcm": rows, "aac": aac,
            "window_model": {"left": 0, "right": COUNT, "size": COUNT}}


def negative(name, d):
    rows, aac = d["pcm"], d["aac"]
    first, placed, padded = (rows[n] for n in ("aligned", "placement", "silent_lead"))
    blank = rows["no_marker"]
    oracle = {
        "format-only": (241, "FORMAT_NOT_TRACK",
            placed["format_start_s"] == first["format_start_s"] and
            placed["audio_track_start_ms"] != first["audio_track_start_ms"]),
        "packet-zero": (242, "PACKET_ORIGIN_OVERWRITTEN",
            placed["marker_ms"] != ms(Fraction(placed["marker_sample"], RATE))),
        "ignored-base": (243, "TIME_BASE_MISMATCH",
            aac["first_packet_pts"] * Fraction(aac["audio_base"]) != aac["first_packet_pts"] * MS),
        "wrong-origin": (244, "REFERENCE_EVENT_MISMATCH",
            first["marker_ms"] != first["skew_ms"] and first["video_marker_ms"] > 0),
        "leading-zero-as-missing": (245, "STORED_SILENCE_IS_DATA",
            padded["sample_count"] == COUNT and padded["marker_sample"] > first["marker_sample"] and
            first["decode_origin_ms"] == padded["decode_origin_ms"]),
        "same-skew-same-cause": (246, "COMPONENTS_DIVERGE",
            placed["skew_ms"] == padded["skew_ms"] and placed["status"] != padded["status"]),
        "absent-is-zero": (247, "NO_MARKER_NOT_ZERO",
            blank["marker_sample"] is None and blank["sample_count"] == COUNT),
        "empty-before-audio": (248, "UNOBSERVED_INTERVAL_NOT_PCM",
            placed["decode_origin_ms"] > 0 and placed["audio_sha256"] == first["audio_sha256"]),
        "skip-twice": (249, "PRIMING_ALREADY_RESOLVED",
            aac["first_packet_pts"] + aac["first_packet_skip_samples"] == aac["decoded_first_pts"]
            and aac["first_packet_skip_samples"] > 0),
        "aac-negative-is-offset": (250, "CODED_PACKET_NOT_PLAY_START",
            aac["first_packet_pts"] < 0 and aac["audio_start_pts"] == aac["decoded_first_pts"] == 0),
        "pcm-window-overclaim": (251, "OUTSIDE_COMPLETE_WINDOW",
            blank["marker_sample"] is None and blank["observed_pcm_end_exclusive_ms"] ==
            ms(Fraction(COUNT, RATE)) and d["window_model"]["right"] == COUNT),
    }
    code, why, is_wrong = oracle[name]
    need(is_wrong, f"{name}: counterexample not witnessed")
    print(f"{name}: {why}")
    return code


NEGATIVES = (
    "format-only", "packet-zero", "ignored-base", "wrong-origin", "leading-zero-as-missing",
    "same-skew-same-cause", "absent-is-zero", "empty-before-audio", "skip-twice",
    "aac-negative-is-offset", "pcm-window-overclaim",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true")
    mode.add_argument("--reject", choices=NEGATIVES)
    args = parser.parse_args()
    if any(shutil.which(name) is None for name in ("ffmpeg", "ffprobe")):
        print("UNAVAILABLE: requires local ffmpeg and ffprobe", file=sys.stderr)
        return 69
    try:
        d = evidence()
        if args.reject is not None:
            return negative(args.reject, d)
        print(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as exc:
        print(f"UNVERIFIED: {exc}", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
