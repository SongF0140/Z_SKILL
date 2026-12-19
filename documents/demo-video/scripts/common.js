// common.js —— 录屏公共件：启动 Chrome（固定窗口/视口）、挂叠加层、登录、慢速输入、滚动。
// 依赖同目录的 cfg.js（由 cfg.example.js 拷来）与 hud.js。
const { chromium } = require('playwright-core');
const { OVERLAY_V3 } = require('./hud');
const CFG = require('./cfg');

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function launch() {
  return chromium.launch({
    channel: 'chrome', headless: false,
    args: [
      `--window-size=${CFG.CLIENT_W + 16},${CFG.CLIENT_H + 140}`,
      '--window-position=10,10',
      '--force-device-scale-factor=1',
      '--hide-scrollbars', '--no-first-run',
    ],
  });
}

async function newPage(browser, { width = CFG.CLIENT_W, height = CFG.CLIENT_H, onDialog } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, locale: 'zh-CN', timezoneId: 'Asia/Shanghai' });
  const page = await ctx.newPage();
  page.setDefaultTimeout(30000);
  page.on('dialog', d => { onDialog && onDialog(d.message()); d.dismiss().catch(() => { }); });
  page.__ctx = ctx;
  return page;
}

async function inject(page) {
  try { return await page.evaluate(OVERLAY_V3); } catch (e) { return 'fail'; }
}

async function goto(page, url, wait = 2400) {
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  await sleep(wait);
  await inject(page);
}

// 登录（带重试：偶发提交未生效时重填一次；失败请按返回值判断）
async function login(page, port, account, { base = CFG.BASE, tries = 4 } = {}) {
  for (let attempt = 0; attempt < tries; attempt++) {
    await page.goto(`${base}:${port}/auth/login`, { waitUntil: 'domcontentloaded' });
    await sleep(1500);
    await inject(page);
    await page.fill('input[name="account"]', account);
    await page.fill('input[name="password"]', CFG.PASSWORD);
    await sleep(400);
    await page.click('button[type="submit"]');
    await page.waitForURL(u => !u.toString().includes('/auth/login'), { timeout: 8000 }).catch(() => { });
    await sleep(1200);
    if (!page.url().includes('/auth/login')) { await inject(page); return true; }
  }
  return false;
}

// 慢速输入（上镜用）：逐字 type + 间隔；cps = 字/秒（24–30 合适）
async function typeSlow(loc, text, cps = 26) {
  for (const ch of Array.from(text)) {
    await loc.type(ch, { delay: 0 }).catch(() => { });
    await sleep(1000 / cps);
  }
}

// 滚轮：先把鼠标移到内容区再滚，避免滚到别的容器
async function scroll(page, dy = 300, ms = 900, x = 720, y = 420) {
  await page.mouse.move(x, y, { steps: 8 });
  await page.mouse.wheel(0, dy);
  await sleep(ms);
}

// 点击前先滑到元素中心（光标圈才有"移过去点"的动作感）；不在视口先滚进来
async function glideTo(page, loc, ms = 150) {
  let box = null;
  try { box = await loc.boundingBox(); } catch (e) { }
  if (!box) { try { await loc.scrollIntoViewIfNeeded(); await sleep(300); box = await loc.boundingBox(); } catch (e) { } }
  if (!box) return null;
  const x = box.x + box.width / 2, y = box.y + box.height / 2;
  await page.mouse.move(x, y, { steps: 14 });
  await sleep(ms);
  return box;
}
async function click(page, loc, ms = 500) {
  const b = await glideTo(page, loc, 140);
  if (b) await loc.click(); else await loc.click();
  await sleep(ms);
}

function tools(page) {
  return {
    glide: (loc, ms) => glideTo(page, loc, ms),
    click: (loc, ms) => click(page, loc, ms),
    typeSlow: (loc, text, cps) => typeSlow(loc, text, cps),
    scroll: (dy, ms) => scroll(page, dy, ms),
  };
}

module.exports = { launch, newPage, inject, goto, login, typeSlow, scroll, glideTo, click, tools, sleep, CFG };
