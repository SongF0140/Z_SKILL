"""逐句 TTS：script.js → voice/<key>.mp3 + voice/durations.json

用法：
  python tts.py --script script.js --out voice [--voice zh-CN-YunxiNeural] [--rate +0%] [--force]

- script.js 是 Node 能 require 的模块：module.exports = { key: '台词', ... }
- 逐句缓存：voice/<key>.mp3 已存在就跳过（改一句就删对应 mp3 再跑，只重合成那一条）；--force 全部重合成。
- 时长表 durations.json = 下一步排期的唯一依据（不要按字数估）。
- 依赖：pip install edge-tts；node / ffprobe 在 PATH。
"""
import argparse
import asyncio
import json
import os
import subprocess
import sys

import edge_tts


def load_script(path: str) -> dict:
    d = os.path.dirname(os.path.abspath(path))
    base = os.path.basename(path)
    r = subprocess.run(
        ["node", "-e", f"console.log(JSON.stringify(require('./{base}')))"],
        cwd=d, capture_output=True, text=True, encoding="utf-8", check=False,
    )
    if r.returncode != 0:
        raise SystemExit(f"读取 {path} 失败：{r.stderr[:400]}")
    return json.loads(r.stdout)


def main() -> int:
    ap = argparse.ArgumentParser(description="逐句 TTS 合成")
    ap.add_argument("--script", default="script.js")
    ap.add_argument("--out", default="voice")
    ap.add_argument("--voice", default="zh-CN-YunxiNeural")
    ap.add_argument("--rate", default="+0%")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    lines = load_script(a.script)
    os.makedirs(a.out, exist_ok=True)
    meta, total = {}, 0.0
    for key, text in lines.items():
        path = os.path.join(a.out, f"{key}.mp3")
        if a.force or not os.path.exists(path):
            asyncio.run(edge_tts.Communicate(text, a.voice, rate=a.rate).save(path))
        dur = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, check=False).stdout.strip())
        meta[key] = round(dur, 2)
        total += dur
        print(f"{key:8s} {dur:6.2f}s {len(text):4d} 字")
    with open(os.path.join(a.out, "durations.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print("配音总时长", round(total, 2), "秒 =", f"{int(total // 60)}分{int(total % 60)}秒")
    return 0


if __name__ == "__main__":
    sys.exit(main())
