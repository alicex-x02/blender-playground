"""Compose actual EEVEE strips into a 24 fps comparison. Requires Pillow, FFmpeg and Windows fonts."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, sys, subprocess

root = Path(__file__).resolve().parent
data = json.loads((root / "trajectories.json").read_text(encoding="utf8"))
frames = Path(sys.argv[1])
out = root / "comparison.mp4"
I = data["reference_frame"]
ink = "#102037"
slate = "#20344b"
accent = "#ffbf4d"
pale = "#cbdbee"


def font(file, size):
    return ImageFont.truetype("C:/Windows/Fonts/" + file + ".ttf", size)


bold = font("malgunbd", 14)
title = font("malgunbd", 18)
digits = font("consolab", 16)


def draw(f):
    im = Image.new("RGB", (854, 480), ink)
    d = ImageDraw.Draw(im)

    def label(x, y, t, face=bold, fill="white", a="lm"):
        d.text((x, y), t, font=face, fill=fill, anchor=a)

    label(15, 19, "도미노 연쇄 충돌", title)
    label(185, 20, "F071   |   10번 개입", bold, accent)
    label(653, 20, f"F{f:03d} / 216", digits, pale)
    label(838, 20, f"{(f - 1) / 24:.2f} s", digits, "white", "rm")
    d.rectangle((0, 37, 853, 41), fill="#425973")
    d.rectangle((0, 37, round((f - 1) / 215 * 853), 41), fill="#59d4df")
    x = round((I - 1) / 215 * 853)
    d.rectangle((x - 2, 34, x + 2, 42), fill=accent)
    for i, (key, e) in enumerate(data["experiments"].items()):
        y = 42 + i * 146
        d.rectangle((0, y, 853, y + 25), fill=slate)
        tag = ["원본", "A   /   10번 제거", "B   /   10번 질량 10배"][i]
        label(15, y + 12, tag)
        changed = i and f >= I
        status = ["0.32 kg", "제거됨", "3.20 kg"][i if changed else 0]
        label(505, y + 12, "D10   " + status, bold, accent if changed else pale, "mm")
        fall = e["metrics"]["fall_frames"]
        count = sum(t is not None and t <= f for t in fall.values())
        label(839, y + 12, f"쓰러짐   {count:02d}개", bold, "white", "rm")
        with Image.open(frames / key / f"frame_{f:04d}.png") as row:
            assert row.size == (854, 120)
            im.paste(row, (0, y + 26))
        d.polygon([(499, y + 28), (511, y + 28), (505, y + 36)], fill=accent, outline=ink)
        if changed and f < I + 18:
            d.rounded_rectangle((492, y + 53, 520, y + 105), 5, outline="#e16a00", width=2)
    return im


if len(sys.argv) > 2:
    draw(int(sys.argv[2])).save(frames / "check.png")
else:
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-n",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "854x480",
            "-r",
            "24",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-threads",
            "3",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )
    for f in range(1, data["frame_count"] + 1):
        im = draw(f)
        if f == 108:
            im.save(root / "comparison.png")
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    assert proc.wait() == 0
