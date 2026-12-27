import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / 'workflows' / 'learning' / 'knowledge-map'
MAP = runpy.run_path(str(ROOT / 'scripts' / 'gen_knowledge_map.py'))
EXAMPLE = ROOT / 'references' / '关系示例.json'


class MapTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXAMPLE.read_text(encoding='utf-8'))

    def test_feedback(self):
        self.data['edges'].append(dict(self.data['edges'][0], **{'from': '技能可见', 'to': '副本一致', 'status': '待证'}))
        text = MAP['relation_map'](self.data)
        for token in ('N1 -->', 'N2 -->', '待证', '只做了文件校验', '技能列表'):
            self.assertIn(token, text)

    def test_invalid_edge(self):
        for key, value in [('to', 'unknown'), ('basis', ' '), ('when', None), ('status', 'unknown')]:
            with self.subTest(key=key), patch.dict(self.data['edges'][0], {key: value}), self.assertRaises(ValueError):
                MAP['relation_map'](self.data)

    def test_duplicate(self):
        self.data['nodes'] *= 2
        with self.assertRaises(ValueError):
            MAP['relation_map'](self.data)

    def test_both_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(sys, 'argv', ['map', str(EXAMPLE), tmp]):
                MAP['main']()
                with self.assertRaises(SystemExit):
                    MAP['main']()
            source = Path(tmp) / 'spec.json'
            source.write_text(json.dumps({'domain': 'x', 'blocks': [{'title': 'a', 'note': 'a/a', 'subs': ['b']}]}))
            with patch.object(sys, 'argv', ['map', str(source), tmp, '--notes']):
                MAP['main']()
            for name in ('关系图.md', '全景.excalidraw', 'a/a.md'):
                self.assertTrue((Path(tmp) / name).is_file())
