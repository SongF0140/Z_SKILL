import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import install as app


class InstallerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'knowledge' / 'demo'
        self.src.mkdir(parents=True)
        (self.src / 'SKILL.md').write_text('new')
        self.dest = self.root / 'out' / 'demo'
        self.dest.mkdir(parents=True)
        change = patch.object(app, 'SKILL_ROOT', self.root)
        change.start()
        self.addCleanup(change.stop)

    def cli(self, *args):
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
            patch.object(sys, 'argv', ['install.py', *args]),
            self.assertRaises(SystemExit) as ex,
        ):
            app.main()
        return ex.exception.code

    def test_read_only(self):
        with patch.object(app, 'ensure_hooks') as hooks:
            self.assertEqual(self.cli('--check', '--dest', str(self.root / 'absent')), 1)
            hooks.assert_not_called()
            self.assertFalse((self.root / 'absent').exists())

    def test_single_skill_install_and_check(self):
        (self.dest / 'SKILL.md').write_text('keep')
        other = self.root / 'engineering' / 'other'
        other.mkdir(parents=True)
        (other / 'SKILL.md').write_text('other')
        args = ('--dest', str(self.dest.parent), '--copy')
        self.assertEqual(self.cli(*args, '--skill', 'other', '--check'), 1)
        self.assertEqual(self.cli(*args, '--skill', 'other'), 0)
        self.assertEqual(self.cli(*args, '--skill', 'other', '--check'), 0)
        self.assertEqual((self.dest / 'SKILL.md').read_text(), 'keep')
        self.assertEqual(self.cli(*args, '--check'), 1)

    def test_unknown_or_incompatible_selection_writes_nothing(self):
        missing = self.root / 'absent'
        for name in ('', 'Demo', '../demo'):
            self.assertEqual(self.cli('--skill', name, '--dest', str(missing)), 2)
        self.assertFalse(missing.exists())
        with patch.object(app, 'ensure_hooks') as hooks, patch.object(app, 'install_protocol') as protocol:
            for mode in ('--init', '--setup', '--protocol'):
                self.assertEqual(self.cli('--skill', 'demo', mode), 2)
            hooks.assert_not_called()
            protocol.assert_not_called()

    def test_unknown_directory(self):
        item = self.dest / 'mine'
        item.write_text('keep')
        self.assertEqual(self.cli('--force', '--dest', str(self.dest.parent)), 1)
        self.assertEqual(item.read_text(), 'keep')

    def test_rollback(self):
        old = self.dest / 'SKILL.md'
        old.write_text('old')
        rename = Path.rename

        def fail_new(path, target):
            if path.name == 'new':
                raise OSError('simulated')
            return rename(path, target)

        with (
            contextlib.redirect_stderr(io.StringIO()),
            patch.object(Path, 'rename', fail_new),
            self.assertRaises(OSError),
        ):
            app.replace_skill(self.src, self.dest)
        self.assertEqual(old.read_text(), 'old')

    def test_failed_rollback_leaves_backup_on_disk(self):
        old = self.dest / 'SKILL.md'
        old.write_text('old')
        rename = Path.rename

        def fail_new_and_restore(path, target):
            if path.name == 'new' or path.parent.name.startswith('.z-skill-backup-'):
                raise OSError('simulated')
            return rename(path, target)

        with (
            contextlib.redirect_stderr(io.StringIO()),
            patch.object(Path, 'rename', fail_new_and_restore),
            self.assertRaises(OSError),
        ):
            app.replace_skill(self.src, self.dest)
        backups = list(self.dest.parent.glob('.z-skill-backup-*/demo/SKILL.md'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), 'old')

    def test_same_tree_detects_files_ignored_by_copy_mode(self):
        (self.dest / 'SKILL.md').write_bytes((self.src / 'SKILL.md').read_bytes())
        self.assertTrue(app.same_tree(self.src, self.dest))
        (self.dest / 'temp.pyc').write_bytes(b'extra')
        self.assertFalse(app.same_tree(self.src, self.dest))

    def test_discovery_and_copy(self):
        archive = self.root / '.archive' / 'demo'
        archive.mkdir(parents=True)
        (archive / 'SKILL.md').touch()
        (self.src / 'temp.pyc').touch()
        self.assertEqual(app.discover(), [self.src])
        (self.dest / 'SKILL.md').write_text('old')
        self.assertEqual(self.cli('--copy', '--force', '--dest', str(self.dest.parent)), 0)
        self.assertFalse((self.dest / 'temp.pyc').exists())
        self.assertEqual(app.status(self.src, self.dest), 'in-sync')

    def test_git_failure(self):
        (self.root / '.git').mkdir()
        (self.root / '.githooks').mkdir()
        (self.root / '.githooks' / 'pre-commit').touch()
        with (
            contextlib.redirect_stdout(io.StringIO()),
            patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 128, '')),
        ):
            self.assertEqual(app.ensure_hooks(), 1)

    def test_write_through_and_copy_fallback(self):
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        (self.dest / 'SKILL.md').write_text('new')
        second = self.root / '客户端 B' / 'demo'
        for target in (self.dest, second):
            self.assertEqual(self.cli('--dest', str(target.parent)), 0)
            self.assertEqual(self.cli('--check', '--dest', str(target.parent)), 0)
            self.assertTrue(target.samefile(self.src))
        (second / 'SKILL.md').write_text('client edit')
        self.assertEqual((self.dest / 'SKILL.md').read_text(), 'client edit')
        (self.dest / 'note.md').write_text('second edit')
        files = subprocess.check_output(['git', 'ls-files', '--others', 'knowledge'], cwd=self.root)
        self.assertIn(b'knowledge/demo/note.md', files)
        self.assertEqual(self.cli('--copy', '--dest', str(second.parent)), 0)
        self.assertFalse(second.samefile(self.src))
        self.assertEqual((self.src / 'SKILL.md').read_text(), 'client edit')

    def test_backup_preserves_edits(self):
        (self.dest / 'SKILL.md').write_text('old')
        self.assertEqual(self.cli('--force', '--dest', str(self.dest.parent)), 1)
        self.assertEqual(self.cli('--backup-existing', '--dest', str(self.dest.parent)), 0)
        backup = next(self.root.glob('.z-skill-backup-*/demo/SKILL.md'))
        self.assertEqual(backup.read_text(), 'old')
        self.assertTrue(self.dest.samefile(self.src))

    def test_foreign_link(self):
        target = self.dest.parent / 'demo2'
        app.link_skill(self.dest, target)
        self.assertEqual(app.status(self.src, target), 'foreign')
        app.remove_target(target)
        self.assertTrue(self.dest.exists())

    def test_setup_zip(self):
        client = self.root / '.codex'
        client.mkdir()
        doc = client / 'AGENTS.md'
        doc.write_text(f'personal\n{app.MARK_BEGIN}\nold\n{app.MARK_END}\ntail', encoding='utf-8')
        with patch.object(Path, 'home', return_value=self.root):
            self.assertEqual(self.cli('--setup', '--scope', 'codex'), 0)
            self.assertEqual(self.cli('--setup', '--scope', 'codex', '--check'), 0)
        self.assertTrue(doc.read_text(encoding='utf-8').endswith('\ntail'))
        self.assertTrue(doc.read_text(encoding='utf-8').startswith('personal\n'))
        self.assertFalse((self.root / '.claude').exists())
