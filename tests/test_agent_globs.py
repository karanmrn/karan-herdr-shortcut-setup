"""Exercise native zsh startup and installation in disposable homes."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]


class AgentGlobsTest(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory(prefix="agent-globs-")
        self.addCleanup(self.scratch.cleanup)
        self.home = Path(self.scratch.name)
        source = REPO / "home/.zshenv"
        if source.exists():
            (self.home / ".zshenv").symlink_to(source)

    def shell(self, command, markers=None, flags=()):
        env = {"HOME": str(self.home), "PATH": "/usr/bin:/bin", "LC_ALL": "C"}
        env.update(markers or {})
        return subprocess.run(
            ["/bin/zsh", "-d", *flags, "-c", command],
            env=env, cwd=self.home, capture_output=True, text=True, timeout=10,
        )

    def test_noninteractive_shell_uses_live_path_and_nomatch(self):
        result = self.shell("printf '%s\\n' $PATH $options[nomatch]", {"CLAUDECODE": "1"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"{self.home}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin\non\n")

    def install(self):
        return subprocess.run(
            ["/bin/bash", str(REPO / "install.sh")],
            env={"HOME": str(self.home), "PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            cwd=self.home, capture_output=True, text=True, timeout=10,
        )

    def test_installer_backs_up_regular_zshenv_and_sets_path(self):
        dest = self.home / ".zshenv"
        dest.unlink(missing_ok=True)
        dest.write_text("# Existing user configuration\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(dest.is_symlink(), result.stdout)
        self.assertEqual(dest.readlink(), REPO / "home/.zshenv")
        backups = list(self.home.glob(".zshenv.pre-dotfiles-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "# Existing user configuration\n")
        result = self.shell("printf '%s\\n' $PATH")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"{self.home}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin\n")

    def test_factory_link_preserves_existing_backups_with_the_same_timestamp(self):
        rule = self.home / ".cursor/rules/software-factory.mdc"
        rule.parent.mkdir(parents=True)
        rule.write_text("custom instructions")
        backup = rule.with_name(rule.name + ".pre-dotfiles-20261231-120000")
        backup.write_text("earlier instructions")
        link = backup.with_name(backup.name + ".1")
        link.symlink_to("missing")
        date = self.home / "date"
        date.write_text("#!/bin/sh\necho 20261231-120000\n")
        date.chmod(0o700)
        result = subprocess.run(
            ["/bin/bash", str(REPO / "install.sh")],
            env={"HOME": str(self.home), "PATH": f"{self.home}:/usr/bin:/bin"},
            cwd=self.home, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(rule.readlink(), REPO / "home/.cursor/rules/software-factory.mdc")
        self.assertEqual(backup.read_text(), "earlier instructions")
        self.assertEqual(link.readlink(), Path("missing"))
        self.assertEqual(backup.with_name(backup.name + ".2").read_text(), "custom instructions")

    def test_installer_preserves_valid_and_dangling_links(self):
        dest = self.home / ".zshenv"
        for name, exists in [("existing.zshenv", True), ("missing.zshenv", False)]:
            with self.subTest(destination=name):
                dest.unlink(missing_ok=True)
                original = self.home / name
                if exists:
                    original.write_text("# Existing link target\n")
                dest.symlink_to(name)
                result = self.install()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(dest.readlink(), REPO / "home/.zshenv")
                backups = list(self.home.glob(".zshenv.pre-dotfiles-*"))
                self.assertEqual(len(backups), 1)
                self.assertTrue(backups[0].is_symlink())
                self.assertEqual(backups[0].readlink(), Path(name))
                self.assertEqual(backups[0].exists(), exists)
                if exists:
                    self.assertEqual(original.read_text(), "# Existing link target\n")
                backups[0].unlink()

    def test_installer_preserves_instruction_aliases_and_is_idempotent(self):
        aliases = [
            ".codex/AGENTS.md",
            ".config/opencode/AGENTS.md", ".grok/AGENTS.md",
        ]
        source = REPO / "home/.config/agents/AGENTS.md"
        for state in ["absent", "file", "directory", "valid", "dangling", "correct"]:
            with self.subTest(state=state), tempfile.TemporaryDirectory(dir=self.home) as scratch:
                home = Path(scratch)
                original = home / "previous-instructions.md"
                if state == "valid":
                    original.write_text("Existing instructions\n")
                for relative in aliases:
                    dest = home / relative
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if state == "file":
                        dest.write_text("Existing instructions\n")
                    elif state == "directory":
                        dest.mkdir()
                        (dest / "instructions.md").write_text("Existing instructions\n")
                    elif state in ["valid", "dangling"]:
                        dest.symlink_to(original)
                    elif state == "correct":
                        dest.symlink_to(source)
                inodes = {}
                for _ in range(2):
                    result = subprocess.run(
                        ["/bin/bash", str(REPO / "install.sh")],
                        env={"HOME": str(home), "PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                        cwd=home, capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    for relative in aliases:
                        dest = home / relative
                        self.assertTrue(dest.is_symlink())
                        self.assertEqual(dest.readlink(), source)
                        if relative in inodes:
                            self.assertEqual(dest.lstat().st_ino, inodes[relative])
                        inodes[relative] = dest.lstat().st_ino
                        backups = list(dest.parent.glob(dest.name + ".pre-dotfiles-*"))
                        self.assertEqual(len(backups), 0 if state in ["absent", "correct"] else 1)
                        if state in ["valid", "dangling"]:
                            self.assertTrue(backups[0].is_symlink())
                            self.assertEqual(backups[0].readlink(), original)
                            self.assertEqual(backups[0].exists(), state == "valid")
                        elif state == "file":
                            self.assertEqual(backups[0].read_text(), "Existing instructions\n")
                        elif state == "directory":
                            self.assertEqual(
                                (backups[0] / "instructions.md").read_text(),
                                "Existing instructions\n",
                            )
                    if state == "valid":
                        self.assertEqual(original.read_text(), "Existing instructions\n")

    def test_installer_keeps_existing_claude_instructions(self):
        dest = self.home / ".claude/CLAUDE.md"
        dest.parent.mkdir(parents=True)
        dest.write_text("Claude-specific instructions\n")
        for _ in range(2):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(dest.is_symlink())
            self.assertEqual(dest.read_text(), "Claude-specific instructions\n")
            self.assertEqual(list(dest.parent.glob("CLAUDE.md.pre-dotfiles-*")), [])
            rule = dest.parent / "rules/kstack-factory.md"
            self.assertTrue(rule.is_symlink())
            self.assertEqual(rule.resolve(), REPO / "home/.claude/rules/kstack-factory.md")

    def test_installer_links_absent_destination_and_is_idempotent(self):
        dest = self.home / ".zshenv"
        dest.unlink(missing_ok=True)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(dest.readlink(), REPO / "home/.zshenv")
        inode = dest.lstat().st_ino
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok     .zshenv", result.stdout)
        self.assertEqual(dest.lstat().st_ino, inode)
        self.assertEqual(list(self.home.glob(".zshenv.pre-dotfiles-*")), [])
        self.assertTrue((self.home / ".claude/CLAUDE.md").samefile(REPO / "home/.config/agents/AGENTS.md"))
        self.assertFalse((self.home / ".claude/rules/kstack-factory.md").is_symlink())

    def test_firstmate_login_environment_works_outside_default_clone(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        command = '. "$HOME/.zprofile"; printf "%s\\n" "$FM_WORKSPACE" "$FM_BACKEND"'
        result = self.shell(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"{self.home}/karan-agent-workspace\nherdr\n")
        self.assertEqual((self.home / ".zprofile").read_text().count("# firstmate portable env"), 1)

    def test_installer_backs_up_and_links_rex_config_once(self):
        dest = self.home / ".config/rex/init.lua"
        dest.parent.mkdir(parents=True)
        dest.write_text("-- Existing Rex configuration\n")

        for _ in range(2):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(dest.readlink(), REPO / "home/.config/rex/init.lua")
            theme = self.home / ".config/rex/themes/catppuccin-mocha"
            self.assertEqual(theme.readlink(), REPO / "home/.config/rex/themes/catppuccin-mocha")

        backups = list(dest.parent.glob("init.lua.pre-dotfiles-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "-- Existing Rex configuration\n")

    def test_rex_login_allows_firstmate_backend_selection(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        command = '. "$HOME/.zprofile"; printf "%s\\n" "${FM_BACKEND-unset}"'
        rex = {"TERM_PROGRAM": "rex", "REX_BLOCK": "test-block"}
        for markers, expected in [
            (rex, "unset"),
            ({**rex, "FM_BACKEND": "tmux"}, "tmux"),
            ({**rex, "TERM_PROGRAM": "herdr", "HERDR_ENV": "1"}, "herdr"),
        ]:
            with self.subTest(markers=markers):
                result = self.shell(command, markers)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, f"{expected}\n")

    def test_openrouter_skill_is_shared_and_executable(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        shared = self.home / ".agents/skills/openrouter"
        claude = self.home / ".claude/skills/openrouter"
        self.assertTrue((shared / "scripts/openrouter").is_file())
        self.assertEqual(claude.resolve(), shared.resolve())
        self.assertTrue(os.access(shared / "scripts/openrouter", os.X_OK))
        result = subprocess.run(
            [sys.executable, str(shared / "scripts/openrouter"), "--help"],
            env={"HOME": str(self.home), "PATH": "/usr/bin:/bin"},
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("launch", result.stdout)

    def test_installer_links_published_claude_skills(self):
        for name in ["desktop-agent-workflows", "openrouter"]:
            with self.subTest(skill=name):
                dest = self.home / ".claude/skills" / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.mkdir()
                (dest / "SKILL.md").write_text("Existing skill\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ["desktop-agent-workflows", "openrouter"]:
            with self.subTest(skill=name):
                dest = self.home / ".claude/skills" / name
                self.assertEqual(
                    dest.readlink(),
                    self.home / ".agents/skills/openrouter" if name == "openrouter"
                    else REPO / "home/.claude/skills" / name,
                )
                self.assertTrue((dest / "SKILL.md").is_file())
                self.assertIn(f"ok     .claude/skills/{name}", result.stdout)
                backups = list(dest.parent.glob(name + ".pre-dotfiles-*"))
                self.assertEqual(len(backups), 1)
                self.assertEqual((backups[0] / "SKILL.md").read_text(), "Existing skill\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
