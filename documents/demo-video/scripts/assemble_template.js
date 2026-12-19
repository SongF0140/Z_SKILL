// assemble_template.js —— 定稿总装模板：片头卡 + 主段(一镜到底) + 补录段 + 片尾
// 旁白逐句落位（含重叠/缺失/空档校验）→ 字幕切句 → 视频轨拼接 → 音频 amix → 烧字幕 → 合音频。
// 这是 CampusOverflow 案例里实际跑通的版本（去项目细节后的模板）；照「改这里」改就能用。
//
// 用法（放到项目 work 目录，那里有 node_modules / ffmpeg / ffprobe）：
//   node assemble_template.js
// 产出：<outDir>/<outName>.mp4、<outDir>/<outName>.srt、<buildDir>/audio-full.wav、<buildDir>/video-full.mp4、<buildDir>/plan.json
//
// 依赖：ffmpeg / ffprobe（PATH）、script.js（台词表）、voice/<key>.mp3 + voice/durations.json（tts.py 产物）、
//       cap/cards/intro.png + outro.png（cards.js 产物）、各段 raw 录屏。
const { execFileSync } = require('child_process');
const path = require('path');
const fs = require('fs');

// ============================== 改这里 ==============================
const SCRIPT = require('./script');                 // 台词表 { key: '台词' } —— 与 tts.py 同一份
const DUR = require('./voice/durations.json');      // tts.py 产物
const CFG = {
  voiceDir: 'voice',
  cardsDir: 'cap/cards',                            // cards.js 产物：intro.png / outro.png
  buildDir: 'build',
  outDir: '..',                                     // 成片与 srt 输出目录
  outName: '06-XXX-演示视频',
  introPad: 1.5, outroPad: 1.6,                     // 片头/片尾在配音后多留的秒数
  // 主段（一镜到底）：raw 录屏；end = 要保留到的位置（通常是补录段起点 = 该章 start + lead）；lead ≈ 0.4
  main: { raw: 'cap/take-raw.mp4', end: 315.72, lead: 0.4 },
  // 补录段（按顺序接在主段之后、片尾之前）。trim = 截断时长（不填 = 整段）
  clips: [
    { raw: 'cap/clipB-raw.mp4', trim: 31.51 },
    { raw: 'cap/clipD-raw.mp4' },
  ],
  // 最后补录段结尾的收尾停留秒数（c17 停留；末条字幕延长到这里）
  holdAfterLastClip: 5.7,
};
// 旁白落位：[key, at(成片绝对秒)]，按顺序、不重叠。怎么算见 references/01-分镜与旁白.md 第 7 节。
// 下面是 CampusOverflow 的示例（换成自己的，或按同一公式算出来）：
const PLAN = [
  ['intro', 0.35],
  ['c01', 13.31], ['c02', 23.01],
  ['c15b', 321.20],
  ['c16a0', 330.28], ['c16a', 339.86], ['c16b', 346.04],
  ['m0', 360.29], ['m1', 366.39], ['m2', 376.39], ['m3b', 384.99],
  ['c17', 396.14], ['outro', 402.64],
];
// ====================================================================

const FPS = 30;
const ff = (...a) => execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...a], { stdio: 'inherit' });
const probe = f => parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', f], { encoding: 'utf8' }).trim());

const BUILD = path.resolve(CFG.buildDir);
fs.mkdirSync(BUILD, { recursive: true });

// ---------- 时间轴 ----------
const INTRO_DUR = DUR.intro + CFG.introPad;
const OUTRO_DUR = DUR.outro + CFG.outroPad;
const mainDur = Math.min(probe(CFG.main.raw), CFG.main.end);
const clipDur = CFG.clips.map(c => Math.min(probe(c.raw), c.trim ?? Infinity));
const offMain = INTRO_DUR;
const offClips = [];
let cursor = offMain + mainDur;
for (const d of clipDur) { offClips.push(cursor); cursor += d; }
const offOutro = cursor;
const totalDur = offOutro + OUTRO_DUR;
console.log(`intro=${INTRO_DUR.toFixed(2)} main=${mainDur.toFixed(2)} clips=[${clipDur.map(d => d.toFixed(2)).join(', ')}] outro=${OUTRO_DUR.toFixed(2)} total=${totalDur.toFixed(2)}s`);
console.log(`offsets: main@${offMain.toFixed(2)} clips@${offClips.map(o => o.toFixed(2)).join(', ')} outro@${offOutro.toFixed(2)}`);

// ---------- 旁白计划 ----------
const plan = PLAN.map(([key, at]) => ({ key, at, dur: DUR[key], text: SCRIPT[key] || '' }));
let bad = false;
for (let i = 0; i < plan.length; i++) {
  const p = plan[i];
  if (!p.text) { console.error('missing text', p.key); bad = true; }
  if (!p.dur) { console.error('missing dur', p.key); bad = true; }
  if (i + 1 < plan.length && p.at + p.dur > plan[i + 1].at - 0.05) {
    console.error(`OVERLAP ${p.key} ends ${(p.at + p.dur).toFixed(2)} > next ${plan[i + 1].key} @ ${plan[i + 1].at.toFixed(2)}`);
    bad = true;
  }
}
if (bad) process.exit(1);
fs.writeFileSync(path.join(BUILD, 'plan.json'), JSON.stringify(plan.map(({ key, at, dur }) => ({ key, at, dur })), null, 2), 'utf8');

// 空档表（目标：最长 ≤ ~3 s）
let prevEnd = 0, gaps = [];
for (const p of plan) { if (p.at - prevEnd > 0.8) gaps.push(`${prevEnd.toFixed(1)}→${p.at.toFixed(1)}(${(p.at - prevEnd).toFixed(1)}s)`); prevEnd = p.at + p.dur; }
console.log('旁白空档(>0.8s):', gaps.join(' | ') || 'none');

// ---------- 字幕切句 ----------
const weight = s => {
  let w = 0;
  for (const ch of Array.from(s)) {
    if (/[\u4e00-\u9fff]/.test(ch)) w += 1;
    else if (/[0-9A-Za-z]/.test(ch)) w += 0.5;
    else if (/[，。！？；：、「」（）]/.test(ch)) w += 0.08;
  }
  return w;
};
const HARD = 25, MERGE = 22.5;   // 单条权重上限 / 合并上限（中英混排句可到 22–25；太大就折行）
function chunks(text) {
  const clauses = text.split(/(?<=[。！？；，：])/).map(s => s.trim()).filter(Boolean);
  const out = [];
  for (const c of clauses) {
    if (weight(c) <= HARD) { out.push(c); continue; }
    const n = Math.ceil(weight(c) / HARD), target = weight(c) / n;
    let cur = '';
    for (const ch of Array.from(c)) {
      if (weight(cur + ch) > target && cur.trim() && weight(cur) >= target * 0.75) { out.push(cur.trim()); cur = ''; }
      cur += ch;
    }
    if (cur.trim()) out.push(cur.trim());
  }
  const merged = [];
  for (const c of out) {
    const last = merged[merged.length - 1];
    if (last && weight(last + c) <= MERGE && !/[。！？；：]$/.test(last)) merged[merged.length - 1] = last + c;
    else merged.push(c);
  }
  return merged;
}
// 末条延长：到下一句 at−0.12（上限 +11.5s），用于动作收尾/停留
function makeCues(p, nextAt) {
  const parts = chunks(p.text);
  const totalW = parts.reduce((a, s) => a + weight(s), 0) || 1;
  let t = p.at; const out = [];
  for (const s of parts) { const d = (weight(s) / totalW) * p.dur; out.push({ start: t, end: t + d, text: s }); t += d; }
  if (out.length && nextAt !== undefined) {
    const narrEnd = p.at + p.dur, holdTo = Math.min(nextAt - 0.12, narrEnd + 11.5);
    if (holdTo > narrEnd + 0.4) out[out.length - 1].end = holdTo;
  }
  return out;
}
const cues = [];
for (let i = 0; i < plan.length; i++) {
  const nextAt = i + 1 < plan.length ? plan[i + 1].at : undefined;
  for (const c of makeCues(plan[i], nextAt)) cues.push(c);
}
const fmtTS = t => {
  const ms = Math.max(0, Math.round(t * 1000));
  const h = Math.floor(ms / 3600000), m = Math.floor((ms % 3600000) / 60000), s = Math.floor((ms % 60000) / 1000), r = ms % 1000;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(r).padStart(3, '0')}`;
};
const SRT = path.join(CFG.outDir, `${CFG.outName}.srt`);
fs.writeFileSync(SRT, '\ufeff' + cues.map((c, i) => `${i + 1}\n${fmtTS(c.start)} --> ${fmtTS(c.end)}\n${c.text}\n`).join('\n'), 'utf8');
const maxW = Math.max(...cues.map(c => weight(c.text)));
const short = cues.filter(c => c.text.length <= 4);
const sym = cues.filter(c => /[<>{}]/.test(c.text) || /script|alert|\(\)/.test(c.text));
console.log(`字幕 ${cues.length} 条 | 最大权重 ${maxW.toFixed(1)} | 过短 ${short.length} | 可疑符号 ${sym.length} → ${SRT}`);
if (short.length) console.log('  过短条:', JSON.stringify(short.map(c => c.text)));
if (sym.length) console.log('  可疑条:', JSON.stringify(sym.map(c => c.text)));

// ---------- 音频（一次 amix 逐句落位） ----------
const SR = 48000;
const aIn = ['-f', 'lavfi', '-i', `anullsrc=r=${SR}:cl=mono:d=${(totalDur + 0.8).toFixed(3)}`];
plan.forEach(p => aIn.push('-i', path.join(CFG.voiceDir, `${p.key}.mp3`)));
const chains = [], mix = ['[0:a]'];
plan.forEach((p, i) => {
  const ms = Math.max(0, Math.round(p.at * 1000));
  chains.push(`[${i + 1}:a]aresample=${SR},aformat=channel_layouts=mono,adelay=${ms}|${ms}[a${i}]`);
  mix.push(`[a${i}]`);
});
const fullAudio = path.join(BUILD, 'audio-full.wav');
ff(...aIn, '-filter_complex',
  `${chains.join(';')};${mix.join('')}amix=inputs=${plan.length + 1}:normalize=0:duration=first,atrim=0:${totalDur.toFixed(3)}[aout]`,
  '-map', '[aout]', '-c:a', 'pcm_s16le', '-ar', String(SR), '-ac', '1', fullAudio);
console.log('音频组装完成:', probe(fullAudio).toFixed(2), 's');

// ---------- 视频轨 ----------
const VENC = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-an'];
const SCALE = `scale=1920:960:flags=lanczos,pad=1920:1080:0:0:color=0x05070A,fps=${FPS}`;
const introClip = path.join(BUILD, 'v-intro.mp4');
const outroClip = path.join(BUILD, 'v-outro.mp4');
ff('-loop', '1', '-i', path.join(CFG.cardsDir, 'intro.png'), '-t', INTRO_DUR.toFixed(3), '-vf', `fps=${FPS},fade=t=in:st=0:d=0.5`, ...VENC, introClip);
ff('-loop', '1', '-i', path.join(CFG.cardsDir, 'outro.png'), '-t', OUTRO_DUR.toFixed(3), '-vf', `fps=${FPS},fade=t=out:st=${(OUTRO_DUR - 0.7).toFixed(3)}:d=0.7`, ...VENC, outroClip);
const segs = [introClip];
const mainClip = path.join(BUILD, 'v-main.mp4');
ff('-i', CFG.main.raw, '-vf', SCALE, '-t', mainDur.toFixed(3), ...VENC, mainClip);
segs.push(mainClip);
CFG.clips.forEach((c, i) => {
  const out = path.join(BUILD, `v-clip${i + 1}.mp4`);
  ff('-i', c.raw, '-vf', SCALE, '-t', clipDur[i].toFixed(3), ...VENC, out);
  segs.push(out);
});
segs.push(outroClip);
const listV = path.join(BUILD, 'video-list.txt');
fs.writeFileSync(listV, segs.map(f => `file '${f.replace(/\\/g, '/')}'`).join('\n'), 'utf8');
const fullVideo = path.join(BUILD, 'video-full.mp4');
ff('-f', 'concat', '-safe', '0', '-i', listV, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-an', fullVideo);
console.log('视频轨组装完成:', probe(fullVideo).toFixed(2), 's');

// ---------- 烧字幕 + 合音频 ----------
const STYLE = ['FontName=Microsoft YaHei', 'FontSize=13', 'PrimaryColour=&H00FFFFFF', 'BackColour=&H80000000',
  'BorderStyle=3', 'Outline=0', 'Shadow=0', 'MarginV=11', 'MarginL=60', 'MarginR=60', 'Alignment=2'].join(',');
const subPath = SRT.replace(/\\/g, '/').replace(/:/g, '\\:');
const FINAL = path.join(CFG.outDir, `${CFG.outName}.mp4`);
ff('-i', fullVideo, '-i', fullAudio,
  '-vf', `subtitles='${subPath}':force_style='${STYLE}'`,
  '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30',
  '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', FINAL);
console.log('成片:', FINAL, probe(FINAL).toFixed(2), 's');
