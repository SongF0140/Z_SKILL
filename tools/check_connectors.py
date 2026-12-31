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


def inventory(root):
    for file in sorted((root / 'connectors').glob('*/catalog.json')):
        entries = json.loads(file.read_text(encoding='utf-8'))
        for label, command in entries.items():
            if label == "Orca":
                command = os.getenv("ORCA_CLI_COMMAND") or command
            yield file.parent.name, label, shutil.which(command)


def mcp_inventory(root):
    mcp_file = root / 'connectors/mcp.json'
    if not mcp_file.is_file():
        return
    data = json.loads(mcp_file.read_text(encoding='utf-8'))
    servers = data.get('servers', {})
    which_cache = {}
    for name, info in sorted(servers.items()):
        launcher = info.get('launcher', '')
        if launcher not in which_cache:
            which_cache[launcher] = shutil.which(launcher) if launcher else None
        yield info.get('group', 'other'), name, launcher, which_cache[launcher], info.get('transport', ''), info.get('access', '')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    for group, name, location in inventory(root):
        print(f'[{group}] {name} · {location or "仅登记，PATH 未发现"}')
    for group, name, launcher, location, transport, access in mcp_inventory(root):
        print(f'[mcp/{group}] {name} · {launcher}: {location or "启动器未在 PATH 发现"} ({transport}, {access})')
    print('仅探测本机入口与声明式 MCP 模板。客户端注册、连接、授权、实际读写均未验证。')
    home = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex'))
    cache = home / 'plugins/cache/openai-bundled/computer-use'
    found = any(cache.glob('*/skills/computer-use/SKILL.md'))
    print('Computer Use:', '发现插件缓存，需在客户端确认授权' if found else '未发现默认缓存')
    if args.vault:
        print('Obsidian:', vault_status(args.vault.expanduser()))


if __name__ == '__main__':
    main()
