// hud.js —— 页面叠加层：只保留（1）鼠标光圈（2）右下角小水印；不要顶部条/底部字幕条。
// 用法：await page.evaluate(OVERLAY_V3)（common.js 的 inject(page) 已封装）。每次导航/切页后重挂。
const CFG = (() => { try { return require('./cfg'); } catch (e) { return {}; } })();
const WM = process.env.DEMO_VIDEO_WM || CFG.WATERMARK || 'Demo · 2026-01-01';

const OVERLAY_V3 = `
(function () {
  if (window.__HUD && window.__HUD.v3) return 'existing';
  const cv = document.createElement('canvas');
  cv.width = innerWidth; cv.height = innerHeight;
  cv.style.cssText = 'position:fixed;left:0;top:0;width:' + innerWidth + 'px;height:' + innerHeight + 'px;z-index:2147483647;pointer-events:none;';
  document.documentElement.appendChild(cv);
  const cx = cv.getContext('2d', { alpha: true });
  const m = { x: innerWidth * 0.55, y: innerHeight * 0.5, down: false, show: true };
  window.addEventListener('mousemove', e => { m.x = e.clientX; m.y = e.clientY; }, true);
  window.addEventListener('mousedown', () => { m.down = true; }, true);
  window.addEventListener('mouseup', () => { m.down = false; }, true);
  function rr(x, y, w, h, r) { cx.beginPath(); cx.moveTo(x + r, y); cx.arcTo(x + w, y, x + w, y + h, r); cx.arcTo(x + w, y + h, x, y + h, r); cx.arcTo(x, y + h, x, y, r); cx.arcTo(x, y, x + w, y, r); cx.closePath(); }
  function draw() {
    requestAnimationFrame(draw);
    const w = cv.width, h = cv.height;
    cx.clearRect(0, 0, w, h);
    if (m.show) {
      const r = m.down ? 20 : 13;
      cx.beginPath(); cx.arc(m.x, m.y, r, 0, Math.PI * 2);
      cx.fillStyle = m.down ? 'rgba(53,208,127,0.42)' : 'rgba(53,208,127,0.16)'; cx.fill();
      cx.lineWidth = 3; cx.strokeStyle = m.down ? 'rgba(53,208,127,1)' : 'rgba(53,208,127,0.92)'; cx.stroke();
    }
    // 右下角极简水印（不压内容区，仅在边角）
    cx.font = '500 13px "Microsoft YaHei"';
    const txt = '__WM__';
    const tw = cx.measureText(txt).width;
    cx.fillStyle = 'rgba(0,0,0,0.38)'; rr(w - tw - 22, h - 28, tw + 16, 20, 5); cx.fill();
    cx.fillStyle = 'rgba(255,255,255,0.82)'; cx.fillText(txt, w - tw - 14, h - 13);
  }
  draw();
  window.__HUD = {
    v3: true,
    set() {},                       // 兼容旧调用：v3 不再显示顶部条
    note() {},                      // 兼容旧调用：不再显示底部字幕
    hideCursor(v) { m.show = !v; },
  };
  return 'injected';
})();
`.replace('__WM__', String(WM).replace(/\\/g, '\\\\').replace(/'/g, "\\'"));

module.exports = { OVERLAY_V3 };
