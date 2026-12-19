// cards.js —— 片头/片尾卡：1920×1080 静帧（底部 120px 深色黑带留给字幕）。
// 改下面 CFG 即可；如需调版面改 CSS / html 片段。
// 用法：在项目 work 目录（有 node_modules，能 require('playwright-core')）下：
//   node <skill>/scripts/cards.js [输出目录，默认 ./cap/cards]
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');

const CFG = {
  kicker: '《软件工程》课程团队项目 · 结项演示',
  title: 'CampusOverflow AI',
  subtitle: '让高校课程问答可沉淀、让 AI 辅助可审计的受控问答社区',
  team: 'Team 06 · 成员甲 · 成员乙 · 成员丙',
  // 三张卡： [标题, 地址, 功能短语] —— 不要写账号/口令
  cards: [
    ['学生端', '106.54.208.203:3000', '提问与 AI 参考 · 回答采纳 · 榜单与课程助手'],
    ['教师端', '106.54.208.203:3010', '课程管理 · 教材知识库 · 课程问答'],
    ['管理端', '106.54.208.203:3020', '治理总览 · 审核审批 · Agent 运行记录'],
  ],
  introNote: '本次演示用一条连续的操作流程，走完学生端提问与 AI 参考、教师端回答与采纳、榜单与课程助手、管理端审批与 Agent 审计。',
  introFoot: '录制日期 2026-12-15 · 全部画面为公网环境实时操作',
  outroThanks: '谢谢各位老师与同学',
  outroSub: '请批评指正',
  outroChips: ['106.54.208.203:3000', ':3010', ':3020', 'github.com/org/repo'],
};

const OUT = process.argv[2] ? path.resolve(process.argv[2]) : path.join(process.cwd(), 'cap', 'cards');
fs.mkdirSync(OUT, { recursive: true });

const CSS = `
  *{margin:0;padding:0;box-sizing:border-box}
  html,body{width:1920px;height:1080px;overflow:hidden}
  body{background:#0B0F14;color:#EDF3F8;font-family:"Microsoft YaHei",sans-serif;position:relative}
  .band{position:absolute;left:0;right:0;bottom:0;height:120px;background:#05070A}
  .k{font:700 24px "Microsoft YaHei";letter-spacing:.18em;color:#6BDAFF}
  .big{font:800 92px "Microsoft YaHei";line-height:1.12;letter-spacing:-.01em}
  .sub{font:500 32px "Microsoft YaHei";color:#A9B6C3;line-height:1.5}
  .card{background:#141B24;border:1px solid #24303C;border-radius:16px;padding:22px 28px}
  .card .n{font:700 18px "Microsoft YaHei";color:#6BDAFF;margin-bottom:8px}
  .mono{font-family:Consolas,monospace;color:#7FE6A8}
  .chip{display:inline-block;margin:0 10px 10px 0;padding:6px 16px;border-radius:999px;background:#12212A;color:#7FE6A8;font:600 20px Consolas,"Microsoft YaHei"}
`;

const intro = `
  <div class="band"></div>
  <div style="position:absolute;left:110px;top:110px;right:110px">
    <div class="k">${CFG.kicker}</div>
    <div class="big" style="margin-top:16px;font-size:100px">${CFG.title}</div>
    <div class="sub" style="margin-top:16px">${CFG.subtitle}</div>
    <div style="margin-top:22px;font:600 24px 'Microsoft YaHei';color:#9FB3C4">${CFG.team}</div>
  </div>
  <div style="position:absolute;left:110px;top:470px;right:110px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:22px">
    ${CFG.cards.map(([n, u, d]) => `<div class="card"><div class="n">${n}</div><div class="mono" style="font:600 22px Consolas">${u}</div><div style="margin-top:8px;font:400 20px 'Microsoft YaHei';color:#93A4B4">${d}</div></div>`).join('')}
  </div>
  <div style="position:absolute;left:110px;top:700px;right:110px;font:500 23px 'Microsoft YaHei';color:#9FB3C4;line-height:1.6">
    ${CFG.introNote}
  </div>
  <div style="position:absolute;left:110px;top:860px;font:400 20px 'Microsoft YaHei';color:#5F6E7C">${CFG.introFoot}</div>
`;

const outro = `
  <div class="band"></div>
  <div style="position:absolute;left:0;right:0;top:0;height:960px;display:flex;flex-direction:column;align-items:center;justify-content:center">
    <div class="k">${CFG.team}</div>
    <div class="big" style="margin-top:20px;font-size:86px">${CFG.outroThanks}</div>
    <div class="sub" style="margin-top:16px">${CFG.outroSub}</div>
    <div style="margin-top:46px;text-align:center">
      ${CFG.outroChips.map(c => `<span class="chip">${c}</span>`).join('')}
    </div>
  </div>
`;

(async () => {
  const b = await chromium.launch({ channel: 'chrome', headless: true });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  for (const [name, html] of [['intro', intro], ['outro', outro]]) {
    await p.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${html}</body></html>`, { waitUntil: 'load' });
    await p.waitForTimeout(500);
    await p.screenshot({ path: path.join(OUT, name + '.png') });
    console.log('card', name, '→', path.join(OUT, name + '.png'));
  }
  await b.close();
})().catch(e => { console.error('ERR', e.stack || e.message); process.exit(1); });
