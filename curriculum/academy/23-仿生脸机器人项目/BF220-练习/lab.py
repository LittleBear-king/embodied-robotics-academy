"""Deterministic synthetic audio/geometry in shared time; optional existing FFmpeg."""
import argparse
import csv
from fractions import Fraction as Q
import json
from pathlib import Path
import shutil
import struct
import subprocess
import wave

RATE, FPS, FRAMES = 48000, 25, 40
WIDTH, HEIGHT = 160, 100
AUDIO_FRAME, BEEP_FRAMES = 18, 2
SAMPLES = RATE * FRAMES // FPS
CUE_SAMPLE = RATE * AUDIO_FRAME // FPS
REFERENCE = {"K17": 20, "K42": 18, "K68": 16}
BLUE, DARK, GREEN = (31, 42, 68), (16, 22, 36), (80, 214, 139)


def waveform():
    values = [0] * SAMPLES
    for j in range(RATE * BEEP_FRAMES // FPS):
        amplitude = max(1, min(1500, j * 8, (RATE * BEEP_FRAMES // FPS - j) * 8))
        values[CUE_SAMPLE+j] = amplitude if (j * 1200 // RATE) % 2 == 0 else -amplitude
    return struct.pack(f"<{SAMPLES}h", *values)


def raster(active):
    frame = bytearray(bytes(DARK) * (WIDTH * HEIGHT))
    for x, y, w, h, color in (
        (20, 15, 120, 70, BLUE),
        (58, 38, 7, 7, (204, 217, 245)),
        (95, 38, 7, 7, (204, 217, 245)),
        (60, 61, 40, 12 if active else 3, GREEN if active else (204, 217, 245)),
    ):
        for row in range(y, y+h):
            start = 3 * (row * WIDTH + x)
            frame[start:start+3*w] = bytes(color) * w
    return bytes(frame)


def pictures(visual_frame):
    return b"".join(raster(visual_frame <= i < visual_frame + 2) for i in range(FRAMES))


def page_id(clip, visual_frame):
    return f"""<!doctype html><meta charset="utf-8">
<title>{clip}</title><h1>{clip}</h1>
<p>合成标记音与矩形动作。点击播放，不要用本页面测设备呈现误差。</p>
<svg viewBox="0 0 160 100" width="480" role="img" aria-label="简化机器人图形">
<rect width="160" height="100" fill="#101624"/>
<rect x="20" y="15" width="120" height="70" fill="#1f2a44"/>
<rect x="58" y="38" width="7" height="7" fill="#ccd9f5"/>
<rect x="95" y="38" width="7" height="7" fill="#ccd9f5"/>
<rect id="mark" x="60" y="61" width="40" height="3" fill="#ccd9f5"/>
</svg><br><audio id="player" controls src="cue.wav"></audio>
<script>
const player = document.getElementById('player');
const mark = document.getElementById('mark');
function frame() {{
 const i = Math.floor(player.currentTime * {FPS});
 const active = {visual_frame} <= i && i < {visual_frame+2};
 mark.setAttribute('height', active ? '12' : '3');
 mark.setAttribute('fill', active ? '#50d68b' : '#ccd9f5');
 requestAnimationFrame(frame);
}}
frame();
</script>"""


def key_data():
    return {
        "status": "synthetic_only_no_review_results",
        "fps": FPS, "rate_hz": RATE, "frames": FRAMES, "samples": SAMPLES,
        "audio_first_nonzero_sample": CUE_SAMPLE,
        "cases": {k: {"first_visual_frame": v, "visual_minus_audio_ms": (v-AUDIO_FRAME)*40}
                  for k, v in REFERENCE.items()},
    }


def orders():
    ids = tuple(REFERENCE)
    return tuple(ids[i:] + ids[:i] for i in range(len(ids)))


def video_tools():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("FFmpeg/ffprobe unavailable; omit --video for WAV+HTML fallback")


def capture(program, *args):
    return subprocess.check_output([program, *map(str, args)])


def create(root, video):
    if video:
        video_tools()
    root.mkdir()
    review, operator = root/"review", root/"operator"
    review.mkdir()
    operator.mkdir()
    with wave.open(str(review/"cue.wav"), "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(waveform())
    entries = []
    for k, vf in REFERENCE.items():
        (review/f"{k}.html").write_text(page_id(k, vf), encoding="utf-8")
        extra = f' · <a href="{k}.mkv">视频下载</a>' if video else ""
        entries.append(f'<li><a href="{k}.html">{k}</a>{extra}</li>')
        if video:
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-n",
                "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
                "-framerate", str(FPS), "-i", "pipe:0", "-i", str(review/"cue.wav"),
                "-c:v", "ffv1", "-c:a", "pcm_s16le", str(review/f"{k}.mkv")
            ], input=pictures(vf), check=True)
    (review/"index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>合成复听夹具</title>'
        '<h1>合成复听夹具</h1><p>按分配的空表顺序观看。材料不是实际说话。</p><ul>' +
        "".join(entries) + '</ul><p>空表： <a href="form_1.csv">1</a> · '
        '<a href="form_2.csv">2</a> · <a href="form_3.csv">3</a></p>', encoding="utf-8")
    for i, order in enumerate(orders(), 1):
        with (review/f"form_{i}.csv").open("x", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(("clip_id", "mouth_first_sound_first_same_unsure", "notes"))
            w.writerows((k, "", "") for k in order)
    (operator/"condition_key.json").write_text(
        json.dumps(key_data(), indent=2) + "\n", encoding="utf-8")


def verify(root, video):
    review, operator = root/"review", root/"operator"
    assert json.loads((operator/"condition_key.json").read_text()) == key_data()
    with wave.open(str(review/"cue.wav"), "rb") as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()) == (1, 2, RATE, SAMPLES)
        data = f.readframes(SAMPLES)
    vals = struct.unpack(f"<{SAMPLES}h", data)
    assert data == waveform() and next(i for i, v in enumerate(vals) if v) == 34560
    assert sum(bool(v) for v in vals) == RATE * BEEP_FRAMES // FPS
    for i, order in enumerate(orders(), 1):
        with (review/f"form_{i}.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        assert rows == [["clip_id", "mouth_first_sound_first_same_unsure", "notes"]] + [
            [k, "", ""] for k in order]
    assert all({order[i] for order in orders()} == set(REFERENCE) for i in range(len(REFERENCE)))
    assert not (review/"condition_key.json").exists()
    if video:
        video_tools()
    for k, vf in REFERENCE.items():
        assert (review/f"{k}.html").read_text(encoding="utf-8") == page_id(k, vf)
        if not video:
            continue
        file = review/f"{k}.mkv"
        stream_data = json.loads(capture(
            "ffprobe", "-v", "error", "-show_entries",
            "stream=codec_name,codec_type,start_time,avg_frame_rate,sample_rate,channels",
            "-of", "json", file))["streams"]
        v, a = stream_data
        assert (v["codec_name"], v["codec_type"], Q(v["start_time"]), Q(v["avg_frame_rate"])) == (
            "ffv1", "video", 0, FPS)
        assert (a["codec_name"], a["codec_type"], Q(a["start_time"]), int(a["sample_rate"]), a["channels"]) == (
            "pcm_s16le", "audio", 0, RATE, 1)
        stamps = json.loads(capture(
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
            "-show_entries", "frame=best_effort_timestamp_time", "-of", "json", file))["frames"]
        assert tuple(Q(s["best_effort_timestamp_time"]) for s in stamps) == tuple(Q(i, FPS) for i in range(FRAMES))
        packets = json.loads(capture(
            "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_packets",
            "-show_entries", "packet=pts_time,size", "-of", "json", file))["packets"]
        n = 0
        for packet in packets:
            size = int(packet["size"])
            assert size > 0 and size % 2 == 0
            assert abs(Q(packet["pts_time"]) - Q(n, RATE)) <= Q(1, 2000)
            n += size//2
        assert n == SAMPLES
        pcm = capture("ffmpeg", "-v", "error", "-i", file, "-map", "0:a:0", "-c:a",
                      "pcm_s16le", "-f", "s16le", "pipe:1")
        assert pcm == data
        rgb = capture("ffmpeg", "-v", "error", "-i", file, "-map", "0:v:0",
                      "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1")
        stride, px = WIDTH*HEIGHT*3, (65*WIDTH+70)*3
        assert rgb == pictures(vf)
        active = [i for i in range(FRAMES) if rgb[i*stride+px:i*stride+px+3] == bytes(GREEN)]
        assert active == [vf, vf+1]
        print(k, f"video frames={len(stamps)} PCM samples={len(pcm)//2} "
                 f"first_visual_ms={vf*40} first_audio_sample={CUE_SAMPLE}")
    print("checks passed: synthetic material and blank forms, no human ratings")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create", type=Path)
    mode.add_argument("--verify", type=Path)
    ap.add_argument("--video", action="store_true")
    args = ap.parse_args()
    if args.create:
        create(args.create, args.video)
    verify(args.create or args.verify, args.video)
