#!/usr/bin/python3
"""Open a one-time sign-in on this Mac. The operator credential stays on the board host."""
import argparse
from pathlib import Path
import plistlib
import subprocess
from urllib.parse import urlencode

ISSUE = """
import os
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
from pathlib import Path
from msgboard.client import Client
with Client('http://127.0.0.1:8765', (Path.home()/'.local/share/msgboard/board/operator.token').read_text().strip()) as c:
    print(c._request('POST', f"/principals/{c.me()['id']}/signin-link").json()['code'])
"""


def issue():
    home = Path.home()
    jobs = home / 'Library/LaunchAgents'
    if (home / '.local/share/msgboard/board/operator.token').is_file():
        command = [str(home / '.local/share/uv/tools/msgboard/bin/python'), '-']
    else:
        tunnel = plistlib.loads((jobs / 'local.msgboard.tunnel.plist').read_bytes())
        args = tunnel['ProgramArguments']
        if (args[:2] != ['/usr/bin/ssh', '-NT'] or '-L' not in args or
                args[args.index('-L') + 1] != '127.0.0.1:8765:127.0.0.1:8765'):
            raise SystemExit('Check the local board tunnel configuration.')
        i = args.index('-L')
        command = [args[0], '-T', *args[2:i], *args[i+2:], '~/.local/share/uv/tools/msgboard/bin/python -']
    return subprocess.check_output(command, input=ISSUE, text=True, timeout=15).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    code = issue()
    if not code or any(c.isspace() for c in code):
        raise SystemExit('The board did not return a sign-in code.')
    url = 'http://127.0.0.1:8765/?' + urlencode(dict(invite=code))
    subprocess.run(['/usr/bin/osascript'], input=f'open location "{url}"\n',
                   text=True, capture_output=True, check=True)


if __name__ == '__main__':
    main()
