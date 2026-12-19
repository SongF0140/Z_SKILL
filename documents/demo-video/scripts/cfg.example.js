// cfg.example.js —— 拷成 cfg.js 后按自己的项目改。
// 被 common.js / hud.js / 录制脚本引用；窗口位置与抓帧区域必须校准（见 references/02-录屏与现场.md）。
module.exports = {
  BASE: 'http://127.0.0.1',          // 站点根（不含端口）
  PASSWORD: 'YOUR_DEMO_PASSWORD',    // 演示口令：只在录制脚本里用，**不要出现在台词/片头卡/字幕**
  CLIENT_W: 1440,                    // 视口宽
  CLIENT_H: 740,                     // 视口高
  // 抓帧区域：桌面原生像素 {x,y,w,h}。校准方法：
  //   窗口 --window-position=10,10、--window-size=(CLIENT_W+16)x(CLIENT_H+140)
  //   → 浏览器内容区约在 (18, 97)，宽 CLIENT_W、高 CLIENT_H-6。换机器/缩放/窗口位置后重校。
  REGION: { x: 18, y: 97, w: 1440, h: 734 },
  PORTS: { student: 3000, teacher: 3010, admin: 3020 },
  WATERMARK: 'CampusOverflow · 2026-12-15', // 右下角小水印（hud.js 用；也可用环境变量 DEMO_VIDEO_WM 覆盖）
};
