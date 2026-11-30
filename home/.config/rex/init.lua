-- Mirror WezTerm's Ctrl+A shortcuts. Leave Ctrl+B available for Herdr.
rex.bind("ctrl+a>shift+\\", "pane.split.right")
rex.bind("ctrl+a>-", "pane.split.down")
rex.bind("ctrl+a>h", "pane.focus.left")
rex.bind("ctrl+a>j", "pane.focus.down")
rex.bind("ctrl+a>k", "pane.focus.up")
rex.bind("ctrl+a>l", "pane.focus.right")
rex.bind("ctrl+a>z", "pane.zoom")
rex.bind("ctrl+a>c", "client.tab.new")
rex.bind("ctrl+a>space", "client.palette.toggle")
rex.bind("ctrl+a>ctrl+a", "pane.send_key", { key = "ctrl+a" })

local function open_tab(label, command, cwd)
  local result, err = rex.session.new_window{
    label = label,
    layout = rex.layout.block{
      flavor = "com.superlogical.terminal.shell",
      options = {
        shell = "none",
        command = command,
        cwd = cwd,
        exit = { on_completion = false },
      },
    },
  }
  if not result then error(err) end
end

rex.action{
  name = "firstmate_rex",
  title = "FirstMate: Launch with Rex Backend",
  run = function()
    open_tab("FirstMate", { "/bin/zsh", "-lic", "FM_BACKEND=rex fm" })
  end,
}
rex.bind("ctrl+a>f", "firstmate_rex")

rex.action{
  name = "devin_model",
  title = "Devin: Pick a Model",
  run = function()
    local devin = os.getenv("HOME") .. "/.local/bin/devin"
    local models = rex.exec({ devin, "models" }, { timeout = 5 })
    if not models or not models.ok then
      error("Could not run devin models. Check ~/.local/bin/devin and Devin login.")
    end

    local items = { { id = "default", title = "default (Devin picks the model)" } }
    local seen = { default = true }
    for line in models.stdout:gmatch("[^\n]+") do
      local id, description = line:match("^  ([%w][%w%.%-]+)%s%s%s+(.*)$")
      if id and not seen[id] then
        seen[id] = true
        items[#items + 1] = { id = id, subtitle = description }
      end
    end

    local model, reason = rex.ui.pick{ title = "Devin model", items = items }
    if reason == "cancelled" then return end
    if not model then error("Could not open the Devin model picker: " .. reason) end

    local command = { "/bin/zsh", "-lic", 'exec "$@"', "devin", devin }
    if model ~= "default" then
      command[#command + 1] = "--model"
      command[#command + 1] = model
    end
    local directory = rex.block.call("com.superlogical.terminal", "pwd", {})
    local reported_path = directory and directory.pwd or ""
    local cwd = reported_path:match("^file://[^/]*(/.*)$")
    if cwd then
      cwd = cwd:gsub("%%(%x%x)", function(hex) return string.char(tonumber(hex, 16)) end)
    else
      cwd = reported_path:match("^/.*$")
    end
    open_tab("Devin", command, cwd)
  end,
}
rex.bind("ctrl+a>d", "devin_model")
