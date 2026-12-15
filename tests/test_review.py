import tempfile
import unittest
from datetime import date
from pathlib import Path

from tools.review_knowledge import classify, scan


class ReviewTest(unittest.TestCase):
    def test_threshold(self):
        today = date(2026, 12, 15)
        for value, expected in [('2026-11-16', '已复核'), ('2026-11-15', '待复核'),
                                ('2026-12-16', '标记错误'), ('2026-02-30', '标记错误')]:
            with self.subTest(value=value):
                self.assertEqual(classify(f'<!-- review: {value} -->', today), expected)

    def test_retirement(self):
        today = date(2026, 12, 15)
        self.assertEqual(classify('<!-- retired: replaced -->', today), '已退役')
        self.assertEqual(classify('<!-- retired: -->', today), '标记错误')
        self.assertEqual(classify('# Old note', today), '未登记')

    def test_scope_and_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / 'knowledge' / 'demo'
            doc = skill / 'references' / 'nested' / 'sample.md'
            doc.parent.mkdir(parents=True)
            (skill / 'SKILL.md').touch()
            (skill / 'other.md').touch()
            doc.write_text('<!-- review: 2026-01-01 -->', encoding='utf-8-sig')
            original = doc.read_bytes()
            self.assertEqual(list(scan(root, date(2026, 12, 15))), [(doc.relative_to(root), '待复核')])
            self.assertEqual(doc.read_bytes(), original)
