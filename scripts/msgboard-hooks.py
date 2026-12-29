"""Additive setup for local agents. No account token goes into a hook file."""
from pathlib import Path
from datetime import datetime
import json
import os
import shlex
import shutil

os.umask(0o077)
home = Path.home().resolve()
cli = home / '.local/bin/project-board'
if not os.access(cli, os.X_OK):
    raise SystemExit('Install project-board first.')
backup = home / '.local/share/msgboard/backups' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')


def save(path, text):
    path = path.resolve()
    if path.exists() and path.read_text() == text:
        return
    if path.exists():
        copy = backup / path.relative_to(home)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, copy)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.msgboard-tmp')
    with tmp.open('x') as f:
        f.write(text)
    tmp.replace(path)
    print('Updated', path.relative_to(home))


for name, location in [('codex', '.codex/hooks.json'), ('claude', '.claude/settings.json'),
                       ('cursor', '.cursor/hooks.json'), ('grok', '.grok/hooks/msgboard.json')]:
    path = home / location
    if not path.parent.parent.exists():
        continue
    config = json.loads(path.read_text()) if path.exists() else {}
    events = ['SessionStart', 'PostToolUse', 'Stop']
    if name == 'codex':
        events += ['PreToolUse', 'Interrupt']
    if name in ('claude', 'cursor'):
        events.append('PostToolUseFailure')
    if name == 'cursor':
        config.setdefault('version', 1)
    command = f'{shlex.quote(str(cli))} hook {name}'
    for event in events:
        if name == 'cursor':
            event = event[0].lower() + event[1:]
        target = config.setdefault('hooks', {}).setdefault(event, [])
        entry = {'command': command, 'timeout': 5}
        if name != 'cursor':
            entry = {'hooks': [{'type': 'command', **entry}]}
        if entry not in target:
            target.append(entry)
    save(path, json.dumps(config, indent=2, ensure_ascii=False) + '\n')

if (home / '.config/opencode').is_dir():
    save(home / '.config/opencode/plugins/msgboard.js', r'''// Project board metadata only. Never forward arguments or output.
import { spawn } from 'node:child_process';
import { homedir } from 'node:os';

export const ProjectBoard = async ({ directory }) => ({
  'tool.execute.after': async ({ tool, sessionID, callID }) => {
    const p = spawn(homedir() + '/.local/bin/project-board', ['hook','opencode'],
                    { stdio: ['pipe','ignore','ignore'] });
    p.on('error', () => {});
    p.stdin.on('error', () => {});
    p.stdin.end(JSON.stringify({ hook_event_name:'PostToolUse', tool_name:tool,
      session_id:sessionID, tool_use_id:callID, cwd:directory }));
  }
});
''')
