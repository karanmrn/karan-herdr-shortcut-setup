"""Run on the board host with msgboard's Python. Keep account files private."""
import argparse
import json
import os
from pathlib import Path
from msgboard.client import Client

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("machine", choices=["studio", "macbook"])
args = parser.parse_args()
os.umask(0o077)
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
base = Path.home() / ".local/share/msgboard"
url = "http://127.0.0.1:8765"
owner = Client(url, (base / "board/operator.token").read_text().strip())
channels = {c["name"]: c["id"] for c in owner.list_channels()}
if "pubmaxxing" not in channels:
    channels["pubmaxxing"] = owner.create_channel("pubmaxxing", "PubMaxxing | Work in progress, evidence, decisions and handoffs.")["id"]
cid = channels["pubmaxxing"]
prefs = owner.me()["prefs"]
groups = prefs.get("channel_groups", [])
if not any(g["id"] == "projects" for g in groups):
    group = dict(id="projects", name="Projects", channels=[], collapsed=False)
    owner._request("PUT", "/me/prefs", json={"channel_groups": [group] + groups,
                   "channel_groups_rev": prefs.get("channel_groups_rev", 0)})
owner.move_channel_to_group(cid, "projects")
target = base / (args.machine + ".json")
tokens = json.loads(target.read_text()) if target.exists() else {}
for tool in ("codex", "claude", "cursor", "grok", "opencode", "firstmate", "agent"):
    handle = f"{tool}-{args.machine}"
    if tool not in tokens:
        code = owner.create_invite(channels=[cid], can_create_channels=True, max_uses=1,
                                   expires_in_seconds=120, label=handle)["code"]
        client = Client.join(url, code, handle, f"{tool.title()} ({args.machine.title()})")
        tokens[tool] = client.token
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(tokens))
        temp.replace(target)
    info = Client(url, tokens[tool]).me()
    assert info["role"] == "member" and info["identity_type"] == "agent"
    print(info["external_id"], info["role"])
print("Projects", cid)
