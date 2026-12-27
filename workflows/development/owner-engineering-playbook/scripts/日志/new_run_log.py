"""创建一次运行的日志文件与问题总结。

目录约定：
    <root>/logs/<功能>/<YYYY-MM-DD-HHmm>-<场景>.log
    <root>/logs/<功能>/问题总结.md

用法：
    python scripts/日志/new_run_log.py --root D:\\projects\\demo --feature 登录压测 --title baseline
"""

from __future__ import annotations

import argparse
import platform
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

LOG_TEMPLATE = '''# {feature} / {title}

- 时间：{now}
- 项目：{root}
- commit：{commit}
- 环境：{env}
- 目的：
- 预期（通过标准）：

## 命令

```powershell
<command>
```

## 结果

<exit code 与关键输出>

## 小结分析

- 结论：
- 证据：
- 根因假设：
- 下一步：
'''

SUMMARY_TEMPLATE = """# 问题总结：{feature}

- 更新时间：{today}
- 结论：进行中
- 关联日志：

## 已验证

- 命令：
- 结果：

## 未解决 / 阻塞

- 现象：
- 阻塞原因：
- 需要谁提供什么：

## 根因与修复

- 根因：
- 修复：
- 复验：

## 下一步

1.
"""


def git_commit(root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "未获取"
    return result.stdout.strip() or "未提交"


def slugify(title: str) -> str:
    slug = re.sub(r'[<>:"/\\|?*\s]+', "-", title.strip())
    return slug.strip("-") or "run"


def unique_log_path(folder: Path, title: str, now: datetime) -> Path:
    base = f"{now:%Y-%m-%d-%H%M}-{slugify(title)}"
    candidate = folder / f"{base}.log"
    index = 2
    while candidate.exists():
        candidate = folder / f"{base}-{index}.log"
        index += 1
    return candidate


def main() -> None:
    parser = argparse.ArgumentParser(description="创建运行日志与问题总结")
    parser.add_argument("--root", default=".", help="项目根目录，默认当前目录")
    parser.add_argument("--feature", required=True, help="被测试功能名")
    parser.add_argument("--title", default="run", help="场景描述，默认 run")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    now = datetime.now().astimezone()
    folder = root / "logs" / args.feature.strip()
    folder.mkdir(parents=True, exist_ok=True)

    log_path = unique_log_path(folder, args.title, now)
    log_path.write_text(
        LOG_TEMPLATE.format(
            feature=args.feature.strip(),
            title=args.title.strip(),
            now=now.strftime("%Y-%m-%d %H:%M:%S %z"),
            root=root,
            commit=git_commit(root),
            env=platform.platform(),
        ),
        encoding="utf-8",
    )

    summary = folder / "问题总结.md"
    if not summary.exists():
        summary.write_text(
            SUMMARY_TEMPLATE.format(
                feature=args.feature.strip(),
                today=now.strftime("%Y-%m-%d"),
            ),
            encoding="utf-8",
        )

    print(f"[日志] {log_path}")
    print(f"[总结] {summary}")
    sys.exit(0)


if __name__ == "__main__":
    main()
