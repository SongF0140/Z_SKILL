#!/usr/bin/env python3
"""
设计规范验收工具 - 自动检查代码是否符合 DESIGN.md

用法：
    python scripts/design_lint.py <项目目录>
    python scripts/design_lint.py --check src/
    python scripts/design_lint.py --fix src/
"""

import re
import sys
from pathlib import Path
from typing import List, Dict, Tuple
import json

class DesignLinter:
    """设计规范检查器"""

    def __init__(self, design_md_path: Path):
        """初始化，解析 DESIGN.md"""
        self.design_md = design_md_path
        self.colors = self._parse_colors()
        self.spacing = self._parse_spacing()
        self.issues = []

    def _parse_colors(self) -> Dict[str, str]:
        """从 DESIGN.md 解析颜色定义"""
        colors = {}
        if not self.design_md.exists():
            return colors

        content = self.design_md.read_text(encoding='utf-8')

        # 匹配 CSS 变量定义：--primary: #3B82F6;
        pattern = r'--([a-z-]+):\s*(#[0-9A-Fa-f]{6}|#[0-9A-Fa-f]{3});'
        matches = re.findall(pattern, content)

        for name, color in matches:
            colors[color.upper()] = name

        return colors

    def _parse_spacing(self) -> List[int]:
        """从 DESIGN.md 解析间距规范"""
        spacing = []
        if not self.design_md.exists():
            return spacing

        content = self.design_md.read_text(encoding='utf-8')

        # 匹配间距定义：--spacing-md: 16px;
        pattern = r'--spacing-[a-z]+:\s*(\d+)px;'
        matches = re.findall(pattern, content)

        for size in matches:
            spacing.append(int(size))

        return sorted(set(spacing))

    def check_file(self, file_path: Path) -> List[Dict]:
        """检查单个文件"""
        issues = []

        if file_path.suffix not in ['.tsx', '.ts', '.jsx', '.js', '.css', '.vue', '.svelte']:
            return issues

        try:
            content = file_path.read_text(encoding='utf-8')
        except Exception as e:
            return issues

        # 检查硬编码颜色
        issues.extend(self._check_hardcoded_colors(file_path, content))

        # 检查间距规范
        issues.extend(self._check_spacing(file_path, content))

        return issues

    def _check_hardcoded_colors(self, file_path: Path, content: str) -> List[Dict]:
        """检查硬编码的颜色值"""
        issues = []

        # 匹配颜色值：#RGB 或 #RRGGBB
        pattern = r'#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b'
        matches = re.finditer(pattern, content)

        for match in matches:
            color = match.group(0).upper()

            # 如果颜色不在 DESIGN.md 中定义
            if color not in self.colors:
                line_num = content[:match.start()].count('\n') + 1

                issues.append({
                    'file': str(file_path),
                    'line': line_num,
                    'type': 'hardcoded_color',
                    'severity': 'warning',
                    'message': f'硬编码颜色 {color} 不在 DESIGN.md 中',
                    'suggestion': '使用 CSS 变量或从 DESIGN.md 中选择已定义的颜色'
                })

        return issues

    def _check_spacing(self, file_path: Path, content: str) -> List[Dict]:
        """检查间距是否符合规范"""
        issues = []

        # 匹配 padding/margin 值：padding: 15px
        pattern = r'(padding|margin)[:\s]+([\d.]+)px'
        matches = re.finditer(pattern, content)

        for match in matches:
            prop_name = match.group(1)
            value = float(match.group(2))

            # 如果间距不在规范中（允许±2px误差）
            if not any(abs(value - s) <= 2 for s in self.spacing):
                line_num = content[:match.start()].count('\n') + 1

                # 找到最接近的规范值
                closest = min(self.spacing, key=lambda x: abs(x - value))

                issues.append({
                    'file': str(file_path),
                    'line': line_num,
                    'type': 'non_standard_spacing',
                    'severity': 'info',
                    'message': f'{prop_name}: {value}px 不在间距规范中',
                    'suggestion': f'建议使用 {closest}px'
                })

        return issues

    def check_directory(self, dir_path: Path) -> List[Dict]:
        """递归检查目录"""
        all_issues = []

        for file_path in dir_path.rglob('*'):
            if file_path.is_file() and not self._should_ignore(file_path):
                issues = self.check_file(file_path)
                all_issues.extend(issues)

        return all_issues

    def _should_ignore(self, file_path: Path) -> bool:
        """判断是否应该忽略文件"""
        ignore_dirs = {'node_modules', 'dist', 'build', '.git', '__pycache__'}

        for part in file_path.parts:
            if part in ignore_dirs:
                return True

        return False

    def generate_report(self, issues: List[Dict]) -> str:
        """生成验收报告"""
        if not issues:
            return "✅ 验收通过！所有代码都符合 DESIGN.md 规范。"

        # 按文件分组
        by_file = {}
        for issue in issues:
            file_path = issue['file']
            if file_path not in by_file:
                by_file[file_path] = []
            by_file[file_path].append(issue)

        # 生成报告
        report = []
        report.append("=" * 60)
        report.append("设计规范验收报告")
        report.append("=" * 60)
        report.append(f"\n发现 {len(issues)} 个问题：\n")

        for file_path, file_issues in by_file.items():
            report.append(f"📄 {file_path}")

            for issue in file_issues:
                severity_icon = "⚠️ " if issue['severity'] == 'warning' else "ℹ️ "
                report.append(f"  {severity_icon} 第 {issue['line']} 行: {issue['message']}")
                report.append(f"      💡 {issue['suggestion']}")

            report.append("")

        # 统计
        warnings = sum(1 for i in issues if i['severity'] == 'warning')
        infos = sum(1 for i in issues if i['severity'] == 'info')

        report.append("统计：")
        report.append(f"  ⚠️  警告: {warnings}")
        report.append(f"  ℹ️  信息: {infos}")

        return "\n".join(report)


def main():
    """主流程"""
    if len(sys.argv) < 2:
        print("用法: python design_lint.py <项目目录>")
        sys.exit(1)

    project_dir = Path(sys.argv[1])

    if not project_dir.exists():
        print(f"错误: 目录不存在 {project_dir}")
        sys.exit(1)

    # 查找 DESIGN.md
    design_md = project_dir / "DESIGN.md"

    if not design_md.exists():
        print(f"错误: 未找到 DESIGN.md 在 {project_dir}")
        print("请先创建 DESIGN.md 文件")
        sys.exit(1)

    print("正在验收设计规范...")
    print(f"  DESIGN.md: {design_md}")
    print(f"  检查目录: {project_dir}")
    print()

    # 执行检查
    linter = DesignLinter(design_md)
    issues = linter.check_directory(project_dir)

    # 生成报告
    report = linter.generate_report(issues)
    print(report)

    # 保存报告
    report_path = project_dir / "design-lint-report.txt"
    report_path.write_text(report, encoding='utf-8')
    print(f"\n报告已保存到: {report_path}")

    # 返回退出码
    warnings = sum(1 for i in issues if i['severity'] == 'warning')
    sys.exit(1 if warnings > 0 else 0)


if __name__ == "__main__":
    main()
