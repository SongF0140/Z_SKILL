// grab.js —— 区域抓帧录制引擎：Node 只做"看门狗 + 收尾"，像素采集在独立 Python 进程（mss 10fps → ffmpeg stdin）。
// 依赖：python 里装了 mss；ffmpeg 在 PATH。python 不在 PATH 时用环境变量 DEMO_VIDEO_PY 指过去。
const { execFileSync, spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const FPS = 10;
const PY = process.env.DEMO_VIDEO_PY || 'python';

class Grabber {
  // outFile: 输出 mp4；region: {x,y,w,h} 桌面原生像素（cfg.REGION）
  constructor(outFile, region) {
    this.outFile = outFile;
    this.region = region;
    this.stopFile = outFile + '.stop';
    this.proc = null;
    try { fs.unlinkSync(outFile); } catch (e) { }
    try { fs.unlinkSync(this.stopFile); } catch (e) { }
  }
  start() {
    const r = this.region;
    this.proc = spawn(PY, [path.join(__dirname, 'grab_rec.py'), this.outFile, r.x, r.y, r.w, r.h, FPS, this.stopFile], { stdio: 'ignore' });
    this.t0 = Date.now();
    return this;
  }
  elapsed() { return (Date.now() - this.t0) / 1000; }
  async stop() {
    if (!this.proc) return null;
    fs.writeFileSync(this.stopFile, '1');
    const p = this.proc;
    this.proc = null;
    const closed = await Promise.race([
      new Promise(res => p.on('close', res)),
      new Promise(res => setTimeout(() => { try { p.kill(); } catch (e) { } res('killed'); }, 25000)),
    ]);
    return { closed, seconds: this.elapsed(), file: this.outFile };
  }
}

function probe(file) {
  return parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', file], { encoding: 'utf8' }).trim());
}

module.exports = { Grabber, probe, FPS };
