#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""通用领域知识地图生成器。

用法：
    python gen_knowledge_map.py spec.json <输出目录>
    python gen_knowledge_map.py spec.json <输出目录> --notes

spec.json 结构：
{
  "domain": "RAG",
  "blocks": [
    {"title": "相似度度量", "note": "相似度度量",
     "subs": ["cosine 归一化点积", "内积 dot", "欧氏 L2", "曼哈顿 L1"]}
  ]
}

产出：
    <输出目录>/全景.excalidraw       中心-卫星簇知识图
    <输出目录>/*.md                  每个板块一篇笔记骨架（--notes 时）
"""
import json, math, os, random, sys

R_BLOCK = 760.0
R_SUB = 300.0
SUB_SPREAD = math.radians(88)
FS_ROOT, FS_B, FS_S = 30, 17, 13
COLLISION_ROUNDS = 1600

_seq = [0]
def uid(p="e"):
    _seq[0] += 1
    return f"{p}{_seq[0]}"

def sd():
    return random.randint(1, 2 ** 31 - 1)

def tw(text, fs):
    w = 0.0
    for c in text:
        w += 1.06 if ord(c) > 0x2E80 else 0.64
    return w * fs + 34

class Builder:
    def __init__(self):
        self.els = []

    def node(self, text, cx, cy, fs, link, bold):
        w, h = tw(text, fs), fs * 2.35
        rid, tid = uid("r"), uid("t")
        x, y = cx - w / 2, cy - h / 2
        self.els.append({
            "id": rid, "type": "rectangle", "x": x, "y": y, "width": w, "height": h, "angle": 0,
            "strokeColor": "#1e1e1e", "backgroundColor": "#ffffff", "fillStyle": "solid",
            "strokeWidth": 2.6 if bold else 1.35, "strokeStyle": "solid",
            "roughness": 1, "opacity": 100, "groupIds": [], "roundness": {"type": 3},
            "seed": sd(), "version": 1, "versionNonce": sd(), "isDeleted": False,
            "boundElements": [{"type": "text", "id": tid}],
            "updated": 1796449000000, "link": link, "locked": False,
        })
        self.els.append({
            "id": tid, "type": "text", "x": x + 8, "y": y + h / 2 - fs * 0.62,
            "width": w - 16, "height": fs * 1.3, "angle": 0,
            "strokeColor": "#1e1e1e", "backgroundColor": "transparent", "fillStyle": "solid",
            "strokeWidth": 2, "strokeStyle": "solid", "roughness": 1, "opacity": 100,
            "groupIds": [], "roundness": None, "seed": sd(), "version": 1,
            "versionNonce": sd(), "isDeleted": False, "boundElements": [],
            "updated": 1796449000000, "link": None, "locked": False,
            "text": text, "fontSize": fs, "fontFamily": 1, "textAlign": "center",
            "verticalAlign": "middle", "containerId": rid, "originalText": text,
            "lineHeight": 1.25, "baseline": fs * 0.9,
        })
        return {"id": rid, "cx": cx, "cy": cy, "w": w, "h": h}

    def edge(self, a, b):
        dx, dy = b["cx"] - a["cx"], b["cy"] - a["cy"]
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        def reach(n):
            tx = (n["w"] / 2 + 7) / abs(ux) if abs(ux) > 1e-9 else 1e9
            ty = (n["h"] / 2 + 7) / abs(uy) if abs(uy) > 1e-9 else 1e9
            return min(tx, ty)
        ta, tb = reach(a), reach(b)
        x1, y1 = a["cx"] + ux * ta, a["cy"] + uy * ta
        x2, y2 = b["cx"] - ux * tb, b["cy"] - uy * tb
        ddx, ddy = x2 - x1, y2 - y1
        self.els.append({
            "id": uid("a"), "type": "arrow", "x": x1, "y": y1,
            "width": abs(ddx), "height": abs(ddy), "angle": 0,
            "strokeColor": "#4a4a4a", "backgroundColor": "transparent", "fillStyle": "solid",
            "strokeWidth": 1.1, "strokeStyle": "solid", "roughness": 1, "opacity": 92,
            "groupIds": [], "roundness": {"type": 2}, "seed": sd(), "version": 1,
            "versionNonce": sd(), "isDeleted": False, "boundElements": [],
            "updated": 1796449000000, "link": None, "locked": False,
            "points": [[0, 0],
                       [ddx * 0.33 + random.uniform(-7, 7), ddy * 0.33 + random.uniform(-7, 7)],
                       [ddx * 0.66 + random.uniform(-7, 7), ddy * 0.66 + random.uniform(-7, 7)],
                       [ddx, ddy]],
            "lastCommittedPoint": None, "startBinding": None, "endBinding": None,
            "startArrowhead": None, "endArrowhead": "arrow",
        })

def collide(nodes, root):
    def hit(a, b, pad=20):
        return (abs(a["cx"] - b["cx"]) < (a["w"] + b["w"]) / 2 + pad and
                abs(a["cy"] - b["cy"]) < (a["h"] + b["h"]) / 2 + pad)
    movable = [n for n in nodes if n is not root]
    for _ in range(COLLISION_ROUNDS):
        moved = False
        for a in movable:
            for b in [root] + movable:
                if a is b:
                    continue
                if hit(a, b):
                    dx, dy = a["cx"] - b["cx"], a["cy"] - b["cy"]
                    d = math.hypot(dx, dy) or 1
                    a["cx"] += dx / d * 4
                    a["cy"] += dy / d * 4
                    moved = True
        if not moved:
            break
    # 回写矩形与文字坐标
    for n in movable:
        pass

def build(spec):
    b = Builder()
    blocks = spec["blocks"]
    n = len(blocks)
    root = b.node(spec["domain"], 0, 0, FS_ROOT, spec.get("index_note") or f"{spec['domain']} 全景", True)

    block_nodes, sub_entries = [], []
    for i, blk in enumerate(blocks):
        a = -math.pi / 2 + i * 2 * math.pi / n
        bx, by = R_BLOCK * math.cos(a), R_BLOCK * math.sin(a)
        bn = b.node(blk["title"], bx, by, FS_B, blk.get("note", blk["title"]), True)
        block_nodes.append(bn)
        subs = blk.get("subs", [])
        for j, s in enumerate(subs):
            off = (j - (len(subs) - 1) / 2) * (SUB_SPREAD / max(len(subs) - 1, 1))
            aa = a + off
            sx, sy = bx + R_SUB * math.cos(aa), by + R_SUB * math.sin(aa)
            sub_entries.append((i, b.node(s, sx, sy, FS_S, None, False)))

    # 消解 + 回写
    allnodes = [root] + block_nodes + [s for _, s in sub_entries]
    def hit(a, b_, pad=20):
        return (abs(a["cx"] - b_["cx"]) < (a["w"] + b_["w"]) / 2 + pad and
                abs(a["cy"] - b_["cy"]) < (a["h"] + b_["h"]) / 2 + pad)
    for _ in range(COLLISION_ROUNDS):
        moved = False
        for a in allnodes[1:]:
            for b_ in allnodes:
                if a is b_:
                    continue
                if hit(a, b_):
                    dx, dy = a["cx"] - b_["cx"], a["cy"] - b_["cy"]
                    dd = math.hypot(dx, dy) or 1
                    a["cx"] += dx / dd * 4
                    a["cy"] += dy / dd * 4
                    moved = True
        if not moved:
            break

    # 同步矩形/文字坐标
    byid = {e["id"]: e for e in b.els}
    for nd in allnodes:
        rid = nd["id"]
        rect = byid[rid]
        dx = nd["cx"] - (rect["x"] + rect["width"] / 2)
        dy = nd["cy"] - (rect["y"] + rect["height"] / 2)
        rect["x"] += dx
        rect["y"] += dy
        for be in rect.get("boundElements", []):
            t = byid[be["id"]]
            t["x"] += dx
            t["y"] += dy

    # 连线
    for bn in block_nodes:
        b.edge(root, bn)
    for idx, sn in sub_entries:
        b.edge(block_nodes[idx], sn)

    return b.els, len(block_nodes), len(sub_entries)

def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    spec_path, out_dir = sys.argv[1], sys.argv[2]
    want_notes = "--notes" in sys.argv
    spec = json.load(open(spec_path, encoding="utf-8-sig"))
    os.makedirs(out_dir, exist_ok=True)

    els, nb, ns = build(spec)
    doc = {"type": "excalidraw", "version": 2,
           "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin",
           "elements": els,
           "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
           "files": {}}
    out = os.path.join(out_dir, "全景.excalidraw")
    json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False)

    # 重叠自检
    rects = [e for e in els if e["type"] == "rectangle"]
    ov = 0
    for i in range(len(rects)):
        a = rects[i]
        for j in range(i + 1, len(rects)):
            c = rects[j]
            if (a["x"] < c["x"] + c["width"] and c["x"] < a["x"] + a["width"] and
                    a["y"] < c["y"] + c["height"] and c["y"] < a["y"] + a["height"]):
                ov += 1

    print(f"图: {out}")
    print(f"板块 {nb} | 子节点 {ns} | 矩形 {len(rects)} | 重叠 {ov}")

    if want_notes:
        for blk in spec["blocks"]:
            p = os.path.join(out_dir, blk.get("note", blk["title"]) + ".md")
            if os.path.exists(p):
                continue
            subs = "\n".join(f"- {s}" for s in blk.get("subs", []))
            body = f"""---
领域: {spec['domain']}
板块: {blk['title']}
状态: 未开始
tags:
  - {spec['domain']}
  - 知识地图
---

# {blk['title']}

> 属于 [[{spec['domain']} 全景]]。

## 这一层在做什么

（待补：一句话定位）

## 方法对比

| 方法 | 原理 | 优点 | 缺点 | 何时用 |
| --- | --- | --- | --- | --- |
{chr(10).join('| ' + s + ' |  |  |  |  |' for s in blk.get('subs', []))}

## 子方法清单

{subs}

## 怎么选

（待补：决策树或分档建议）

## 相关技术

（待补：[[其他板块]] — 一句话说明关系）

---
↑ 返回 [[{spec['domain']} 全景]]
"""
            open(p, "w", encoding="utf-8").write(body)
        print(f"笔记骨架: {len(spec['blocks'])} 篇")

    if ov:
        print("WARN 存在重叠，建议加大 R_SUB（脚本内常量，+25 起试）")

if __name__ == "__main__":
    main()
