local addonName = ...
local SEASON = 18
local artwork = [[Interface\AddOns\]] .. addonName .. [[\Media\Jyrodoro.tga]]
local panel = CreateFrame("Frame", "APWoWFrame", UIParent, "BasicFrameTemplateWithInset")
panel:SetSize(488, 290)
panel:SetPoint("CENTER")
panel:SetMovable(true)
panel:SetClampedToScreen(true)
panel:EnableMouse(true)
panel:RegisterForDrag("LeftButton")
local dragging = false
local function stopDragging(frame)
    if not dragging then return end
    dragging = false
    frame:StopMovingOrSizing()
    local x, y = frame:GetCenter()
    local screenX, screenY = UIParent:GetCenter()
    frame:SetUserPlaced(false)
    if x and y and screenX and screenY then
        APWoWLog.position = {x = x - screenX, y = y - screenY}
    end
end
panel:SetScript("OnDragStart", function(frame)
    frame:StartMoving()
    dragging = true
end)
panel:SetScript("OnDragStop", stopDragging)
panel:HookScript("OnHide", stopDragging)

if panel.InsetBg then
    panel.InsetBg:SetVertexColor(0.60, 0.60, 0.60)
end
local illustration = panel:CreateTexture(nil, "BACKGROUND", nil, 2)
illustration:SetTexture(artwork)
illustration:SetPoint("CENTER", 104, 6)
illustration:SetSize(208, 208)
illustration:SetAlpha(0.30)

local title = panel.TitleText or panel:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
title:SetPoint("TOP", 0, -5)
title:SetText("JyroPielago APWoW MidnightS2")
panel:Hide()

local progress = panel:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
progress:SetPoint("TOPLEFT", 16, -34)
progress:SetPoint("TOPRIGHT", -16, -34)
progress:SetJustifyH("LEFT")
progress:SetJustifyV("TOP")

local exportText = ""
local export = CreateFrame("EditBox", nil, panel, "InputBoxTemplate")
export:SetPoint("BOTTOMLEFT", 20, 19)
export:SetPoint("BOTTOMRIGHT", -20, 19)
export:SetHeight(27)
export:SetFontObject(GameFontHighlightSmall)
export:SetAutoFocus(false)
export:SetScript("OnEscapePressed", function(box) box:ClearFocus() end)
export:SetScript("OnEditFocusGained", function(box) box:HighlightText() end)
export:SetScript("OnMouseUp", function(box) box:HighlightText() end)
export:SetScript("OnTextChanged", function(box)
    -- Keep the native EditBox selectable for Ctrl+C, but restore any user edits.
    if box:GetText() ~= exportText then
        box:SetText(exportText)
        box:HighlightText()
    end
end)

local function setExportText(text)
    exportText = text
    export:SetText(text)
end

local copy = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
copy:SetSize(155, 24)
copy:SetPoint("BOTTOMLEFT", 16, 52)
copy:SetText("Prepare copy")
local copyHelp = panel:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
copyHelp:SetPoint("LEFT", copy, "RIGHT", 8, 0)
copyHelp:SetText("Press Ctrl+C to copy the full code.")

local active
local startSequence = 0
local objectives = {}
local notice = "Start a Midnight Season 2 Mythic+ key."

local function public(value)
    return not issecretvalue(value)
end

local function readable(tableValue)
    return public(tableValue) and type(tableValue) == "table" and not issecrettable(tableValue)
end

local function number(value)
    if public(value) and type(value) == "number" then return value end
end

local function playerSpec()
    local index = number(C_SpecializationInfo.GetSpecialization())
    if not index or index <= 0 then return end
    local id, name = C_SpecializationInfo.GetSpecializationInfo(index)
    if public(name) then return number(id), name end
    return number(id)
end

local function currentRun()
    return active or APWoWLog.active or APWoWLog.last
end

local function formatExport(run)
    local bosses = {}
    for id in pairs(run.bosses) do bosses[#bosses + 1] = id end
    table.sort(bosses)
    -- WoW interprets pipe sequences such as "|t" as UI markup when copying.
    return table.concat({
        "WOWMPLUS1", SEASON, run.map, run.spec, run.level, run.startedAt, run.forces or 0,
        #bosses > 0 and table.concat(bosses, ",") or "-", run.result or "partial",
    }, ":")
end

local function render()
    if not panel:IsShown() then return end
    local _, specName = playerSpec()
    local name, realm = UnitFullName("player")
    local className = UnitClass("player")
    if not public(name) or not name then name = "Player" end
    if public(realm) and realm and realm ~= "" then name = name .. "-" .. realm end
    if public(className) and className then name = name .. " / " .. className end
    local lines = {name .. " / " .. (specName or "Unknown specialization"), notice}
    local run = currentRun()
    if run then
        local mapName = C_ChallengeMode.GetMapUIInfo(run.map)
        if not public(mapName) or not mapName then mapName = "Map " .. run.map end
        local result = run.result or (active and "in progress" or "partial")
        lines[#lines + 1] = ("%s +%d / %s"):format(mapName, run.level, result)
        lines[#lines + 1] = "Enemy Forces: " .. (run.forces and ("%.2f%%"):format(run.forces / 100) or "unavailable")
        local seen = 0
        for _ in pairs(run.bosses) do seen = seen + 1 end
        lines[#lines + 1] = "Bosses recorded: " .. seen
        for _, objective in ipairs(objectives) do lines[#lines + 1] = objective end
        if run.invalid then lines[#lines + 1] = run.invalid end
    end
    copy:SetEnabled(run ~= nil and not run.invalid)
    progress:SetText(table.concat(lines, "\n"))
end

local function refreshCriteria()
    if not active then return end
    local step = C_ScenarioInfo.GetScenarioStepInfo()
    if not readable(step) or not number(step.numCriteria) then return end
    local rows = {}
    for i = 1, step.numCriteria do
        local info = C_ScenarioInfo.GetCriteriaInfo(i)
        if readable(info) then
            if public(info.isWeightedProgress) and info.isWeightedProgress then
                local total = number(info.totalQuantity)
                local current = public(info.quantityString) and type(info.quantityString) == "string"
                    and tonumber(info.quantityString:match("^%s*(%d+)%%?%s*$"))
                local completed = public(info.completed) and info.completed
                if completed or (current and total and total > 0) then
                    local forces = completed and 10000 or math.min(10000, math.floor(current * 10000 / total))
                    active.forces = math.max(active.forces or 0, forces)
                end
            elseif number(info.criteriaType) == 165 then
                local id = number(info.assetID)
                if id and id > 0 and public(info.completed) and info.completed then
                    active.bosses[id] = true
                end
                if id and public(info.description) and type(info.description) == "string" then
                    rows[#rows + 1] = (active.bosses[id] and "Done: " or "Pending: ") .. info.description
                end
            end
        end
    end
    objectives = rows
    render()
end

local function finish(result)
    if not active then return end
    active.result = result
    APWoWLog.last = active
    APWoWLog.active = nil
    active = nil
    setExportText("")
    render()
end

local function trackRun(map, level, startedAt, spec, gameStart, instanceID, message)
    active = {map = map, spec = spec, level = level, startedAt = startedAt, bosses = {},
              gameStart = gameStart, instanceID = instanceID}
    APWoWLog.active = active
    objectives = {}
    setExportText("")
    notice = message
    refreshCriteria()
    render()
end

local function beginRun(sequence, remaining, startedAt, spec)
    if sequence ~= startSequence then return end
    local map = number(C_ChallengeMode.GetActiveChallengeMapID())
    local level = number(C_ChallengeMode.GetActiveKeystoneInfo())
    local season = number(C_MythicPlus.GetCurrentSeason())
    if season and season > 0 and season ~= SEASON then
        notice = "This addon export targets Midnight Season 2."
    elseif season == SEASON and map and map > 0 and level and level >= 2 and spec and spec > 0 then
        trackRun(map, level, startedAt, spec, number(C_ChallengeMode.GetStartTime()),
                 number(select(8, GetInstanceInfo())), "Tracking this key. Copy the report when ready.")
    elseif remaining > 0 then
        C_Timer.After(0.25, function() beginRun(sequence, remaining - 1, startedAt, spec or playerSpec()) end)
    else
        notice = "Could not identify this key at the start. Use manual checks."
    end
    render()
end

local function completionResult(run, info, timingConfirmed)
    if not readable(info) or number(info.mapChallengeModeID) ~= run.map or number(info.level) ~= run.level
            or not public(info.practiceRun) or type(info.practiceRun) ~= "boolean" then
        return nil
    end
    if info.practiceRun then
        run.invalid = "Practice runs cannot be imported."
        return "partial"
    end
    if timingConfirmed and public(info.onTime) and type(info.onTime) == "boolean" then
        return info.onTime and "timed" or "overtime"
    end
    return "completed"
end

local function finishCompleted(result)
    refreshCriteria()
    if result ~= "partial" then active.forces = 10000 end
    notice = result == "completed" and "Key finished. Timer not verified. Copy the report when ready."
        or "Key finished. Copy the report when ready."
    finish(result)
end

local function sameKey(run, map, level, gameStart, instanceID)
    return run and gameStart and gameStart > 0 and run.gameStart == gameStart
        and run.map == map and run.level == level and (not run.instanceID or run.instanceID == instanceID)
end

local function recoveredStart()
    for _, timerID in ipairs({GetWorldElapsedTimers()}) do
        if number(timerID) then
            local _, elapsed, timerType = GetWorldElapsedTime(timerID)
            elapsed = number(elapsed)
            if elapsed and elapsed >= 0 and number(timerType) == Enum.WorldElapsedTimerTypes.ChallengeMode then
                return GetServerTime() - math.floor(elapsed)
            end
        end
    end
end

local function reconcile(sequence, remaining)
    if sequence ~= startSequence then return end
    local _, instanceType, difficulty, _, _, _, _, instanceID = GetInstanceInfo()
    local saved = APWoWLog.active
    if public(instanceType) and public(difficulty) and instanceType and difficulty
            and (instanceType ~= "party" or difficulty ~= 8) then
        active = nil
        objectives = {}
        notice = saved and "Outside the key. The saved report contains partial progress."
            or "Start a Midnight Season 2 Mythic+ key."
        setExportText("")
        render()
        return
    end

    local season = number(C_MythicPlus.GetCurrentSeason())
    local isActive = C_ChallengeMode.IsChallengeModeActive()
    if public(instanceType) and public(difficulty) and instanceType == "party" and difficulty == 8
            and season == SEASON and public(isActive) and type(isActive) == "boolean" then
        instanceID = number(instanceID)
        local map = number(C_ChallengeMode.GetActiveChallengeMapID())
        local level = number(C_ChallengeMode.GetActiveKeystoneInfo())
        local gameStart = number(C_ChallengeMode.GetStartTime())
        local spec = playerSpec()
        if isActive and map and map > 0 and level and level >= 2 and gameStart and gameStart > 0 and spec and spec > 0 then
            if sameKey(saved, map, level, gameStart, instanceID) then
                active = saved
                if spec ~= active.spec then
                    active.invalid = "Starting specialization could not be verified."
                    setExportText("")
                end
                notice = "Resumed this key. Progress refreshed from the current instance."
                refreshCriteria()
                render()
                return
            elseif sameKey(APWoWLog.last, map, level, gameStart, instanceID) then
                return  -- The game can briefly report an active challenge after completion.
            end
            local startedAt = recoveredStart()
            if startedAt and startedAt > 0 then
                active = saved
                finish("partial")
                trackRun(map, level, startedAt, spec, gameStart, instanceID,
                         "Recovered an in-progress key. Verify your starting permissions before importing.")
                return
            end
        elseif not isActive and saved and spec == saved.spec then
            local scenario = C_ScenarioInfo.GetScenarioInfo()
            local info = C_ChallengeMode.GetChallengeCompletionInfo()
            if readable(scenario) and public(scenario.isComplete) and scenario.isComplete and readable(info) then
                local matchingStart = sameKey(saved, number(info.mapChallengeModeID), number(info.level),
                                              gameStart, instanceID)
                local hasDuration = (number(info.time) or 0) > 0
                -- The finished scenario can still establish completion if WoW no longer exposes the start.
                local missingStart = (not gameStart or gameStart == 0) and instanceID and instanceID == saved.instanceID
                local result = (matchingStart or missingStart)
                    and completionResult(saved, info, matchingStart and hasDuration)
                if result then
                    active = saved
                    finishCompleted(result)
                    return
                end
            end
        end
    end

    active = nil
    objectives = {}
    setExportText("")
    if remaining > 0 then
        notice = "Checking the current Mythic+ instance..."
        C_Timer.After(0.25, function() reconcile(sequence, remaining - 1) end)
    else
        notice = saved and "Run recovery could not be verified. Saved progress is partial."
            or "No current Mythic+ key could be verified."
    end
    render()
end

copy:SetScript("OnClick", function()
    local run = currentRun()
    if run and not run.invalid then
        setExportText(formatExport(run))
        export:SetFocus()
        export:HighlightText()
    end
end)

local function togglePanel()
    if panel:IsShown() then
        panel:Hide()
    else
        panel:Show()
        render()
    end
end

SLASH_APWOW1 = "/apwow"
SlashCmdList.APWOW = togglePanel

local minimapButton = CreateFrame("Button", "APWoWMinimapButton", Minimap)
minimapButton:SetSize(30, 30)
minimapButton:SetPoint("RIGHT", Minimap, "LEFT", 3, -16)
minimapButton:SetNormalTexture(artwork)
minimapButton:SetHighlightTexture([[Interface\Minimap\UI-Minimap-ZoomButton-Highlight]], "ADD")
minimapButton:RegisterForClicks("LeftButtonUp")
minimapButton:SetScript("OnClick", togglePanel)
minimapButton:SetScript("OnEnter", function(button)
    GameTooltip:SetOwner(button, "ANCHOR_LEFT")
    GameTooltip:SetText("JyroPielago APWoW")
    GameTooltip:AddLine("Click to open or close the Mythic+ panel.", 1, 1, 1)
    GameTooltip:Show()
end)
minimapButton:SetScript("OnLeave", function() GameTooltip:Hide() end)

for _, event in ipairs({"ADDON_LOADED", "PLAYER_ENTERING_WORLD", "PLAYER_SPECIALIZATION_CHANGED",
                        "CHALLENGE_MODE_START", "CHALLENGE_MODE_COMPLETED", "CHALLENGE_MODE_RESET",
                        "SCENARIO_CRITERIA_UPDATE", "SCENARIO_POI_UPDATE"}) do
    panel:RegisterEvent(event)
end

panel:SetScript("OnEvent", function(_, event, arg)
    if event == "ADDON_LOADED" then
        if arg == addonName then
            APWoWLog = APWoWLog or {}
            local position = APWoWLog.position
            if type(position) == "table" and type(position.x) == "number" and type(position.y) == "number" then
                panel:ClearAllPoints()
                panel:SetPoint("CENTER", UIParent, "CENTER", position.x, position.y)
            end
        end
    elseif event == "CHALLENGE_MODE_START" then
        startSequence = startSequence + 1
        active = active or APWoWLog.active
        finish("partial")
        objectives = {}
        setExportText("")
        beginRun(startSequence, 20, GetServerTime(), playerSpec())
    elseif event == "PLAYER_ENTERING_WORLD" then
        startSequence = startSequence + 1
        reconcile(startSequence, 20)
    elseif event == "PLAYER_SPECIALIZATION_CHANGED" and arg == "player" then
        if active and playerSpec() ~= active.spec then
            active.invalid = "Specialization changed. Use the manual checks instead."
            setExportText("")
        end
        render()
    elseif event == "CHALLENGE_MODE_COMPLETED" and active then
        local result = completionResult(active, C_ChallengeMode.GetChallengeCompletionInfo(), true)
        if result then
            finishCompleted(result)
        else
            refreshCriteria()
            notice = "Completion could not be verified. The report is partial."
            finish("partial")
        end
    elseif event == "CHALLENGE_MODE_COMPLETED" then
        startSequence = startSequence + 1
        reconcile(startSequence, 20)
    elseif event == "CHALLENGE_MODE_RESET" then
        startSequence = startSequence + 1
        active = active or APWoWLog.active
        finish("partial")
    elseif event == "SCENARIO_CRITERIA_UPDATE" or event == "SCENARIO_POI_UPDATE" then
        refreshCriteria()
    end
end)
