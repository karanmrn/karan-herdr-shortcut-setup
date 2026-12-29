"""Exercise hook payloads without touching a live account."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / 'home/.local/bin/project-board'


class ProjectBoardTest(unittest.TestCase):
    def test_worktree_action_is_private_and_retry_safe(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            repo = home / 'odd-name'
            for args in (['init', '-q', str(repo)],
                         ['-C', str(repo), 'remote', 'add', 'origin', 'git@github.com:Singularityszn/pubmax.git'],
                         ['-C', str(repo), 'worktree', 'add', '-q', '--detach', str(home / 'elsewhere')]):
                if 'worktree' in args:
                    subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c',
                                    'user.email=test@example.org', 'commit', '--allow-empty', '-qm', 'fixture'], check=True)
                subprocess.run(['git', *args], check=True)
            event = dict(hook_event_name='PostToolUse', session_id='private-session',
                         cwd=str(home / 'elsewhere'), tool_name='Bash', tool_use_id='call-1',
                         tool_input={'command': 'npm run test --token secret'}, tool_response='private output')
            for _ in range(2):
                subprocess.run([CLI, 'hook', 'claude'], input=json.dumps(event), text=True,
                               env=dict(os.environ, HOME=temp), check=True)
            files = list((home / '.local/share/msgboard/outbox').glob('*.json'))
            self.assertEqual(len(files), 1)
            text = files[0].read_text()
            self.assertEqual(json.loads(text)['project'], 'pubmaxxing')
            self.assertIn('npm run test', text)
            for forbidden in ('secret', 'private', 'elsewhere', 'call-1', temp):
                self.assertNotIn(forbidden, text)

    def test_setup_preserves_existing_hooks_and_is_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            cli = home / '.local/bin/project-board'
            cli.parent.mkdir(parents=True)
            cli.symlink_to(CLI)
            old = {'hooks': [{'type': 'command', 'command': 'existing'}]}
            paths = ['.codex/hooks.json', '.claude/settings.json', '.cursor/hooks.json', '.grok/hooks/msgboard.json']
            for path in paths:
                (home / path).parent.mkdir(parents=True)
            (home / paths[0]).write_text(json.dumps({'hooks': {'PostToolUse': [old]}}))
            import sys
            for _ in range(2):
                subprocess.run([sys.executable, CLI.parents[3] / 'scripts/msgboard-hooks.py'],
                               env=dict(os.environ, HOME=temp), check=True, capture_output=True)
            for path in paths:
                entries = json.loads((home / path).read_text())['hooks']
                key = 'postToolUse' if 'cursor' in path else 'PostToolUse'
                self.assertEqual(json.dumps(entries[key]).count('project-board hook'), 1)
            self.assertEqual(json.loads((home / paths[0]).read_text())['hooks']['PostToolUse'][0], old)

    def test_busy_channel_still_shows_latest_handoff(self):
        import runpy
        board = runpy.run_path(str(CLI))
        topics = [
            dict(id=1, created_at=1, body='First', replies={'last_at': 12}),
            dict(id=2, created_at=2, body='Second'),
            dict(id=3, created_at=3, body='Tool activity · abc · details in the task handoff'),
        ]
        self.assertEqual([1], [m['id'] for m in board['assignments'](topics, 1)])
        self.assertEqual([2, 1], [m['id'] for m in board['assignments'](topics, 20)])

    def test_worker_retains_offline_notes_and_isolates_bad_channels(self):
        import runpy
        from unittest.mock import Mock, patch
        board = runpy.run_path(str(CLI))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            post = Mock()
            rejected = ValueError('unavailable channel')
            rejected.status = 403
            with patch.dict(board['drain'].__globals__, OUTBOX=root, client=lambda agent: post,
                            channel=Mock(side_effect=[OSError(), rejected, 9])):
                def note(key):
                    return dict(key=key, agent='codex', project=key, body='Checked', thread=4)
                board['queue'](note('closed'))
                with self.assertRaises(OSError):
                    board['drain']()
                self.assertTrue((root/'closed.json').exists())
                os.utime(root / 'closed.json', (1, 1))
                board['queue'](note('open'))
                board['drain']()
                self.assertTrue((root/'closed.failed').exists())
                self.assertFalse((root/'open.json').exists())
                post.post.assert_called_once_with(9, 'Checked', reply_to=4, request_id='open')

    def test_blind_sessions_cannot_read_publish_or_log_review_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            packet = home / '.local/state/kstack-check/packets/random'
            packet.mkdir(parents=True)
            event = dict(hook_event_name='PostToolUse', session_id='w', tool_name='Bash',
                         tool_input={'command':'git diff'}, cwd=str(packet))
            env = dict(os.environ, HOME=temp)
            for directory, reported, extra in [(packet, packet, {}), (packet, home, {}), (home, home, {'KSTACK_BLIND':'1'})]:
                event['cwd'] = str(reported)
                options = dict(env={**env, **extra}, cwd=directory, text=True, capture_output=True)
                subprocess.run([CLI, 'hook', 'codex'], input=json.dumps(event), check=True, **options)
                self.assertFalse(list((home / '.local/share/msgboard/outbox').glob('*')))
                for command in (['read'], ['note', 'private verdict']):
                    result = subprocess.run([CLI, *command], **options)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('blind', result.stderr)
