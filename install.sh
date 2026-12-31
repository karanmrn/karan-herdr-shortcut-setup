#!/usr/bin/env bash
# Symlink this repo's config files into place.
# Backs up anything it would overwrite. Never deletes packages.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"

link() {
  local src="${2:-$REPO/home/$1}" dest="$HOME/$1"

  if [ ! -e "$src" ]; then
    echo "skip   $1 (not in repo)"
    return
  fi

  # already the correct symlink
  if [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
    echo "ok     $1"
    return
  fi

  mkdir -p "$(dirname "$dest")"

  if [ -e "$dest" ] || [ -L "$dest" ]; then
    local backup="$dest.pre-dotfiles-$STAMP" n=0
    while [ -e "$backup" ] || [ -L "$backup" ]; do
      n=$((n + 1))
      backup="$dest.pre-dotfiles-$STAMP.$n"
    done
    mv -n "$dest" "$backup"
    echo "backup $1 -> ${backup#"$HOME"/}"
  fi

  ln -s "$src" "$dest"
  echo "link   $1"
}

link ".zshenv"
link ".zshrc"
link ".config/wezterm/wezterm.lua"
link ".config/ghostty/config"
link ".config/rex/init.lua"
link ".config/rex/themes/catppuccin-mocha"
link ".config/herdr/config.toml"
link ".config/starship.toml"
link ".config/firstmate/env.zsh" "$REPO/home/firstmate-env.zsh"
link ".config/agents/AGENTS.md"
link ".cursor/rules/jev-review.mdc"
link ".cursor/rules/software-factory.mdc"
link ".claude/statusline.sh"
link ".claude/skills/desktop-agent-workflows"
link ".agents/skills/openrouter" "$REPO/home/.claude/skills/openrouter"
link ".claude/skills/openrouter" "$HOME/.agents/skills/openrouter"
link ".local/bin/openrouter"

FIRSTMATE_ENV_MARKER="# firstmate portable env"
ZPROFILE="$HOME/.zprofile"
touch "$ZPROFILE"
if ! grep -qF "$FIRSTMATE_ENV_MARKER" "$ZPROFILE" 2>/dev/null; then
  {
    echo ""
    echo "$FIRSTMATE_ENV_MARKER"
    echo "[ -f \"\$HOME/.config/firstmate/env.zsh\" ] && source \"\$HOME/.config/firstmate/env.zsh\""
  } >>"$ZPROFILE"
  echo "append .zprofile (firstmate global env)"
else
  echo "ok     .zprofile firstmate hook"
fi

# Claude may have its own instructions in addition to the shared rules.
if [ -e "$HOME/.claude/CLAUDE.md" ] || [ -L "$HOME/.claude/CLAUDE.md" ]; then
  echo "keep   .claude/CLAUDE.md (existing Claude instructions)"
  if [ ! "$HOME/.claude/CLAUDE.md" -ef "$REPO/home/.config/agents/AGENTS.md" ]; then
    link ".claude/rules/kstack-factory.md"
  fi
else
  link ".claude/CLAUDE.md" "$REPO/home/.config/agents/AGENTS.md"
fi
link ".codex/AGENTS.md" "$REPO/home/.config/agents/AGENTS.md"
link ".config/opencode/AGENTS.md" "$REPO/home/.config/agents/AGENTS.md"
link ".grok/AGENTS.md" "$REPO/home/.config/agents/AGENTS.md"

# Shared agent guides (SOUL.md, VOICE.md, USER.md) live in a private repo.
# The shared AGENTS.md tells every agent to read them from ~/.config/agents/.
GUIDES_REPO="karanmrn/prompt-mastery"
GUIDES_DIR="${PROMPT_MASTERY_DIR:-$HOME/.prompt-mastery}"
if [ -d "$GUIDES_DIR/.git" ]; then
  if git -C "$GUIDES_DIR" pull --ff-only --quiet; then
    echo "ok     $GUIDES_DIR (updated)"
  else
    echo "warn   $GUIDES_DIR could not fast-forward; left as is"
  fi
elif command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  gh repo clone "$GUIDES_REPO" "$GUIDES_DIR" -- --quiet && echo "clone  $GUIDES_DIR"
else
  echo "skip   agent guides: run 'gh auth login', then re-run install.sh"
fi
for guide in SOUL VOICE USER; do
  link ".config/agents/$guide.md" "$GUIDES_DIR/$guide.md"
done

echo
echo "Done. Open a new terminal tab to pick up shell changes."
echo "Optional: brew bundle install --file=$REPO/Brewfile"
echo "Rex: brew install --cask rex-app, or Rex Beta from https://www.superlogical.com/rex/docs/installation"
echo "Rex setup: $REPO/INSTALL-WITH-AN-AGENT.md#rex"
echo
echo "Not handled here (by design):"
echo "  - ~/.config/secrets/claudex.env  recreate by hand, never commit"
echo "  - cmux appearance               set in cmux Settings"
echo "  - Hermes                        add a pointer to ~/.config/agents/*.md in ~/.hermes/SOUL.md"
