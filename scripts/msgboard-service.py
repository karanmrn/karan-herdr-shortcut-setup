"""Install a per-user loopback server or its private SSH forward on macOS."""
import argparse
import os
import plistlib
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("mode", choices=("server", "tunnel", "worker"))
parser.add_argument("--ssh-host", help="Existing trusted SSH host alias")
parser.add_argument("--hostname", help="Optional reachable name of the same SSH host")
args = parser.parse_args()
os.umask(0o077)
home = Path.home()
base = home / ".local/share/msgboard"
base.mkdir(parents=True, exist_ok=True)
label = "local.msgboard." + args.mode
config = home / "Library/LaunchAgents" / (label + ".plist")
config.parent.mkdir(parents=True, exist_ok=True)
job = {"Label": label, "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 10,
       "Umask": 0o077, "StandardErrorPath": str(base / (args.mode + ".log"))}
if args.mode == "server":
    data = base / "board"
    if not (data / "board.db").exists():
        parser.error("Initialise the board before starting the server")
    cmd = [str(home / ".local/bin/msgboard"), "serve", "--data-dir", str(data),
           "--host", "127.0.0.1", "--port", "8765", "--log-level", "warning"]
elif args.mode == "tunnel":
    if not args.ssh_host or args.ssh_host.startswith("-"):
        parser.error("Supply --ssh-host")
    cmd = ["/usr/bin/ssh", "-NT", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
           "-oExitOnForwardFailure=yes", "-oServerAliveInterval=20", "-oServerAliveCountMax=3",
           "-oConnectTimeout=7", "-L", "127.0.0.1:8765:127.0.0.1:8765"]
    if args.hostname:
        original = subprocess.check_output(["ssh", "-G", args.ssh_host], text=True)
        key = next(s.split()[1] for s in original.splitlines() if s.startswith("hostname "))
        cmd += ["-oHostKeyAlias=" + key, "-oHostName=" + args.hostname]
    cmd.append(args.ssh_host)
else:
    cmd = [str(home / ".local/bin/project-board"), "worker"]
job["ProgramArguments"] = cmd
domain = f"gui/{os.getuid()}"
if config.exists() and plistlib.loads(config.read_bytes()) != job:
    parser.error(f"Inspect the existing definition before replacing {config}")
if not config.exists():
    config.write_bytes(plistlib.dumps(job))
if subprocess.run(["launchctl", "print", domain + "/" + label], capture_output=True).returncode:
    subprocess.run(["launchctl", "bootstrap", domain, config], check=True)
print(label, "installed")
