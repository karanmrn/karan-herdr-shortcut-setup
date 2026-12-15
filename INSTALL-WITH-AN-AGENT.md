# Set up a new Mac with an agent

The Mac Studio keeps running the fleet. The Mac Pro is a remote control by default.
Do not start a second fleet on the same projects. Do not copy fleet state, sessions,
logs, runner registrations, or credentials from the Studio.

After the clone in step 3, paste this prompt into Claude Opus:

> Read INSTALL-WITH-AN-AGENT.md in this repo and set up this Mac; stop and ask me at each STOP point

The person must complete steps 1 to 3 if an agent is not available yet. The
agent then checks those steps and continues. Run commands as the new Mac user.
A STOP requires the person to act before the agent continues. Never ask them to
paste a password, token, or key into the agent session. Do not print secrets.
Record failures and missing items in the final report. Do not claim an exact
match when an item has not been checked.

## 1. Prepare macOS and developer tools

**STOP:** Ask the person to finish macOS setup, sign in to Apple ID, connect to
the internet, and install updates. Ask them to approve permission prompts when
macOS displays them. Do not approve prompts on their behalf.

Run:

```sh
uname -m
xcode-select -p || xcode-select --install
```

Expected: `arm64` and a command-line tools path. If the installer opens, wait
for the person to finish it, then run `xcode-select -p` again. If the Mac is
not Apple silicon or the tools still fail, stop and report the output.

## 2. Install Homebrew and GitHub CLI

Install Homebrew using the current command at https://brew.sh/ if it is absent.
Review that command before running it. A password or installation prompt needs
the person. Then run:

```sh
eval "$(/opt/homebrew/bin/brew shellenv)"
brew --version
brew install gh git node
```

Expected: Homebrew prints its version and the packages install. If a command
fails, read its error, correct the prerequisite, and retry. Stop if it still
fails. Start a new terminal after the dotfiles are installed in step 4.

**STOP:** Ask the person to sign in to GitHub in the browser when prompted:

```sh
gh auth login
gh auth status
```

Expected: `gh auth status` reports a logged-in GitHub account. If it does not,
ask the person to repeat the login. Do not request their authentication code.

## 3. Clone the dotfiles

```sh
gh repo clone karanmrn/karan-herdr-shortcut-setup ~/.dotfiles-karan
git -C ~/.dotfiles-karan remote -v
```

Expected: the clone succeeds and the remote identifies the requested repository.
If the directory already exists, inspect its remote and local changes first. Do
not overwrite it. If access fails, check `gh auth status` and ask the person
to resolve access.

## 4. Install configuration and packages

```sh
~/.dotfiles-karan/install.sh
npm config set prefix "$HOME/.local"
brew bundle install --file="$HOME/.dotfiles-karan/Brewfile"
brew install --cask ghostty
```

The installer backs up replaced paths with a `pre-dotfiles` suffix. Review its
output. It preserves an existing `~/.claude/CLAUDE.md`. Review that file
separately for Claude-specific instructions. The Brewfile is a Studio snapshot
and can download many packages. It
also contains npm and uv entries. A failure is not proof that later entries
installed. Read the error, fix the dependency, and rerun the bundle. Do not
delete backup files. Verify in a new terminal:

```sh
readlink ~/.zshrc
readlink ~/.config/agents/AGENTS.md
brew bundle check --file="$HOME/.dotfiles-karan/Brewfile"
```

Expected: the links point into `~/.dotfiles-karan` and the bundle check passes.
Report every package that remains missing. Do not infer full Studio parity from
this snapshot. The snapshot excludes tools installed by other methods.

## 5. Install harnesses and sign in

The Brewfile includes Claude Code, Codex, Pi and Grok. Droid uses a separate
[Factory installer](https://docs.factory.com/droid-cli/quickstart). Follow the
current publisher instructions if Droid is needed. Check the commands:

```sh
for tool in claude codex opencode grok pi devin droid hermes omp herdr no-mistakes treehouse gh-axi; do
  if command -v "$tool" >/dev/null 2>&1; then
    "$tool" --version
  else
    printf "%s: missing\n" "$tool"
  fi
done
```

If Codex is missing, run `npm install -g @openai/codex`. If Claude is missing,
run `brew install --cask claude-code@latest`. Check the commands again. Report
any package that still fails. Compare installed versions with the 15 December
Studio inventory below. These are observations, not pinned versions. Record
differences and missing tools.

### Studio version inventory

The Studio reported these versions on 15 December 2026, except where noted.
An installer can select a newer release. Versions alone do not prove matching configuration.

| Tool | Studio version |
| --- | --- |
| Claude Code | 2.1.347 |
| Codex | 0.177.4 |
| OpenCode | 2.5.1 |
| Grok | 1.0.112, the first `grok` on `PATH` |
| Pi | 1.10.0 |
| Devin CLI | 3000.17.20 |
| Droid | 1.33.0 |
| Hermes Agent | 1.0.0, 10 December install stamp |
| Oh My Pi | 19.6.1 |
| Herdr | 0.9.5 |
| no-mistakes | 1.106.1 |
| treehouse | 3.1.8 |
| gh-axi | 0.1.53 |
| Rex Beta | 1.0.1, build 2304 |

The global npm package and the first `grok` on `PATH` both report 1.0.112.
Hermes was not checked in this inventory. Its earlier install stamp reported 1.0.0.

The Studio has Herdr pinned in Homebrew. The Brewfile installs the current
formula and does not pin a version. Compare the version before pinning it.

### Agent configuration

The dotfiles installer links shared instructions for Codex, OpenCode and Grok.
It preserves existing Claude instructions. It does not recreate each agent's
settings, extensions, hooks, plugins, authentication or local state. Review
those settings on both Macs for Claude, Codex, OpenCode, Grok, Pi, Devin,
Droid and Hermes. Restore needed settings through each tool's supported setup.
Do not copy credentials, session files, logs or machine-specific paths. Record
every setting that cannot be checked.

**STOP:** Ask the person to run `claude` and `codex` and complete each login.
Do not enter credentials for them. Check `claude auth status` and
`codex login status`. If either is not authenticated, ask the person to retry.

**STOP:** Ask the person to run `vercel login` and `supabase login` themselves.
Check `vercel whoami` and `supabase projects list`. A successful project list
can be empty. If a login or access check fails, report it and ask the person
to resolve account access. Do not capture or print tokens.

The Studio also uses other agent tools. Follow the publisher links in
[the harness table](docs/claude-code-on-a-new-mac.md#2-what-to-install) for
OpenCode, Oh My Pi, Devin, Hermes, T3 Code and Muse. Check each command in that table.
Report any unavailable installer, login, or missing command as incomplete.
Do not claim these tools are installed because the Brewfile passed.

## 6. Install skills and configure Claude

```sh
npx skills add -g karanmrn/kstack
npx skills add -g danyuchn/asd-ste100-skill
```

Select the harnesses in use when prompted. Expected: the installer reports
success. Check `~/.agents/skills` and each selected harness's skills directory.
Check for `SKILL.md` in the installed kstack skills and `asd-ste100`. If a
skill is absent, inspect the installer output and retry. Report remaining gaps.
Compare the installed skill names and versions with the Studio. The kstack
installation alone does not restore every custom or plugin skill. Report gaps.
Do not remove or replace custom skills without the person's instruction.

Configure the status line, plugins, MCP servers and hooks using
[Claude Code settings](docs/claude-code-on-a-new-mac.md#5-claude-code-settings).
Merge settings into existing JSON. Do not overwrite existing settings. Verify
with `claude plugin list` and `claude mcp list`. Report unavailable plugins or
servers. **STOP:** Ask the person to complete each service authentication in
Claude's `/mcp` interface. Never copy authentication files from the Studio.

## 7. Clone FirstMate and restore keys

```sh
gh repo clone karanmrn/firstmate ~/karan-agent-workspace
git -C ~/karan-agent-workspace remote -v
```

Expected: the remote identifies `karanmrn/firstmate`. If the directory exists,
inspect it and its remote. Do not overwrite or reset it. If cloning fails,
check GitHub access and report the error.

**STOP:** Ask the person to restore only needed keys from 1Password or Keychain.
They must create `~/karan-agent-workspace/data/keys.env` privately if needed.
They must never put keys in this repository or the conversation. After they
finish, check permissions without reading values:

```sh
test ! -e ~/karan-agent-workspace/data/keys.env || stat -f '%Lp %N' ~/karan-agent-workspace/data/keys.env
```

Expected: an existing file has mode `600`. Ask the person to run `chmod 600`
on it if needed. An absent file means no fleet keys have been restored. Report
that as incomplete if the person needs them. See
[Keys and secrets](docs/claude-code-on-a-new-mac.md#8-keys-and-secrets).

## 8. Check terminals and the remote-control session

```sh
herdr --version
herdr integration status
ls -d /Applications/WezTerm.app /Applications/Ghostty.app
```

Expected: Herdr reports a version and integration status. Both apps exist. If
a tool is missing, inspect the bundle output and install it. For missing Herdr
integrations, run `herdr integration install claude` and, if used,
`herdr integration install codex`. Check integration status again.

**STOP:** Ask the person to open WezTerm and Ghostty and approve any macOS
permissions. Check that each opens and reads its linked configuration. Ask the
person to check the appearance and shortcuts against the Studio. Report any
visual check they cannot make.

For remote control, connect to the Studio using the person's existing approved
remote access. Inspect the Studio for an existing FirstMate session first. If none exists, ask
the person to start one on the Studio. In its terminal, enter `herdr` and then
`fm`, as described in
[FirstMate and Herdr](docs/claude-code-on-a-new-mac.md#6-firstmate-and-herdr).
Do not start a new local fleet on the Mac Pro. If remote access or an existing
session is unavailable, stop and ask the person how to connect. Do not create
a replacement fleet. Confirm the session's host before giving it project work.

### Rex

![Layout preview generated from this repo config](docs/setup-layout.png)

This is a layout preview generated from this repo config. The sidebar shows
example agent rows. The top bar shows example tabs. The main pane shows
placeholder text. The labels and session contents do not depict a live fleet.
Herdr supplies agent names. The Herdr config retains its `cursor` match for the
Grok Build colour, so it cannot rename the displayed agent token.

Rex on the Studio looks and works like Herdr. The keys use Herdr's `Ctrl+B`
prefix. The look copies Herdr's Catppuccin theme and the WezTerm font.

1. Check for `/Applications/Rex Beta.app` or `/Applications/Rex.app`. The
   Studio runs Rex Beta 1.0.1 from the
   [Superlogical download page](https://www.superlogical.com/rex/docs/installation).
   Rex Beta requires beta access. The `rex-app` Homebrew cask installs stable
   Rex. **STOP:** Ask the person which Rex to install. Ask them to sign in and
   approve any macOS prompts.
2. Run `~/.dotfiles-karan/install.sh`. It links `~/.config/rex/init.lua` and
   `~/.config/rex/themes/catppuccin-mocha`. The installer backs up any existing
   file. Review and merge any custom bindings from the backup before reloading.
   Keep the backup. If the server uses `XDG_CONFIG_HOME` or `REX_CONFIG`, use
   **Copy Config File Path** in Rex to find the active file and merge the
   bindings there.
3. Open a local Rex tab. Check the config and reload it on the server's Mac.
   On 6 December 2026 the Studio's `~/.config/rex/init.lua` matched this
   repo's file, apart from its header comments. The Studio file is a copy,
   not a link.

   ```sh
   rex_cli="${REX_BIN_DIR:?Open a local Rex tab first}/rex"
   "$rex_cli" config check
   "$rex_cli" --autostart=false config reload
   "$rex_cli" --autostart=false keymap
   ```

4. Use **Import Theme File** in the Rex command palette to import
   `~/.config/rex/themes/catppuccin-mocha`. Importing the theme also selects
   it. Then set these Rex settings by hand:

   | Rex setting | Value | Herdr or WezTerm source |
   | --- | --- | --- |
   | Appearance | Dark | Herdr `auto_switch = false` |
   | Style, Tint | Glass, on | Herdr chrome in theme colours |
   | Terminal font and size | `JetBrainsMono Nerd Font`, 14 pt | WezTerm font |
   | Line height | 8 | WezTerm `line_height = 1.08` |
   | Pane padding | 14 pt horizontal, 12 pt vertical | WezTerm `window_padding` |
   | Toolbar layout | Left | Herdr sidebar on the left |
   | Pane headers | Hidden | Herdr panes have no title bar |
   | Tab activity, Idle in Activity | On, on | Herdr agent rows with a state |
   | Tab icon colour | Always | Herdr agent colours |
   | Activity list | By session | Herdr `agent_panel_sort = "spaces"` |

5. Open a fresh shell tab. Leave **Settings > Terminal > Shell > Startup command**
   empty if the macOS login shell is `/bin/zsh`. Otherwise set the startup
   command to `/bin/zsh -l`. Check `ps -p $$ -o comm=` for `zsh`. Check `type fm`
   and `command -v starship` for the FirstMate function and prompt command.
   The installed zsh files load Starship and `~/.config/starship.toml`.

In Rex, press `Ctrl+B`, release it, then press the next key. Press `Ctrl+B`
then `?` to see the keys that can follow. Rex's own `Cmd` shortcuts still work.

| Next key | Rex action | Herdr action |
| --- | --- | --- |
| `h`, `j`, `k`, `l` | Focus the pane to the left, below, above, or to the right | Same |
| `Tab` or `Shift+Tab` | Focus the next or previous pane | Same |
| `Shift+H/J/K/L` | Move the pane past its neighbour in that direction | Swap panes |
| `"` or `%` | Split down or right | Same |
| `z`, `x` or `Shift+P` | Zoom, close or rename the pane | Same |
| `r` | Resize mode. Use `h/j/k/l` or arrows, `=` to balance, `Esc` or `Enter` to leave | Same |
| `y` | Copy mode | Same |
| `c` or `&` | Open or close a tab | Same |
| `n`, `p` or `1` to `9` | Next, previous or numbered tab | Same |
| `Shift+T` | Rename the tab | Same |
| `w` or `g` | Session picker, or go to an agent or terminal | Workspace picker or goto |
| `o` | Open the Activity list of agents that want attention | Jump to the notification target |
| `Shift+N/W/D` | New, rename or close a session | Same, for workspaces |
| `b` or `a` | Toggle the sidebar, or switch it between sessions and agents | Toggle the sidebar |
| `s` or `Shift+R` | Open settings or reload the config | Same |
| `q` | Close the window. Sessions keep running. | Detach |
| `Ctrl+B` | Send one `Ctrl+B` to the program | Not applicable |

The `"`, `%`, `&` and `?` keys are written as `shift+'`, `shift+5`, `shift+7`
and `shift+/` in `init.lua`. Those are the US-layout keys. Rex shows one
sidebar list at a time, so `Ctrl+B` then `a` switches between sessions and
agents. Rex has no equivalent for Herdr's scrollback editor, worktree key,
plugins or agent integrations.

**Herdr inside Rex.** Rex now takes the `Ctrl+B` prefix. To send a Herdr key,
press `Ctrl+B` twice, then the Herdr key. On the host that owns the session,
enter `herdr`, then run `fm` inside Herdr if you need to open FirstMate.
Follow the remote-control instructions above on the Mac Pro.

**FirstMate with the Rex backend.** Use this mode only for a FirstMate home
that the person approved to run on the Rex server's Mac. Open a plain local
Rex tab and run the checks below before launching FirstMate. Both revisions
must be at least 5. The endpoint must start with `unix://`.

```sh
rex_cli="${REX_BIN_DIR:?Open a local Rex tab first}/rex"
"$rex_cli" version
"$rex_cli" --autostart=false api call server.status | jq -r '.api_revision'
"$rex_cli" --autostart=false whoami --json | jq -r '.endpoint'
```

Run `FM_BACKEND=rex fm` in a plain Rex tab for one launch. To select Rex for
the approved FirstMate home, set its `config/backend` to the single word `rex`
and run `fm` in a plain Rex tab. An explicit `FM_BACKEND` takes precedence over
the file. With both unset, FirstMate detects a native Rex tab. For setup and an
authorised test task, see [FirstMate's Rex backend guide](https://github.com/karanmrn/firstmate/blob/main/docs/rex-backend.md).

#### Rex not behaving like the Mac Studio

1. **Check the host.** Run `hostname -s` in the tab. Check which Mac owns the
   shell and which Mac owns the existing FirstMate session.
2. **Check the shell.** If `fm` is missing or the prompt differs, check the
   zsh and Starship checks above. Run `readlink ~/.zshrc` and
   `readlink ~/.config/starship.toml`. Open a new zsh tab after fixing the links.
3. **Check the shortcuts.** Validate and reload the active `init.lua`. Check
   `keymap` for the file's bindings. Use **Change Shortcut…** in Rex to check
   shortcuts saved in the app. Those take precedence over the file. If a Herdr
   key does nothing inside Rex, press `Ctrl+B` twice before the key.
4. **Check the appearance.** Confirm the imported `catppuccin-mocha` theme and
   each setting in the table in step 4. The font and theme are Rex app
   settings. The Lua file installs shortcuts only.
5. **Check the backend.** If `fm` picks Herdr in a plain Rex tab, check the
   shell for an inherited `FM_BACKEND=herdr` and check `config/backend` in
   the intended FirstMate home. Start a fresh tab after fixing stale shell
   startup settings. If `rex` is missing from `PATH`, use `$REX_BIN_DIR/rex`.
   If the version or endpoint check fails, update Rex or use the local server.
   Report an unavailable server or missing beta access as incomplete.

## 9. Install the daily update script

```sh
gh repo clone karanmrn/mac-studio-setup ~/mac-studio-setup
test -x ~/mac-studio-setup/scripts/update-all.sh
```

Expected: the clone succeeds and the script is executable. If the directory
exists, inspect its remote and changes before continuing. If the check fails,
report the error. Read the script before running it. It updates packages,
skills and FirstMate, and writes a log. Run it only when the person authorises
the updates and no local pipeline is active:

```sh
~/mac-studio-setup/scripts/update-all.sh
tail -n 50 ~/karan-agent-workspace/data/deck/update-all.log
```

Expected: the log ends with `done`. Inspect the entire new log section for
errors and skipped steps. The script can continue after failures, so `done`
alone is not proof of success. Report each failure. The script is available for
manual daily use. A scheduled LaunchAgent is not installed by these commands.

## 10. Final checklist

Run and report each check, including failures and items requiring the person:

```sh
uname -m
brew bundle check --file="$HOME/.dotfiles-karan/Brewfile"
gh auth status
claude auth status
codex login status
vercel whoami
supabase projects list
herdr --version
herdr integration status
command -v claude codex pi grok vercel supabase
ls -d /Applications/WezTerm.app /Applications/Ghostty.app
readlink ~/.zshrc
readlink ~/.config/agents/AGENTS.md
test -x ~/mac-studio-setup/scripts/update-all.sh
```

Also report the FirstMate remote, installed skills, Claude plugin and MCP
status, key-file permissions, and the person's terminal appearance check. If
the person uses Rex, report the config check, shortcuts, and selected backend.
State whether the remote Studio session was reached. List every unchecked
Studio setting, missing tool, login, permission, key, and package. The checks
prove only the listed items. They do not prove that both Macs are identical.
