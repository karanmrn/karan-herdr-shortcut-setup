"""Label Herdr panes with the model named on the agent's command line.

The model display plugin learns the model from agent hooks. Firstmate starts
Codex workers with hooks off, so this fills that gap. It never replaces a model
that a hook has already reported.
"""

import json
import os
import re
import subprocess

HERDR = os.environ.get("HERDR_BIN_PATH") or "herdr"
SHORT_EFFORT = {"minimal": "min", "medium": "med", "xhigh": "xh", "ultra": "ult"}


def herdr(*args):
    done = subprocess.run([HERDR, *args], capture_output=True, text=True, timeout=10)
    if done.returncode != 0 or not done.stdout.strip():
        return {}
    return json.loads(done.stdout).get("result") or {}


def launch_model(argv):
    """Return (model, effort) from an agent's arguments, each "" when absent."""
    model = effort = ""
    for index, arg in enumerate(argv):
        following = argv[index + 1] if index + 1 < len(argv) else ""
        if arg in ("--model", "-m"):
            model = following
        elif arg.startswith("--model="):
            model = arg.split("=", 1)[1]
        elif arg == "--effort":
            effort = following
        elif arg.startswith("--effort="):
            effort = arg.split("=", 1)[1]
        elif arg in ("-c", "--config"):
            found = re.fullmatch(r'model_reasoning_effort="?([a-z]+)"?', following)
            effort = found.group(1) if found else effort
    if not re.fullmatch(r"[\w./:\[\]-]{1,60}", model):
        return "", ""
    return model.rsplit("/", 1)[-1], SHORT_EFFORT.get(effort, effort[:6])


def label(pane):
    agent = pane.get("agent")
    # Herdr drops display_agent when an agent exits but keeps its old tokens.
    if not agent or pane.get("display_agent"):
        return
    info = herdr("pane", "process-info", "--pane", pane["pane_id"])
    for process in info.get("process_info", {}).get("foreground_processes", []):
        model, effort = launch_model(process.get("argv") or [])
        if model:
            # Same source as the model display plugin, so its later reports win.
            command = ["pane", "report-metadata", pane["pane_id"]]
            command += ["--source", f"herdr-model-display:{agent}", "--agent", agent]
            command += ["--display-agent", " - ".join(filter(None, (agent, model, effort)))]
            command += ["--token", f"model={model}"]
            command += ["--token", f"effort={effort}"] if effort else ["--clear-token", "effort"]
            herdr(*command)
            return


if __name__ == "__main__":
    for pane in herdr("pane", "list").get("panes", []):
        label(pane)
