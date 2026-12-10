from lupa.lua51 import LuaRuntime

from logic.run_import import parse_run, suggested_checks
from validate_project import ROOT


def load_addon():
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
    function CreateFrame()
        local frame = setmetatable({}, {__index = function(_, name)
            return methods[name] or function() end
        end})
        frame.TitleText = frame
        frame.InsetBg = setmetatable({}, getmetatable(frame))
        widgets[#widgets + 1] = frame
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
    inDungeon = true
    function GetInstanceInfo()
        if inDungeon then return "Murder Row", "party", 8 end
        return "Outside", "none", 0
    end
    C_MythicPlus = {GetCurrentSeason = function() return 18 end}
    C_ChallengeMode = {
        GetActiveChallengeMapID = function() return 587 end,
        GetActiveKeystoneInfo = function() return 10 end,
        GetStartTime = function() return 80 end,
        IsChallengeModeActive = function() return inDungeon end,
        GetMapUIInfo = function() return "Murder Row" end,
        GetChallengeCompletionInfo = function()
            return {mapChallengeModeID = 587, level = 10, onTime = false, practiceRun = false}
        end,
    }
    forces = "305%"
    C_ScenarioInfo = {
        GetScenarioStepInfo = function() return {numCriteria = 2} end,
        GetCriteriaInfo = function(i)
            if i == 1 then return {criteriaType = 165, assetID = 3101, completed = true} end
            return {isWeightedProgress = true, totalQuantity = 400, quantityString = forces}
        end,
    }
    function fire(event, arg) widgets[1]:OnEvent(event, arg) end
    function exportRun() widgets[4]:OnClick(); return widgets[3].text end
    """)
    lua.execute((ROOT / "addon/APWoW/APWoW.lua").read_text(encoding="utf-8"), "APWoW")
    lua.execute('fire("ADDON_LOADED", "APWoW"); fire("CHALLENGE_MODE_START")')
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
    lua.execute('inDungeon = true; fire("PLAYER_ENTERING_WORLD"); fire("CHALLENGE_MODE_COMPLETED")')
    assert parse_run(lua.eval("exportRun()")).result == "overtime"
