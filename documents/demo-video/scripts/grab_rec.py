"""mss 抓屏录制器：Python 用 mss 拿原始像素 → ffmpeg 走 stdin 编码 mp4。

STOP 通过控制文件触发（不在 stdin 上读），避免 UIAccess 环境下命名管道阻塞。
用法：py grab_rec.py <out.mp4> <x> <y> <w> <h> <fps> <stopFile>
"""
import sys
import os
import time
import subprocess

import mss as mss_mod

MSS = getattr(mss_mod, "MSS", None) or getattr(mss_mod, "mss", None)


def main() -> int:
    out = sys.argv[1]
    x, y, w, h, fps = (int(v) for v in sys.argv[2:7])
    stop_file = sys.argv[7]
    try:
        os.remove(stop_file)
    except OSError:
        pass

    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(fps), "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(fps),
        out,
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 看门狗：最长 30 分钟
    started = time.time()
    frames = 0
    interval = 1.0 / fps
    next_t = time.perf_counter()
    sct = MSS()
    mon = {"left": x, "top": y, "width": w, "height": h}
    try:
        while True:
            if os.path.exists(stop_file) or time.time() - started > 1800:
                break
            shot = sct.grab(mon)
            try:
                ff.stdin.write(shot.bgra)
            except (BrokenPipeError, OSError):
                break
            frames += 1
            next_t += interval
            delay = next_t - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                next_t = time.perf_counter()
    finally:
        try:
            ff.stdin.close()
        except Exception:
            pass
        try:
            ff.wait(timeout=60)
        except Exception:
            try:
                ff.kill()
            except Exception:
                pass
    print(f"frames={frames} seconds={time.time()-started:.1f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
