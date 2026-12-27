#!/usr/bin/env python3
"""
设计系统向导 - 交互式引导选择和生成 DESIGN.md

用法：
    python scripts/design_wizard.py
"""

import sys
from pathlib import Path
from typing import Dict, List

# 设计系统知识库（简化版）
DESIGN_SYSTEMS = {
    "ai_chat": {
        "claude": {
            "name": "Claude",
            "primary_color": "#E07B53",
            "bg_color": "#F5F5F0",
            "font_display": "Serif",
            "font_body": "Inter",
            "spacing_base": 4,
            "corners": "8px",
            "mood": "温暖、友好、编辑式",
            "best_for": "对话密集、长文阅读、温暖亲切"
        },
        "perplexity": {
            "name": "Perplexity",
            "primary_color": "#20808D",
            "bg_color": "#FAFAF9",
            "font_display": "Inter",
            "font_body": "Inter",
            "spacing_base": 4,
            "corners": "8px",
            "mood": "现代、简洁、搜索感",
            "best_for": "快速查询、信息密集、现代简洁"
        },
    },
    "dev_tools": {
        "github": {
            "name": "GitHub",
            "primary_color": "#000000",
            "bg_color": "#FFFFFF",
            "font_display": "Mona Sans",
            "font_body": "Mona Sans",
            "spacing_base": 8,
            "corners": "6px",
            "mood": "极简、专业、技术感",
            "best_for": "代码托管、开发者工具、技术产品"
        },
        "vercel": {
            "name": "Vercel",
            "primary_color": "#000000",
            "bg_color": "#FFFFFF",
            "font_display": "Geist",
            "font_body": "Geist",
            "spacing_base": 4,
            "corners": "8px",
            "mood": "极致精度、黑白、现代",
            "best_for": "前端工具、部署平台、开发者产品"
        },
    },
    "data_dashboard": {
        "databricks": {
            "name": "Databricks",
            "primary_color": "#FF3621",
            "bg_color": "#FFFFFF",
            "font_display": "DM Sans",
            "font_body": "DM Sans",
            "spacing_base": 8,
            "corners": "4px",
            "mood": "数据密集、专业、企业级",
            "best_for": "数据分析、BI面板、企业应用"
        },
    }
}

def ask_question(question: str, options: List[str]) -> str:
    """询问用户选择"""
    print(f"\n{question}")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")

    while True:
        try:
            choice = input("\n请输入选项编号: ").strip()
            index = int(choice) - 1
            if 0 <= index < len(options):
                return options[index]
            print("无效的选择，请重新输入")
        except (ValueError, KeyboardInterrupt):
            print("\n取消操作")
            sys.exit(0)

def recommend_systems(project_type: str) -> Dict:
    """根据项目类型推荐设计系统"""
    return DESIGN_SYSTEMS.get(project_type, {})

def generate_design_md(system: Dict, project_name: str) -> str:
    """生成 DESIGN.md 内容"""
    return f"""# DESIGN.md

> **{project_name} 视觉设计系统** - 参考 {system['name']} 设计语言

---

## 项目信息

- **项目名称**: {project_name}
- **设计更新**: 2024-12-18
- **参考设计**: {system['name']} - {system['mood']}

---

## 颜色系统

### 主色调

```css
--primary: {system['primary_color']};        /* 主色 - 按钮、链接、重点 */
--primary-hover: /* 自行调整深浅 */;
--primary-light: /* 自行调整浅色背景 */;

--secondary: {system['bg_color']};      /* 次要背景色 */
```

### 语义色

```css
--success: #10B981;  /* 成功 - 绿色 */
--warning: #F59E0B;  /* 警告 - 黄色 */
--error: #EF4444;    /* 错误 - 红色 */
--info: #3B82F6;     /* 信息 - 蓝色 */
```

### 文本色

```css
--text-primary: #111827;    /* 主要文本 */
--text-secondary: #6B7280;  /* 次要文本 */
--text-tertiary: #9CA3AF;   /* 三级文本 */
```

---

## 字体系统

### 字体族

```css
--font-display: '{system['font_display']}', -apple-system, sans-serif;
--font-body: '{system['font_body']}', -apple-system, sans-serif;
--font-mono: 'Fira Code', 'Monaco', monospace;
```

### 字号与行高

| 用途 | 字号 | 行高 | 字重 |
|------|------|------|------|
| H1 标题 | 36px | 44px | 700 |
| H2 标题 | 24px | 32px | 600 |
| 正文 | 16px | 24px | 400 |
| 小字 | 14px | 20px | 400 |

---

## 间距系统

基准单位：{system['spacing_base']}px

```css
--spacing-xs: {system['spacing_base']}px;
--spacing-sm: {system['spacing_base'] * 2}px;
--spacing-md: {system['spacing_base'] * 4}px;
--spacing-lg: {system['spacing_base'] * 6}px;
--spacing-xl: {system['spacing_base'] * 8}px;
```

---

## 圆角

```css
--radius-sm: 4px;
--radius-md: {system['corners']};    /* 默认圆角 */
--radius-lg: 12px;
--radius-full: 9999px;
```

---

## 使用指南

告诉 AI 编程助手：
"请使用项目根目录的 DESIGN.md 创建 [具体组件]"

---

## 参考资源

- 参考设计系统: {system['name']}
- 在线查看: https://getdesign.md/{system['name'].lower()}/design-md
- 本地模板: D:\\Z_SKILL\\my_workflow_lab\\engineering\\owner-engineering-playbook\\assets\\DESIGN.md模板.md
"""

def main():
    """主流程"""
    print("=" * 60)
    print("设计系统向导 - 引导式生成 DESIGN.md")
    print("=" * 60)

    # 步骤 1：项目类型
    project_types = {
        "AI 聊天应用": "ai_chat",
        "开发者工具": "dev_tools",
        "数据面板": "data_dashboard"
    }

    selected_type_name = ask_question(
        "1️⃣  请选择项目类型：",
        list(project_types.keys())
    )
    project_type = project_types[selected_type_name]

    # 步骤 2：推荐设计系统
    systems = recommend_systems(project_type)

    if not systems:
        print("暂无该类型的设计系统推荐")
        return

    print(f"\n根据 '{selected_type_name}'，为你推荐以下设计系统：\n")
    for key, system in systems.items():
        print(f"  🎨 {system['name']}")
        print(f"     颜色: {system['primary_color']}")
        print(f"     字体: {system['font_display']} + {system['font_body']}")
        print(f"     风格: {system['mood']}")
        print(f"     适合: {system['best_for']}")
        print()

    # 步骤 3：选择设计系统
    system_names = [s['name'] for s in systems.values()]
    selected_name = ask_question(
        "2️⃣  请选择一个设计系统：",
        system_names
    )

    selected_system = None
    for system in systems.values():
        if system['name'] == selected_name:
            selected_system = system
            break

    # 步骤 4：输入项目名称
    print(f"\n3️⃣  项目名称：")
    project_name = input("请输入项目名称: ").strip() or "My Project"

    # 步骤 5：生成 DESIGN.md
    print(f"\n✓ 正在生成 DESIGN.md...")
    content = generate_design_md(selected_system, project_name)

    # 步骤 6：保存文件
    output_path = Path.cwd() / "DESIGN.md"

    if output_path.exists():
        overwrite = input(f"\n⚠️  {output_path} 已存在，是否覆盖？(y/n): ").strip().lower()
        if overwrite != 'y':
            print("取消操作")
            return

    output_path.write_text(content, encoding='utf-8')

    print(f"\n✅ 成功生成 DESIGN.md")
    print(f"   位置: {output_path}")
    print(f"\n📝 下一步：")
    print(f"   1. 编辑 DESIGN.md，调整颜色和字体")
    print(f"   2. 告诉 AI: '使用 DESIGN.md 创建登录界面'")
    print(f"   3. 验收时检查是否符合设计规范")

if __name__ == "__main__":
    main()
