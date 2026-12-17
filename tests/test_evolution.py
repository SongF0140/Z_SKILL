import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROW = '| 2026-12-15 | demo | 更新说明 | SKILL.md |\n'


class EvolutionTest(unittest.TestCase):
    def run_cmd(self, *args, ok=True):
        result = subprocess.run(args, cwd=self.root, capture_output=True, check=False)
        self.assertEqual(result.returncode == 0, ok, result.stderr.decode('utf-8', 'replace'))
        return result.stdout.decode().strip()

    def git(self, *args):
        return self.run_cmd('git', *args)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git('init', '-q')
        self.git('config', 'core.hooksPath', '.githooks')
        for path in ('.githooks/pre-commit', 'tools/check_evolution.py', 'tools/catalog.py'):
            target = self.root / path
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / path, target)
            target.chmod(0o755)
        self.log = self.root / 'evolution-log.md'
        self.skill = self.root / 'knowledge/demo/说明.md'
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text('v1')
        self.log.write_text(ROW, encoding='utf-8')
        self.git('add', '.')
        self.base = self.git('write-tree')

    def compare(self, ok):
        self.git('add', '.')
        self.run_cmd(sys.executable, '-X', 'utf8', 'tools/check_evolution.py',
                     '--range', self.base, self.git('write-tree'), ok=ok)

    def test_hook_uses_index(self):
        self.git('hook', 'run', 'pre-commit')
        self.log.write_text('\n')
        self.git('add', 'evolution-log.md')
        self.log.write_text(ROW, encoding='utf-8')
        self.run_cmd('git', 'hook', 'run', 'pre-commit', ok=False)
        self.git('add', 'evolution-log.md')
        self.git('hook', 'run', 'pre-commit')

    def test_deleted_skill(self):
        self.skill.unlink()
        self.compare(False)
        self.log.write_text(ROW + ROW.replace('更新说明', '删除说明'), encoding='utf-8')
        self.compare(True)

    def test_cross_skill_move(self):
        self.skill.rename(self.root / 'knowledge/other.md')
        (self.root / 'knowledge/other').mkdir()
        (self.root / 'knowledge/other.md').rename(self.root / 'knowledge/other/说明.md')
        self.log.write_text(ROW + ROW.replace('demo', 'other'), encoding='utf-8')
        self.compare(False)
        self.log.write_text(ROW + ROW.replace('demo', '全部'), encoding='utf-8')
        self.compare(True)

    def test_invalid_rows(self):
        self.skill.write_text('v2')
        for text in [' ', ROW + '\n', ROW * 2, ROW + ROW.replace('12-15', '02-30'),
                     ROW + ROW.replace('更新说明', ''), ROW.replace('更新说明', '改写旧行')]:
            with self.subTest(text=text):
                self.log.write_text(text, encoding='utf-8')
                self.compare(False)

    def test_tools_only(self):
        (self.root / 'README.md').write_text('docs')
        self.compare(True)
