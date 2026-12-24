# frozen_string_literal: true

require "json"
require "minitest/autorun"
require "open3"
require "tmpdir"

class ConfigureOmniwmSettingsTest < Minitest::Test
  HELPER = File.expand_path("../roles/macos/files/configure-omniwm-settings", __dir__)
  SOURCE = <<~'LUAU'
    --!strict
    local settings: OmniWMSettings = {
        nested = { { 1, 2, }, }, general = { ipcEnabled = false, other = "keep \"{}\",", },
        workspaceBar = { iconOverrides = { ["a.b"] = "猫", }, },
        hotkeys = {
            { id = "focus.left", binding = "Option+Left Arrow", },
            { id = "other", binding = "Control+Option+Left Arrow", },
        },
        appRules = {
            { bundleId = "com.openai.codex", id = "old", minWidth = 800.0, },
            { bundleId = "com.openai.codex", id = "duplicate", assignToWorkspace = "9", },
            { bundleId = "com.openai.codex", axRole = "dialog", assignToWorkspace = "7", },
            { bundleId = "com.apple.finder", assignToWorkspace = "1", layout = "float", },
        },
        workspaces = {
            { name = "1", id = "existing", displayName = "remove", },
        },
    }
    return settings
  LUAU

  def setup
    @dir = Dir.mktmpdir
    @file = File.join(@dir, "settings.luau")
    File.write(@file, SOURCE)
  end

  def teardown
    FileUtils.remove_entry(@dir)
  end

  def configure(*args)
    out, err, status = Open3.capture3(RbConfig.ruby, HELPER, @file, *args)
    assert status.success?, err
    out.strip
  end

  def test_migration_preserves_custom_values_and_existing_workspace_ids
    assert_equal "changed", configure("--check")
    assert_equal SOURCE, File.read(@file)
    assert_equal "changed", configure("--activate-assignments")
    result = File.read(@file)
    assert_match(/nested = \{\s*\{\s*1,\s*2,\s*\},\s*\}/, result)
    assert_includes result, 'ipcEnabled = true'
    assert_includes result, 'other = "keep \"{}\","'
    assert_includes result, '["a.b"] = "猫"'
    assert_includes result, 'id = "existing"'
    refute_includes result, "displayName"
    assert_equal 10, result.scan('layoutType = "niri"').size
    assert_equal 1, result.scan('binding = "Control+Option+Left Arrow"').size
    assert_includes result, 'binding = "Unassigned"'
    assert_includes result, 'minWidth = 800.0'
    assert_includes result, 'assignToWorkspace = "7"'
    refute_includes result, 'id = "duplicate"'
    assert_includes result, 'titleRegex = "^OmniWM Cheat Sheet$"'
    assert_includes result, 'titleRegex = "^Work —"'
    assert_equal "unchanged", configure("--activate-assignments")
    assert_equal result, File.read(@file)
    assert_equal "changed", configure
    assert_equal ["7"], File.read(@file).scan(/assignToWorkspace = "(.*?)"/).flatten
    assert_equal "unchanged", configure
  end

  def test_invalid_manifests_are_rejected_without_changing_settings
    cases = {
      "malformed JSON" => "{",
      "top-level object" => JSON.generate({"bundleId" => "example"}),
      "unknown key" => JSON.generate([{"bundleId" => "example", "workspace" => "1", "extra" => true}]),
      "missing selector" => JSON.generate([{"workspace" => "1"}]),
      "empty selector" => JSON.generate([{"bundleId" => "", "workspace" => "1"}]),
      "invalid workspace" => JSON.generate([{"bundleId" => "example", "workspace" => "11"}]),
      "invalid regex" => JSON.generate([
        {"bundleId" => "com.apple.Safari", "titleRegex" => "[", "workspace" => "2"}
      ]),
      "unsafe regex string" => JSON.generate([
        {"bundleId" => "com.apple.Safari", "titleRegex" => '^Personal\\s+"', "workspace" => "2"}
      ]),
      "duplicate selector" => JSON.generate([
        {"bundleId" => "example", "workspace" => "1"},
        {"bundleId" => "example", "workspace" => "2"}
      ])
    }

    cases.each do |name, manifest|
      rules = File.join(@dir, "rules.json")
      File.write(rules, manifest)
      _, _, status = Open3.capture3(RbConfig.ruby, HELPER, @file, "--rules", rules)
      refute status.success?, name
      assert_equal SOURCE, File.read(@file), name
    end
  end

  def test_rejects_ambiguous_or_scripted_settings_without_overwriting
    ["general = {},", "command(),", "x = 1 + 2,", 'x = "\\q",', "x = {,",
     "x = { true, key = false },"].each do |entry|
      source = SOURCE.sub("general =") { "#{entry} general =" }
      File.write(@file, source)
      _, _, status = Open3.capture3(RbConfig.ruby, HELPER, @file)
      refute status.success?, entry
      assert_equal source, File.read(@file)
    end
  end
end
