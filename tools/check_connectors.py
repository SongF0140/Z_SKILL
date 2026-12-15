"""Report local integration hints without launching applications or reading credentials."""
import argparse
import json
import os
import shutil
from pathlib import Path


def vault_status(vault):
    config = vault / '.obsidian'
    plugin = 'obsidian-excalidraw-plugin'
    if not (config / 'plugins' / plugin / 'main.js').is_file():
        return '未找到 Excalidraw 插件文件'
    try:
        enabled = json.loads((config / 'community-plugins.json').read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return '插件文件存在，无法读取启用清单'
    if isinstance(enabled, list) and plugin in enabled:
        return '插件已登记启用，仍需打开图验证'
    return '插件存在，未确认启用'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path)
    args = parser.parse_args()
    for name in ('git', 'gh', 'obsidian', 'soffice', 'winword'):
        print(f'{name}: {shutil.which(name) or "PATH 未找到，可能安装在其他位置"}')
    home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    cache = home / 'plugins/cache/openai-bundled/computer-use'
    found = any(cache.glob('*/skills/computer-use/SKILL.md'))
    print('Computer Use:', '发现插件缓存，需在客户端确认授权' if found else '未发现默认缓存')
    if args.vault:
        print('Obsidian:', vault_status(args.vault.expanduser()))


if __name__ == '__main__':
    main()
