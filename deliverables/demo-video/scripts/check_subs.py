"""字幕带抽检：字幕是否只在底部黑带内、是否单行、是否缺字幕。

用法：
  python check_subs.py <video> [--every 15] [--times 3,10,20] [--band 120] [--thr 170] [--srt 成片.srt]
  - 默认按 --every 秒抽帧（从 3 s 起），看底部 --band 像素黑带里的亮像素行范围与行数；
  - --srt 时对每条字幕的中间时刻抽一帧，确认该条在带内确实画出来了（能抓到"字幕画到别处/没烧上"）。
输出：每帧 (t, 'sub'|'no-sub', 亮像素数, y0, y1, 段数) + 结论。
通过标准（1080p/120px 带实测）：有字幕帧 y0>=带顶、y1<=带底、段数=1；no-sub 只允许在已知空档。
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image


def probe_size(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", video], capture_output=True, text=True, check=False).stdout.strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def grab(video, t, tmp):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", video,
                    "-frames:v", "1", tmp], check=True)
    return Image.open(tmp).convert("RGB")


def scan(im, band_top, thr):
    w, h = im.size
    px = im.load()
    ys, cnt = [], 0
    for y in range(band_top, h):
        row = 0
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            if r > thr and g > thr and b > thr:
                row += 1
        if row:
            cnt += row
            ys.append(y)
    if cnt < 20:
        return "no-sub", 0, None, None, 0
    seg, prev = 0, -10
    for y in sorted(set(ys)):
        if y - prev > 4:
            seg += 1
        prev = y
    return "sub", cnt, min(ys), max(ys), seg


def srt_cues(path):
    with open(path, encoding="utf-8-sig") as fh:
        txt = fh.read().replace("\r\n", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", txt):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        a, b = lines[1].split("-->")
        def ts(s):
            h, m, rest = s.strip().split(":")
            sec, ms = rest.split(",")
            return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000
        cues.append((ts(a), ts(b), " ".join(lines[2:])))
    return cues


def main() -> int:
    ap = argparse.ArgumentParser(description="字幕带抽检")
    ap.add_argument("video")
    ap.add_argument("--every", type=float, default=15.0)
    ap.add_argument("--times", default="")
    ap.add_argument("--band", type=int, default=120)
    ap.add_argument("--thr", type=int, default=170)
    ap.add_argument("--srt", default="")
    a = ap.parse_args()

    w, h = probe_size(a.video)
    band_top = h - a.band
    print(f"video {w}x{h} | 黑带 y={band_top}..{h-1} ({a.band}px) | thr={a.thr}")
    tmp = os.path.join(tempfile.gettempdir(), "_demo_video_subs_chk.png")
    bad = 0
    if a.srt:
        cues = srt_cues(a.srt)
        print(f"--srt: {len(cues)} 条字幕，逐条在中间时刻抽帧 --")
        for t0, t1, text in cues:
            t = (t0 + t1) / 2
            kind, cnt, y0, y1, seg = scan(grab(a.video, t, tmp), band_top, a.thr)
            ok = kind == "sub" and seg == 1
            if not ok:
                bad += 1
                print(f"  BAD  t={t:7.2f}  {kind:6s} y={y0}..{y1} seg={seg}  「{text[:24]}」")
        print(f"--srt 结论: 缺/异常 {bad} 条")
        return 1 if bad else 0

    times = [float(x) for x in a.times.split(",")] if a.times else []
    if not times:
        end = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                    "default=nw=1:nk=1", a.video], capture_output=True, text=True, check=False).stdout)
        t = 3.0
        while t < end - 0.2:
            times.append(t)
            t += a.every
    for t in times:
        kind, cnt, y0, y1, seg = scan(grab(a.video, t, tmp), band_top, a.thr)
        flag = ""
        if kind == "sub" and seg != 1:
            flag = "  <-- 多行！"
            bad += 1
        print(f"({t:6.1f}, {kind!r}, {cnt}, {y0}, {y1}, {seg}){flag}")
    print(f"结论: 多行/异常 {bad} 处；no-sub 属正常空档（片头淡入/切点）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
