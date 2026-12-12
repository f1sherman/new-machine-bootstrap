package.path = "roles/macos/files/hammerspoon/?.lua;" .. package.path
local recovery = require("omniwm_safari_recovery")

local function window(id, pid, bundle)
  return {
    id = function() return id end,
    application = function()
      return {
        bundleID = function() return bundle or "com.apple.Safari" end,
        pid = function() return pid or 123 end,
      }
    end,
  }
end

local function harness(options)
  options = options or {}
  local tasks, notifications = {}, {}
  local callbacks
  local filter = {}
  function filter:setAppFilter(name, rules)
    assert(name == "Safari" and rules.allowRoles == "AXStandardWindow")
    return self
  end
  function filter:getWindows() return options.existing or {} end
  function filter:subscribe(events, _, immediate)
    assert(not immediate, "loading Hammerspoon must not place existing windows")
    callbacks = events
  end
  local hs = {
    window = {filter = {
      windowCreated = "created", windowDestroyed = "destroyed",
      new = function(default)
        assert(default == false)
        return filter
      end,
    }},
    task = {},
  }
  hs.task.new = function(path, callback, args)
    if options.createFailure then return nil end
    local task = {path = path, args = args, callback = callback}
    function task:start() return not options.startFailure end
    function task:terminate() self.terminated = true end
    tasks[#tasks + 1] = task
    return task
  end
  local controller = recovery.new(hs, function(message)
    notifications[#notifications + 1] = message
  end)
  return {
    controller = controller, tasks = tasks, notifications = notifications,
    created = function(w) callbacks.created(w) end,
    destroyed = function(w) callbacks.destroyed(w) end,
  }
end

local existing = window(1)
local h = harness({existing = {existing}})
assert(#h.tasks == 0, "initialization must not move existing windows")
h.created(existing)
h.created(window(1))
h.created(window(4, 456, "com.google.Chrome"))
assert(#h.tasks == 0, "existing identities and other apps stay unchanged")

local first, second = window(2), window(3)
h.created(first)
h.created(second)
assert(#h.tasks == 2, "new Safari windows get independent tasks while Safari is running")
assert(h.tasks[1].path == os.getenv("HOME") .. "/.local/bin/recover-omniwm-workspaces")
assert(table.concat(h.tasks[1].args, " ") ==
  "--bundle-id com.apple.Safari --pid 123 --window-id 2")
h.created(first)
assert(#h.tasks == 2, "duplicate creation must not overlap placement")
h.tasks[1].callback(0, "recovered", "")
h.created(first)
assert(#h.tasks == 2, "completed placement must not undo a later manual move")
h.destroyed(first)
assert(not h.tasks[1].terminated, "completed tasks are not terminated")
h.destroyed(second)
assert(h.tasks[2].terminated, "closing a window cancels its pending recovery")
h.created(second)
assert(#h.tasks == 3, "a new lifetime can reuse a closed window ID")
h.tasks[2].callback(15, "", "terminated")
h.created(second)
assert(#h.tasks == 3, "old completion cannot clear a new lifetime")
assert(#h.notifications == 0, "cancelled tasks do not report spurious failure")
h.tasks[3].callback(1, "", "IPC failed")
assert(h.notifications[1]:find("IPC failed", 1, true), "helper failure is reported")
h.created(second)
assert(#h.tasks == 3, "a failed placement does not retry on duplicate events")

local relaunched = window(2, 789)
h.created(relaunched)
assert(#h.tasks == 4, "restored windows from a relaunched Safari get new placement")
h.destroyed(existing)
assert(not h.tasks[4].terminated, "closing another window cannot cancel recovery")
h.destroyed(relaunched)
assert(h.tasks[4].terminated, "termination cleanup cancels the relaunched window task")

for _, option in ipairs({"createFailure", "startFailure"}) do
  local broken = harness({[option] = true})
  local target = window(9)
  broken.created(target)
  broken.created(target)
  assert(#broken.notifications == 1, "task failures report once per window lifetime")
  broken.created(window(10))
  assert(#broken.notifications == 2, "task failure does not block another window")
end

print("PASS: one-time Safari window placement lifecycle")
