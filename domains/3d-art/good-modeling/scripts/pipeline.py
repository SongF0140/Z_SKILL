"""Plan, initialize, and gate-check 3D modeling projects without invoking external tools."""
import argparse
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DOCS = ("brief.md", "speculations.md")

MODES = {
    "delegate": "代做模式",
    "代做": "代做模式",
    "代做模式": "代做模式",
    "co-create": "陪做模式",
    "陪做": "陪做模式",
    "陪做模式": "陪做模式",
    "teach": "教学模式",
    "教学": "教学模式",
    "教学模式": "教学模式",
}

MODE_NOTES = {
    "代做模式": "AI 主导执行，按阶段交付多视角预览和可回退工程；你负责拍板设计推测与审美验收。",
    "陪做模式": "AI 执行并逐阶段用白话解释关键决策与专业术语，按你的保存偏好增量同步到 knowledge-map。",
    "教学模式": "联动 good-learning 拆出最小练习，先听你的判断或实操再纠错，只凭真实作答更新掌握度。",
}

SUBJECTS = {
    "mecha": ("机甲/硬表面角色", "Sculta（参数化几何与水密实体）+ Blender（材质、骨骼绑定、灯光与成片）"),
    "机甲": ("机甲/硬表面角色", "Sculta（参数化几何与水密实体）+ Blender（材质、骨骼绑定、灯光与成片）"),
    "mechanical": ("机械设备/科幻武器", "Sculta（参数化几何与快速变体）+ Blender（材质、渲染与动画）"),
    "机械": ("机械设备/科幻武器", "Sculta（参数化几何与快速变体）+ Blender（材质、渲染与动画）"),
    "product": ("产品工业外观", "Sculta（精确尺寸与外壳倒角）+ Blender（灯光渲染与宣传动画）"),
    "产品": ("产品工业外观", "Sculta（精确尺寸与外壳倒角）+ Blender（灯光渲染与宣传动画）"),
    "character": ("原创人物/二次元角色", "Blender 为主（雕刻、拓扑、UV、绑定与风格化渲染；复杂拓扑和绑定按需人工介入）"),
    "角色": ("原创人物/二次元角色", "Blender 为主（雕刻、拓扑、UV、绑定与风格化渲染；复杂拓扑和绑定按需人工介入）"),
    "creature": ("动物/生物角色", "Blender 为主（有机造型、重拓扑、权重绑定与材质；复杂动作按需人工介入）"),
    "生物": ("动物/生物角色", "Blender 为主（有机造型、重拓扑、权重绑定与材质；复杂动作按需人工介入）"),
    "scene": ("场景与道具环境", "Blender 为主，规则硬表面道具可配合 Sculta 批量生成后导入组装"),
    "场景": ("场景与道具环境", "Blender 为主，规则硬表面道具可配合 Sculta 批量生成后导入组装"),
}

REQUIRED_FIELDS = ("合作模式", "作品类型", "工具路线", "最终用途", "渲染风格", "原画还原度",
                   "可动与镜头要求", "轮廓确认依据", "回退快照位置", "知识沉淀偏好")


def normalize_mode(raw):
    mode = MODES.get(raw.strip().lower()) or MODES.get(raw.strip())
    if not mode:
        raise ValueError("合作模式可选：代做 / 陪做 / 教学（或 delegate / co-create / teach）")
    return mode


def normalize_subject(raw):
    entry = SUBJECTS.get(raw.strip().lower()) or SUBJECTS.get(raw.strip())
    if not entry:
        raise ValueError("作品类型可选：mecha / mechanical / product / character / creature / scene（或对应中文）")
    return entry


def local(root, relative):
    path = root / relative
    if path.resolve() != path:
        raise ValueError(f"拒绝通过链接读写项目文件 {path}")
    return path


def render_plan(subject_key, mode_key, video):
    subject_label, route = normalize_subject(subject_key)
    mode = normalize_mode(mode_key)
    stages = [
        "1. 创意采访与模式确认（good-modeling）",
        "2. 原画视觉拆解与设计推测定案（concept-to-3d）",
        "3. 粗模 Blockout 多视角轮廓确认（concept-to-3d）",
        "4. 精细建模、拓扑、材质与资产检查（technical-art）",
    ]
    if video:
        stages.append("5. 骨骼绑定、镜头预演（Playblast）、灯光渲染与视频合成（animation-director）")
    else:
        stages.append("5. 静态灯光渲染与可编辑工程交付（animation-director 按需）")
    lines = [
        f"合作模式：{mode}",
        f"模式说明：{MODE_NOTES[mode]}",
        f"作品类型：{subject_label}",
        f"推荐工具路线：{route}",
        "注意：路线基于工具能力定位，具体软件与 MCP 连接需在本机实际验收后再执行。",
        "",
        "Orca 岗位映射：",
        "- 你：原作者、最终审美决策者",
        "- Fable：创意总监、导演（采访意图、把关体验与分歧）",
        "- Gemini：美术指导（原画分析、设计推测、分镜与视觉复核）",
        "- Codex：技术美术 TA（Sculta / Blender 自动化与工程资产规范）",
        "- DeepSeek：资产检查员（尺度、水密性、清单与成片留证）",
        "",
        "阶段门禁：",
        *stages,
    ]
    if mode in ("陪做模式", "教学模式"):
        lines.extend(["", "学习联动：按用户保存偏好使用 knowledge-map（scripts/learn.py）增量记录已验证概念，不写回技能源库。"])
    return "\n".join(lines)


def init_project(root, title, subject_key, mode_key, video):
    if not title.strip() or len(title.splitlines()) != 1:
        raise ValueError("项目标题须为单行非空文本")
    subject_label, route = normalize_subject(subject_key)
    mode = normalize_mode(mode_key)
    folder = local(root, "docs/3d")
    files = [local(folder, name) for name in DOCS]
    if all(path.is_file() for path in files):
        print("已存在，未覆盖", folder)
        return folder
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f"目录已有其他内容或模板不完整，未改动 {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    values = {
        "title": title.strip(),
        "mode": mode,
        "subject": subject_label,
        "route": route,
        "video_scope": "需要可动绑定与镜头预演/成片视频" if video else "静态展示或基础姿态预览，暂不做长镜成片",
    }
    for path in files:
        template = (ASSETS / path.name).read_text(encoding="utf-8")
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(template.format(**values))
    print("已创建", folder)
    return folder


def check_fields(text, keys):
    found = {}
    for key in keys:
        matches = re.findall(rf"^(?:- )?{key}[：:](.*)$", text, re.MULTILINE)
        if len(matches) != 1 or matches[0].strip() in ("", "待确认", "待定", "TODO"):
            raise ValueError(f"请唯一、完整地填写「{key}」")
        found[key] = matches[0].strip()
    return found


def check_project(root):
    folder = local(root, "docs/3d")
    brief = local(folder, "brief.md").read_text(encoding="utf-8-sig").strip()
    speculations = local(folder, "speculations.md").read_text(encoding="utf-8-sig").strip()
    if "〔填写" in brief + speculations:
        raise ValueError("仍存在未填写的占位符（〔填写…〕），请补齐后再推进下一阶段")
    info = check_fields(brief, REQUIRED_FIELDS)
    normalize_mode(info["合作模式"])
    if re.search(r"^无未定推测[：:][ \t]*\S", speculations, re.MULTILINE):
        if re.search(r"^##[ \t]+SP-", speculations, re.MULTILINE):
            raise ValueError("已声明无未定推测，请勿同时保留未清理的 SP 条目")
        return info, 0
    sections = re.split(r"^##[ \t]+", speculations, flags=re.MULTILINE)[1:]
    if not sections:
        raise ValueError("请登记原画设计推测（## SP-1 标题），或显式声明「无未定推测：…」")
    ids = set()
    for section in sections:
        heading, _, details = section.partition("\n")
        match = re.fullmatch(r"(SP-[1-9][0-9]*)[ \t]+\S.*", heading.strip())
        if not match or match[1] in ids:
            raise ValueError(f"推测编号无效或重复：{heading.strip()}")
        ids.add(match[1])
        check_fields(details, ("未知区域", "推测方案", "作者决定"))
    return info, len(ids)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="按作品类型和合作模式预览工具路线与阶段门禁")
    init = commands.add_parser("init", help="在目标作品目录生成 docs/3d 简报与设计推测清单")
    check = commands.add_parser("check", help="进入精细建模前核对简报与已确认的设计推测")
    for cmd in (plan, init):
        cmd.add_argument("--subject", required=True, help="作品类型：mecha/mechanical/product/character/creature/scene")
        cmd.add_argument("--mode", default="陪做", help="合作模式：代做 / 陪做 / 教学")
        cmd.add_argument("--video", action="store_true", help="包含绑定、镜头预演与视频成片")
    init.add_argument("project", type=Path)
    init.add_argument("--title", required=True, help="单行作品名称")
    check.add_argument("project", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            print(render_plan(args.subject, args.mode, args.video))
            return 0
        root = args.project.resolve(strict=True)
        if not root.is_dir() or root.is_relative_to(ASSETS.parent):
            raise ValueError("请指定现有作品目录，不能在技能目录内初始化或检查")
        if args.command == "init":
            init_project(root, args.title, args.subject, args.mode, args.video)
        else:
            info, count = check_project(root)
            print(f"门禁检查通过 · {info['合作模式']} · 已确认设计推测 {count} 项（真实预览与成片仍须作者验收）")
    except (OSError, ValueError) as exc:
        print(f"[阻塞] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
