"""Read-only monthly review of skill reference documents."""
import re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def classify(header: str, today: date) -> str:
    header = header.strip()
    match = re.fullmatch(r'<!--\s*(review|retired):\s*(.*?)\s*-->', header)
    if not match:
        return '标记错误' if re.match(r'<!--\s*(review|retired)\b', header) else '未登记'
    key, value = match.groups()
    if key == 'retired':
        return '已退役' if value.strip() else '标记错误'
    try:
        reviewed = date.fromisoformat(value)
    except ValueError:
        return '标记错误'
    if reviewed.isoformat() != value or reviewed > today:
        return '标记错误'
    return '待复核' if (today - reviewed).days >= 30 else '已复核'


def scan(root: Path, today: date):
    for section in ('documents', 'engineering', 'knowledge'):
        for skill in sorted((root / section).glob('*/SKILL.md')):
            for path in sorted((skill.parent / 'references').rglob('*.md')):
                with path.open(encoding='utf-8-sig') as doc:
                    yield path.relative_to(root), classify(doc.readline(), today)


def main():
    counts = Counter()
    today = datetime.now(timezone.utc).astimezone().date()
    for path, state in scan(ROOT, today):
        counts[state] += 1
        if state not in ('已复核', '已退役'):
            print(f'{state}: {path}')
    print(f'共 {counts.total()} 篇', *(f'{key} {n}' for key, n in counts.items()))
    return int(bool(counts['标记错误']))


if __name__ == '__main__':
    raise SystemExit(main())
