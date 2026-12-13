from lupa.lua51 import LuaRuntime
import pytest

from logic.catalog import WOW_IDS
from logic.run_import import parse_run, suggested_checks
from validate_project import ROOT


def load_addon(*, start=True):
    lua = LuaRuntime()
    lua.execute("""
    widgets = {}
    local methods = {}
    function methods:SetScript(event, callback) self[event] = callback end
    methods.HookScript = methods.SetScript
    function methods:SetPoint(...) self.point = {...} end
    function methods:GetCenter() return self.centerX, self.centerY end
    function methods:StartMoving() self.moving = true end
    function methods:StopMovingOrSizing() self.moving = false end
    function methods:SetTexture(path) self.texturePath = path end
    methods.SetNormalTexture = methods.SetTexture
    function methods:SetAlpha(alpha) self.alpha = alpha end
    function methods:SetText(text)
        self.text = text
        self.selection = ""
        local callback = rawget(self, "OnTextChanged")
        if callback then callback(self) end
    end
    function methods:GetText() return self.text end
    function methods:HighlightText() self.selection = self.text end
    function methods:IsShown() return self.shown end
    function methods:Show() self.shown = true end
    function methods:Hide() self.shown = false end
    function methods:CreateFontString() return CreateFrame() end
    function methods:CreateTexture()
        self.illustration = setmetatable({}, getmetatable(self))
        return self.illustration
    end
    UIParent = {GetCenter = function() return 960, 540 end}
    Minimap = {}
    function CreateFrame(_, name, parent)
        local frame = setmetatable({}, {__index = function(_, name)
            return methods[name] or function() end
        end})
        frame.TitleText = frame
        frame.InsetBg = setmetatable({}, getmetatable(frame))
        widgets[#widgets + 1] = frame
        if name then _G[name] = frame end
        frame.parent = parent
        return frame
    end
    SlashCmdList = {}
    secret = {}
    function issecretvalue(value) return value == secret end
    function issecrettable() return false end
    activeSpec = 265
    C_SpecializationInfo = {GetSpecialization = function() return 1 end,
                            GetSpecializationInfo = function() return activeSpec, "Affliction" end}
    function UnitClass() return "Warlock" end
    function UnitFullName() return "Test", "Realm" end
    function GetServerTime() return 1796830000 end
    instanceID, map, level, keyStart = 2813, 587, 10, 80
    inDungeon = true
    function GetInstanceInfo()
        if inDungeon then return "Murder Row", "party", 8, nil, nil, nil, nil, instanceID end
        return "Outside", "none", 0
    end
    timers = {}
    C_Timer = {After = function(_, callback) table.insert(timers, callback) end}
    elapsed = 120
    Enum = {WorldElapsedTimerTypes = {ChallengeMode = 2}}
    function GetWorldElapsedTimers() return 1 end
    function GetWorldElapsedTime() return "", elapsed, Enum.WorldElapsedTimerTypes.ChallengeMode end
    C_MythicPlus = {GetCurrentSeason = function() return 18 end}
    keyActive = true
    C_ChallengeMode = {
        GetActiveChallengeMapID = function() return map end,
        GetActiveKeystoneInfo = function() return level end,
        GetStartTime = function() return keyStart end,
        IsChallengeModeActive = function() return inDungeon and keyActive end,
        GetMapUIInfo = function() return "Murder Row" end,
        GetChallengeCompletionInfo = function()
            return {mapChallengeModeID = 587, level = 10, time = 2500000, onTime = false, practiceRun = false}
        end,
    }
    forces = "305%"
    firstBoss, secondBoss, scenarioComplete = true, false, false
    C_ScenarioInfo = {
        GetScenarioInfo = function() return {isComplete = scenarioComplete} end,
        GetScenarioStepInfo = function() return {numCriteria = 3} end,
        GetCriteriaInfo = function(i)
            if i == 1 then return {criteriaType = 165, assetID = 3101, completed = firstBoss} end
            if i == 2 then return {criteriaType = 165, assetID = 3102, completed = secondBoss} end
            return {isWeightedProgress = true, totalQuantity = 400, quantityString = forces}
        end,
    }
    function fire(event, arg) widgets[1]:OnEvent(event, arg) end
    function exportRun() widgets[4]:OnClick(); return widgets[3].text end
    """)
    lua.execute((ROOT / "addon/APWoW/APWoW.lua").read_text(encoding="utf-8"), "APWoW")
    lua.execute('fire("ADDON_LOADED", "APWoW")')
    if start:
        lua.execute('fire("CHALLENGE_MODE_START")')
    return lua


def test_addon_background_and_drag_position():
    lua = load_addon()
    panel = lua.eval("widgets[1]")
    assert panel.text == "JyroPielago APWoW MidnightS2"
    assert panel.illustration.texturePath == r"Interface\AddOns\APWoW\Media\Jyrodoro.tga"
    assert panel.illustration.alpha == 0.30
    lua.execute("""
    local panel = widgets[1]
    panel:OnDragStart()
    assert(panel.moving)
    panel.centerX, panel.centerY = 820, 620
    panel:OnDragStop()
    assert(not panel.moving)
    fire("ADDON_LOADED", "APWoW")
    """)
    assert panel.point[4] == -140 and panel.point[5] == 80
    assert parse_run(lua.eval("exportRun()")).bosses == {3101}


def test_minimap_icon_toggles_the_same_panel_as_the_slash_command():
    lua = load_addon()
    assert lua.eval("APWoWMinimapButton.parent == Minimap")
    assert lua.eval("APWoWMinimapButton.texturePath == widgets[1].illustration.texturePath")
    lua.execute("""
    local panel = APWoWFrame
    assert(not panel:IsShown())
    APWoWMinimapButton:OnClick()
    assert(panel:IsShown())
    APWoWMinimapButton:OnClick()
    assert(not panel:IsShown())
    SlashCmdList.APWOW()
    assert(panel:IsShown())
    """)


def test_lua_exports_observed_progress_and_completed_runs_for_manual():
    lua = load_addon()
    partial = parse_run(lua.eval("exportRun()"))
    assert partial.forces == 7625 and partial.result == "partial"
    assert "Murder Row - Enemy Forces 75%" in suggested_checks(partial, legacy_forces=True)
    lua.execute('forces = secret; fire("SCENARIO_CRITERIA_UPDATE")')
    assert parse_run(lua.eval("exportRun()")).forces == 7625
    lua.execute('fire("CHALLENGE_MODE_COMPLETED")')
    complete = parse_run(lua.eval("exportRun()"))
    assert complete.result == "overtime" and complete.forces == 10000
    assert "Murder Row - Complete as Affliction Warlock" in suggested_checks(complete)


def test_lua_does_not_export_a_key_after_changing_specs():
    lua = load_addon()
    lua.execute('activeSpec = 266; fire("PLAYER_SPECIALIZATION_CHANGED", "player")')
    assert lua.eval("exportRun()") == ""


def test_export_reselects_the_full_code_and_restores_an_edited_suffix():
    lua = load_addon()
    lua.execute("""
    C_ChallengeMode.GetChallengeCompletionInfo = function()
        return {mapChallengeModeID = 587, level = 10, onTime = true, practiceRun = false}
    end
    fire("CHALLENGE_MODE_COMPLETED")
    """)
    original = lua.eval("exportRun()")
    assert original == "WOWMPLUS1:18:587:265:10:1796830000:10000:3101:timed"
    assert parse_run(original).result == "timed"
    assert lua.eval("widgets[3].selection") == original

    lua.execute('local box = widgets[3]; box:SetText(box.text:gsub(":t", ""))')
    assert lua.eval("widgets[3].text") == original
    assert lua.eval("widgets[3].selection") == original

    lua.execute('local box = widgets[3]; box.selection = "time"; box:OnMouseUp()')
    assert lua.eval("widgets[3].selection") == original


def test_lua_preserves_partial_progress_and_resumes_the_same_key_on_reentry():
    lua = load_addon()
    lua.execute('inDungeon = false; fire("PLAYER_ENTERING_WORLD")')
    assert parse_run(lua.eval("exportRun()")).forces == 7625
    lua.execute('inDungeon = true; secondBoss = true; fire("PLAYER_ENTERING_WORLD")')
    assert parse_run(lua.eval("exportRun()")).bosses == {3101, 3102}
    lua.execute('fire("CHALLENGE_MODE_COMPLETED")')
    assert parse_run(lua.eval("exportRun()")).result == "overtime"


def test_reconstructs_active_key_without_saved_data_once_wow_restores_the_timer():
    lua = load_addon(start=False)
    lua.execute('secondBoss = true; elapsed = secret; fire("PLAYER_ENTERING_WORLD")')
    assert lua.eval("APWoWLog.active") is None
    lua.execute("elapsed = 120; table.remove(timers, 1)()")
    run = parse_run(lua.eval("exportRun()"))
    assert (run.dungeon, run.level, run.started_at, run.bosses, run.result) == (
        "murder_row", 10, 1796829880, {3101, 3102}, "partial",
    )
    lua.execute('fire("CHALLENGE_MODE_COMPLETED")')
    assert parse_run(lua.eval("exportRun()")).result == "overtime"


def test_new_key_of_same_map_and_level_does_not_inherit_bosses():
    lua = load_addon()
    lua.execute('keyStart = 100; firstBoss = false; secondBoss = true; fire("PLAYER_ENTERING_WORLD")')
    assert parse_run(lua.eval("exportRun()")).bosses == {3102}
    assert lua.eval("APWoWLog.last.bosses[3101]") is True


@pytest.mark.parametrize(("current_state", "on_time", "result"), [
    ("", "true", "timed"),
    ("", "false", "overtime"),
    ("", "secret", "completed"),
    ("keyStart = 0", "true", "completed"),
    ("keyStart = secret; completionDuration = secret", "secret", "completed"),
    ("keyStart = 0; instanceID = 9999", "true", "partial"),
    ("keyStart = 100", "true", "partial"),
    ("instanceID = 9999", "true", "partial"),
    ("scenarioComplete = false", "true", "partial"),
])
def test_reconnect_after_completion_requires_the_same_finished_instance(current_state, on_time, result):
    lua = load_addon(start=False)
    lua.execute("""
        APWoWLog.active = {map = 587, level = 10, spec = 265, startedAt = 1796829880,
                          gameStart = 80, instanceID = 2813, bosses = {[3101] = true}}
        keyActive = false
        secondBoss = true
        scenarioComplete = true
    """)
    lua.execute("completionDuration = 2000000")
    lua.execute(current_state)
    lua.execute(f"""
        C_ChallengeMode.GetChallengeCompletionInfo = function()
            return {{mapChallengeModeID = 587, level = 10, time = completionDuration, onTime = {on_time}, practiceRun = false}}
        end
    """)
    lua.execute('fire("PLAYER_ENTERING_WORLD")')
    run = parse_run(lua.eval("exportRun()"))
    assert run.result == result
    expected_bosses = {3101} if result == "partial" else set(WOW_IDS["dungeons"]["murder_row"]["bosses"])
    assert run.bosses == expected_bosses
    checks = suggested_checks(run)
    assert ("Murder Row - Keystone Completed" in checks) == (result != "partial")
    assert ("Murder Row - Keystone Timed" in checks) == (result == "timed")
