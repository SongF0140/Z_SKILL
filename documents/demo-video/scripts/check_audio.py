"""旁白连续性 & 截断检查。

用法：
  python check_audio.py <video|audio> [--bin 0.5] [--from 0] [--to end] [--gap 1.2] [--thr -55]
      → 逐 bin 的 RMS(dB)（按行打印）+ 连续静音段（>= gap 秒）+ 汇总（总静音 / 最长空档）
  python check_audio.py <video|audio> --plan build/plan.json --voice voice [--tol 0.4]
      → 对 plan 里每句：TTS 文件的有声时长 vs 成片 [at, at+dur+0.8] 窗内的有声时长；
        差 > tol 报 TRUNCATED（被截/被压），几乎没声报 MISSING。
plan.json 由 assemble_template.js 写出：[{key, at, dur}, ...]
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

SR = 16000


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def spans(a, thr=0.004, merge_gap=0.35):
    """有声区间：|x|>thr 的连续段（间隔 < merge_gap 的合并）。"""
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return []
    out, s, p = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - p > merge_gap * SR:
            out.append((s / SR, p / SR))
            s = i
        p = i
    out.append((s / SR, p / SR))
    return out


def audible(a, thr=0.004):
    return sum(e - s for s, e in spans(a, thr))


def main() -> int:
    ap = argparse.ArgumentParser(description="旁白连续性 & 截断检查")
    ap.add_argument("media")
    ap.add_argument("--bin", type=float, default=0.5)
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=0.0)
    ap.add_argument("--gap", type=float, default=1.2)
    ap.add_argument("--thr", type=float, default=-55.0, help="RMS 低于此 dB 记为静音")
    ap.add_argument("--plan", default="")
    ap.add_argument("--voice", default="voice")
    ap.add_argument("--tol", type=float, default=0.4)
    a = ap.parse_args()

    x = decode(a.media)
    dur = len(x) / SR
    t1 = a.t1 or dur
    print(f"media {os.path.basename(a.media)} | decoded {dur:.2f}s | window {a.t0:.1f}..{t1:.1f} | bin={a.bin}")

    # ---- 逐 bin RMS + 静音段 ----
    silent_runs, cur = [], 0.0
    t = a.t0
    row = []
    while t < t1 - 1e-6:
        seg = x[int(t * SR):int(min(t + a.bin, t1) * SR)]
        r = 20 * np.log10(max(1e-6, float(np.sqrt((seg ** 2).mean())))) if len(seg) else -120.0
        row.append(f"{t:.1f}:{r:.0f}")
        if r < a.thr:
            cur += a.bin
        else:
            if cur >= a.gap:
                silent_runs.append((t - cur, cur))
            cur = 0.0
        t += a.bin
    if cur >= a.gap:
        silent_runs.append((t1 - cur, cur))
    for i in range(0, len(row), 10):
        print(" ".join(row[i:i + 10]))
    total_silent = sum(d for _, d in silent_runs)
    longest = max([d for _, d in silent_runs], default=0.0)
    print(f"静音段(>={a.gap}s): {len(silent_runs)} 段 | 总静音 {total_silent:.1f}s | 最长 {longest:.2f}s")
    for s, d in silent_runs:
        print(f"  {s:.1f} → {s + d:.1f}  ({d:.1f}s)")

    # ---- 逐句对照 TTS（抓截断/漏句） ----
    if a.plan:
        plan = json.load(open(a.plan, encoding="utf-8"))
        print(f"--plan: {len(plan)} 句 ── TTS 有声 vs 成片该位置有声（tol {a.tol}s）")
        bad = 0
        for p in plan:
            key, at, d = p["key"], float(p["at"]), float(p.get("dur", 0))
            f = os.path.join(a.voice, f"{key}.mp3")
            if not os.path.exists(f):
                print(f"  {key:8s} at={at:7.2f}  TTS 文件缺失 {f}")
                bad += 1
                continue
            ta = audible(decode(f))
            fa = audible(x[int(at * SR):int((at + d + 0.8) * SR)])
            diff = fa - ta
            flag = ""
            if fa < 0.2:
                flag = "  <-- MISSING（成片里几乎没声）"
                bad += 1
            elif diff < -a.tol:
                flag = f"  <-- TRUNCATED（少 {abs(diff):.2f}s）"
                bad += 1
            print(f"  {key:8s} at={at:7.2f}  TTS {ta:5.2f}s  成片 {fa:5.2f}s  差 {diff:+.2f}s{flag}")
        print(f"--plan 结论: 异常 {bad} 句")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
