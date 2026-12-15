"""Check staged skill edits or a CI tree pair against the evolution log."""
import argparse
import subprocess
import sys
from datetime import date

LOG = 'evolution-log.md'
SECTIONS = {'documents', 'engineering', 'knowledge'}


def git(*args):
    return subprocess.check_output(['git', *args]).decode('utf-8')


def check(base=None, head=None):
    refs = [base, head] if head else ['--cached']
    paths = git('diff', '--no-renames', '--name-only', '-z', *refs, '--').split('\0')
    changed = {}
    for path in paths:
        parts = path.split('/')
        if len(parts) >= 3 and parts[0] in SECTIONS:
            changed.setdefault(parts[1], path)
    if not changed:
        return
    if LOG not in paths:
        raise ValueError(f'{LOG} 未同步修改：' + ', '.join(changed.values()))

    if not head:
        # An unborn branch has no previous log. Other Git errors must not pass.
        result = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'],
                                stdout=subprocess.DEVNULL, check=False)
        if result.returncode not in (0, 1):
            raise ValueError('无法读取 HEAD')
        base = None if result.returncode else 'HEAD'
    old = ''
    if base and git('ls-tree', '--name-only', base, '--', LOG):
        old = git('show', f'{base}:{LOG}').rstrip('\r\n')
    new = git('show', f"{head or ''}:{LOG}")
    before, after = old.splitlines(), new.splitlines()
    if after[:len(before)] != before:
        raise ValueError(f'{LOG} 旧记录被改写，请保留历史并在末尾追加')
    covered = set()
    for num, line in enumerate(after[len(before):], len(before) + 1):
        if not line.strip() or (not old and not line.lstrip().startswith('|')):
            continue
        cols = [part.strip() for part in line.strip().split('|')]
        if not old and len(cols) == 6 and (cols[1] == '日期' or not cols[1].strip('-: ')):
            continue
        if len(cols) != 6 or cols[0] or cols[-1] or not all(cols[1:5]):
            raise ValueError(f'{LOG}:{num} 需要四个非空字段')
        try:
            if date.fromisoformat(cols[1]).isoformat() != cols[1]:
                raise ValueError
        except ValueError:
            raise ValueError(f'{LOG}:{num} 日期应为 YYYY-MM-DD') from None
        if line in before:
            raise ValueError(f'{LOG}:{num} 不能重复原记录')
        covered.add(cols[2])
    missing = sorted(changed.keys() - covered)
    if missing and '全部' not in covered:
        raise ValueError('缺少新增记录：' + ', '.join(changed[key] for key in missing))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--range', nargs=2, metavar=('BASE', 'HEAD'))
    args = parser.parse_args()
    try:
        check(*(args.range or []))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f'门禁失败：{exc}\n请在 {LOG} 追加 | YYYY-MM-DD | 技能名 | 改动与原因 | 文件 | 并暂存。')
