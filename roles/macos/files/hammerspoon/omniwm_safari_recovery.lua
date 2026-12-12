local M = {}

function M.new(hs, notify)
  local state = {entries = {}, windows = {}}
  local helper = os.getenv("HOME") .. "/.local/bin/recover-omniwm-workspaces"

  local function remember(window)
    local app = window:application()
    local id = window:id()
    if not app or app:bundleID() ~= "com.apple.Safari" or not id then return end
    local pid = app:pid()
    local key = tostring(pid) .. ":" .. tostring(id)
    if state.entries[key] then return end
    local entry = {key = key, pid = pid, id = id}
    state.entries[key] = entry
    state.windows[window] = entry
    return entry
  end

  local function created(window)
    local entry = remember(window)
    if not entry then return end
    local task
    task = hs.task.new(helper, function(exitCode, stdout, stderr)
      if state.entries[entry.key] ~= entry or entry.task ~= task then return end
      entry.task = nil
      if exitCode ~= 0 then
        local detail = (stderr ~= "" and stderr or stdout):gsub("%s+$", "")
        notify("Safari workspace recovery failed: " .. detail)
      end
    end, {
      "--bundle-id", "com.apple.Safari",
      "--pid", tostring(entry.pid), "--window-id", tostring(entry.id),
    })
    if not task then
      notify("Could not create Safari workspace recovery task")
      return
    end
    entry.task = task
    if not task:start() then
      entry.task = nil
      notify("Could not start Safari workspace recovery task")
    end
  end

  local function destroyed(window)
    local entry = state.windows[window]
    if not entry then return end
    state.windows[window] = nil
    state.entries[entry.key] = nil
    local task = entry.task
    entry.task = nil
    if task then task:terminate() end
  end

  state.watcher = hs.window.filter.new(false):setAppFilter("Safari", {
    allowRoles = "AXStandardWindow",
  })
  for _, window in ipairs(state.watcher:getWindows()) do
    remember(window)
  end
  state.watcher:subscribe({
    [hs.window.filter.windowCreated] = created,
    [hs.window.filter.windowDestroyed] = destroyed,
  }, nil, false)
  return state
end

return M
