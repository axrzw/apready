-- P3RAPRecon: finds what Persona 3 Reload changes when you play, for the Archipelago mod (My Ready AP).
-- It never changes the game. Everything goes next to this mod: Mods\P3RAPRecon\recon_*.txt
--   functions.txt  every function of the game's GlobalWorkBpLib (the game-state library) with its parameters
--   flags.txt      every story/progress flag that turns on or off, with the time and the in-game date
--   dungeon.txt    what the Tartarus controller holds (floor numbers), each time it changes
--   marks.txt      F7 = "I just did something" (beat a boss, reached a floor, ranked up a link): a numbered mark
-- Send the recon_*.txt files back. UE4SS.log (in Win64) says where they are written.
local VERSION = "0.2.0"
-- where this mod lives (..\Mods\P3RAPRecon\): the logs go right there, as recon_*.txt. 0.1.0 wrote to a path
-- relative to the game's start folder and made a subfolder, which silently failed on some PCs.
-- 0.1.3: where to write is picked once, from the first place that takes a file: next to this script, the UE4SS
-- Mods folder seen from the game's folder, then %TEMP%. UE4SS.log says which one ("writing to ...").
local function script_dir()
    local ok, info = pcall(function() return debug.getinfo(1, "S") end)
    local src = ok and info and info.source or ""
    return (src:gsub("^@", "")):match("^(.*[\\/])Scripts[\\/][^\\/]*$")
end
local candidates = {}
local sd = script_dir()
if sd then candidates[#candidates + 1] = sd end
candidates[#candidates + 1] = "Mods\\P3RAPRecon\\"
local tmp = os.getenv("TEMP") or os.getenv("TMP")
if tmp then candidates[#candidates + 1] = tmp .. "\\P3RAPRecon_" end
local DIR = nil
for _, c in ipairs(candidates) do
    local f = io.open(c .. "recon_marks.txt", "a")
    if f then f:close(); DIR = c; break end
end
DIR = DIR or ""

local function out(file, line)
    local f = io.open(DIR .. "recon_" .. file, "a")
    if f then f:write(os.date("%Y-%m-%d %H:%M:%S") .. "  " .. line .. "\n"); f:close() end
end
local function safe(fn, ...) local ok, r = pcall(fn, ...); if ok then return r end; return nil end

out("marks.txt", "P3RAPRecon " .. VERSION .. " loaded")
print("[P3RAPRecon] " .. VERSION .. " loaded, writing to " .. DIR .. "\n")

-- 1) the game-state library: names and parameters, once
local LIB_PATH = "/Script/xrd777.Default__GlobalWorkBpLib"
local CLASS_PATH = "/Script/xrd777.GlobalWorkBpLib"
local lib = nil
local function list_functions()
    local cls = StaticFindObject(CLASS_PATH)
    if not cls or not cls:IsValid() then out("functions.txt", "GlobalWorkBpLib not found yet"); return false end
    local n = 0
    cls:ForEachFunction(function(fn)
        local params = {}
        -- 0.1.4: 0.1.3 printed "()" for every function: the error was swallowed. Now it is written down.
        local ok, err = pcall(function() fn:ForEachProperty(function(p)
            local pn = p:GetFName():ToString()
            local pc = safe(function() return p:GetClass():GetFName():ToString() end) or "?"
            params[#params + 1] = pn .. ":" .. pc
        end) end)
        if not ok then params[#params + 1] = "ERR " .. tostring(err) end
        out("functions.txt", fn:GetFName():ToString() .. "(" .. table.concat(params, ", ") .. ")")
        n = n + 1
    end)
    out("functions.txt", "-- " .. n .. " functions")
    return true
end

-- 2) flags: id = section << 28 | bit; sections 0-5 (3072, 3072, 5120, 512, 512, 512 bits)
local SECTIONS = {{0, 3072}, {1, 3072}, {2, 5120}, {3, 512}, {4, 512}, {5, 512}}
local ids = {}
for _, s in ipairs(SECTIONS) do for b = 0, s[2] - 1 do ids[#ids + 1] = (s[1] << 28) | b end end
local state, first_pass, pos = {}, true, 1
-- 0.1.1 read 800 flags every 200 ms on the game thread and the game stuttered: now 40 every 100 ms (400 a second,
-- about 1 ms of work per tick), a full sweep in about 30 s. The F7 marks keep the order of events clear.
local CHUNK = 40

local function today() return "" end  -- GlobalWorkBpLib has no date function (0.1.3 functions.txt)

-- 0.1.3 recorded no flag change in 49 minutes: every read probably failed and was skipped in silence.
-- 0.1.5 writes what the call answers (or its error) and how the first sweep went.
-- 0.1.6: GWorkFlagChk(id) always failed, and GWorkFlagChk(0, bit) crashed reading address 0xa: the first parameter
-- is an object pointer, the usual WorldContextObject of a Blueprint library. So it is called with the player
-- controller first, once the game has one.
local ctx = nil
local function get_ctx()
    if ctx and safe(function() return ctx:IsValid() end) then return ctx end
    ctx = nil
    local pc = safe(function() return FindFirstOf("PlayerController") end)
    if pc and safe(function() return pc:IsValid() end) then ctx = pc end
    return ctx
end
-- 0.1.7: the signatures (recon_signatures.txt, from UE4SS's header dump) say
--   void GWorkFlagChkValue(int32 Index, EGWorkOnOffEnum& OnOff)   (GWorkFlagChk takes an FName, not a number)
-- UE4SS 3.0.1 fills an out parameter into the Lua table passed in its place, under the parameter's name.
local FORMS = {
    -- 0.1.8: EGWorkOnOffEnum is 0 = on, 1 = off: on the title screen (no save) 12788 of 12800 flags read 1,
    -- and loading a save turned 1870 of them to 0.
    {"GWorkFlagChkValue(id,out)", function(id) local t = {}; lib:GWorkFlagChkValue(id, t); return t.OnOff == 0 end},
}
local form, form_tried, errs = nil, false, {}
local stats = {on = 0, off = 0, other = 0, none = 0}
local function as_bool(v)
    if type(v) == "boolean" then return v end
    if type(v) == "number" then return v ~= 0 end
    if type(v) == "userdata" or type(v) == "table" then
        local g = safe(function() return v:get() end)
        if g ~= nil then return as_bool(g) end
    end
    return nil
end
local function pick_form()
    form_tried = true
    for _, f in ipairs(FORMS) do
        out("marks.txt", "trying " .. f[1])
        local hits, kinds = 0, {}
        for _, id in ipairs({0, 1, 2, 5, 100, (1 << 28) | 3, (2 << 28) | 7}) do
            local ok, r = pcall(f[2], id)
            if ok then
                kinds[#kinds + 1] = type(r) .. "=" .. tostring(r)
                if as_bool(r) ~= nil then hits = hits + 1 end
            elseif not kinds.err then
                kinds.err = true
                errs[#errs + 1] = f[1] .. ": " .. type(r) .. " " .. tostring(r)
            end
        end
        out("marks.txt", "try " .. f[1] .. " -> " .. hits .. "/7 " .. table.concat(kinds, " "))
        if hits > 0 and not form then form = f end
    end
    for i = 1, math.min(#errs, 8) do out("marks.txt", "error " .. errs[i]) end
    out("marks.txt", "flag reader: " .. (form and form[1] or "NONE WORKS"))
end

local function check_flag(id)
    if not form or not get_ctx() then return nil end
    local ok, r = pcall(form[2], id)
    if not ok then return nil end
    return as_bool(r)
end

-- 0.1.6: the parameter list can't be read from Lua here (ForEachProperty on a function fails), so UE4SS's own type
-- generator writes every class once (Mods\shared\types), and the GWork lines are copied into signatures.txt.
local function signatures()
    local marker = DIR .. "recon_signatures.txt"
    local f = io.open(marker, "r")
    if f then f:close(); return end
    local function grab(paths)
        local found = 0
        for _, path in ipairs(paths) do
            local h = io.open(path, "r")
            if h then
                local keep, n = false, 0
                for line in h:lines() do
                    if line:find("GlobalWorkBpLib", 1, true) then keep = true end
                    if keep or line:find("GWork", 1, true) or line:find("GlobalWork", 1, true) then
                        out("signatures.txt", path .. ": " .. line); n = n + 1
                    end
                    if keep and n > 300 then keep = false end
                end
                h:close()
                found = found + n
            end
        end
        return found
    end
    local found = 0
    -- UE4SS's Lua type files first (Mods\shared\types), then its C++ header dump (CXXHeaderDump)
    for _, gen in ipairs({
        {"GenerateLuaTypes", {"Mods\\shared\\types\\xrd777.lua", "Mods\\shared\\types\\Types.lua"}},
        {"GenerateSDK", {"CXXHeaderDump\\xrd777.hpp", "CXXHeaderDump\\xrd777_classes.hpp"}},
    }) do
        out("marks.txt", "running " .. gen[1] .. " (the game may freeze a few seconds)")
        local ok, err = pcall(function() _G[gen[1]]() end)
        if not ok then out("marks.txt", gen[1] .. " failed: " .. type(err) .. " " .. tostring(err)) end
        found = grab(gen[2])
        if found > 0 then break end
    end
    out("signatures.txt", "-- " .. found .. " lines")
    out("marks.txt", "signatures: " .. found .. " lines")
end

-- 0.1.9: Social Links aren't plain flags or counters: copy every class/function line from the header dump that
-- talks about links, ranks, the calendar, Tartarus floors or bosses into recon_classes.txt (once), to find their reader.
local WORDS = {"Commu", "Social", "Rank", "Calendar", "Cld", "Floor", "Tartarus", "Boss", "FullMoon", "Moon",
    "Persona", "Arcana", "Encount", "Dungeon"}
local function classes()
    local f = io.open(DIR .. "recon_classes.txt", "r")
    if f then f:close(); return end
    local h = io.open("CXXHeaderDump\\xrd777.hpp", "r")
    if not h then out("marks.txt", "no CXXHeaderDump\\xrd777.hpp for classes"); return end
    local cls, n = "", 0
    for line in h:lines() do
        local c = line:match("^class (%S+)")
        if c then cls = c end
        local hit = false
        for _, w in ipairs(WORDS) do if line:find(w, 1, true) then hit = true; break end end
        if hit and (c or line:find("%(")) then
            out("classes.txt", (c and "" or (cls .. " :: ")) .. line:gsub("^%s+", ""))
            n = n + 1
            if n > 4000 then break end
        end
    end
    h:close()
    out("classes.txt", "-- " .. n .. " lines")
    out("marks.txt", "classes: " .. n .. " lines")
end

local function sweep()
    if not lib then
        lib = StaticFindObject(LIB_PATH)
        if not lib or not lib:IsValid() then lib = nil; return end
        list_functions()
        safe(signatures)
        safe(classes)
    end
    if not get_ctx() then return end
    if not form_tried then out("marks.txt", "player controller: " .. tostring(safe(function() return ctx:GetFullName() end))); pick_form() end
    if not form then return end
    local last = math.min(pos + CHUNK - 1, #ids)
    for i = pos, last do
        local id = ids[i]
        local v = check_flag(id)
        if v == true then stats.on = stats.on + 1 elseif v == false then stats.off = stats.off + 1 else stats.none = stats.none + 1 end
        if v ~= nil then
            local old = state[id]
            if old ~= nil and old ~= v then
                out("flags.txt", string.format("0x%08X %s  %s", id, v and "ON " or "off", today()))
            end
            state[id] = v
        end
    end
    pos = last + 1
    if pos > #ids then
        pos = 1
        if first_pass then
            first_pass = false
            out("marks.txt", string.format("first sweep done: %d on, %d off, %d unreadable", stats.on, stats.off, stats.none))
            local list = {}
            for _, id in ipairs(ids) do if state[id] then list[#list + 1] = string.format("%08X", id) end end
            out("flags_on_at_start.txt", #list .. " flags on: " .. table.concat(list, " "))
        end
    end
end

-- 3) Tartarus: dump the dungeon controller's number properties when they change
local last_dump = ""
local actor, next_search = nil, 0
local function dungeon()
    -- FindFirstOf walks every object in the game: look again at most every 20 s, and keep the actor while valid
    if not actor or not safe(function() return actor:IsValid() end) then
        actor = nil
        if os.clock() < next_search then return end
        next_search = os.clock() + 20
        actor = safe(function() return FindFirstOf("FldDungeonControlActor") end)
        if not actor or not actor:IsValid() then actor = nil; return end
    end
    local a = actor
    local parts = {}
    safe(function() a:GetClass():ForEachProperty(function(p)
        local cls = p:GetClass():GetFName():ToString()
        if cls == "IntProperty" or cls == "ByteProperty" or cls == "BoolProperty" or cls == "Int16Property" then
            local name = p:GetFName():ToString()
            local v = safe(function() return a[name] end)
            parts[#parts + 1] = name .. "=" .. tostring(v)
        end
    end) end)
    local line = table.concat(parts, " ")
    if line ~= last_dump then last_dump = line; out("dungeon.txt", line) end
end

-- 0.1.4 also called GWorkFlagChkValue, GWorkFlagChk with two numbers, GWorkGetCounter(Value) and hooked 12 setters:
-- the game crashed (EXCEPTION_ACCESS_VIOLATION inside UE4SS). 0.1.5 only makes the call 0.1.3 made for 49 minutes
-- without trouble, and writes what it answers. The others come back one at a time once their parameters are known.

-- 5) counters (0.1.7): int32 GWorkGetCounterValue(int32 CntNo), 0..255 every 5 s, changes -> counters.txt
local counters, c_ok, c_tried, c_listed = {}, false, false, false
local function counters_tick()
    if not lib or not form then return end
    if not c_tried then
        c_tried = true
        local ok, r = pcall(function() return lib:GWorkGetCounterValue(1) end)
        out("marks.txt", "counter reader: " .. (ok and ("works, counter 1 = " .. tostring(r)) or ("error " .. type(r) .. " " .. tostring(r))))
        c_ok = ok and type(r) == "number"
        if not c_ok then return end
    end
    if not c_ok then return end
    for i = 0, 255 do
        local ok, r = pcall(function() return lib:GWorkGetCounterValue(i) end)
        if ok and type(r) == "number" then
            if counters[i] ~= nil and counters[i] ~= r then
                out("counters.txt", string.format("counter %d: %d -> %d", i, counters[i], r))
            elseif counters[i] == nil and r ~= 0 and not c_listed then
                out("counters_at_start.txt", string.format("counter %d = %d", i, r))
            end
            counters[i] = r
        end
    end
    c_listed = true
end

-- 6) story position (0.1.7): UGlobalWork (the game instance) GetSequenceParam(Type&, major&, Minor&, mKfEvent&),
-- every second, changes -> story.txt
local gw, s_tried, s_ok, last_story = nil, false, false, ""
local function story_tick()
    if not form then return end
    if not gw or not safe(function() return gw:IsValid() end) then
        gw = safe(function() return FindFirstOf("GlobalWork") end)
        if not gw or not safe(function() return gw:IsValid() end) then gw = nil; return end
    end
    local t = {}
    local ok, err = pcall(function() gw:GetSequenceParam(t, t, t, t) end)
    if not s_tried then
        s_tried = true
        s_ok = ok
        out("marks.txt", "story reader: " .. (ok and "works" or ("error " .. type(err) .. " " .. tostring(err))))
    end
    if not ok then return end
    local line = string.format("type=%s major=%s minor=%s kf=%s", tostring(t.Type), tostring(t.major), tostring(t.Minor), tostring(t.mKfEvent))
    if line ~= last_story then
        -- 0.1.8: leaving the title screen (major 101) = a save was loaded: start over quietly, so the flags and
        -- counters that a load sets don't bury the real changes (0.1.7 wrote 1870 lines at load)
        if last_story:find("major=101 ", 1, true) and t.major ~= 101 then
            state, counters, c_listed, first_pass, pos = {}, {}, false, true, 1
            stats = {on = 0, off = 0, other = 0, none = 0}
            out("marks.txt", "save loaded: reading everything again")
        end
        last_story = line; out("story.txt", line)
    end
end

-- 7) (0.2.0) the ranks themselves live in native data of UCommunityWork (no reflected getter in the header dump), so
-- watch the screens instead: a rank-up screen, the "+points" screen, a boss battle script. NotifyOnNewObject only
-- writes one line when such an object is made; nothing is read from it.
for _, w in ipairs({
    {"/Script/xrd777.UICmmRankUPAnimManager", "rank-up screen"},
    {"/Script/xrd777.UIRankUpDraw", "rank-up draw"},
    {"/Script/xrd777.UIGetCommunityPointDraw", "link points screen"},
    {"/Script/xrd777.FldBossBattleScript", "boss battle script"},
}) do
    local ok, err = pcall(function()
        NotifyOnNewObject(w[1], function()
            out("marks.txt", "SEEN " .. w[2] .. "  " .. last_story)
            out("flags.txt", "---- SEEN " .. w[2])
        end)
    end)
    if not ok then out("marks.txt", "watch " .. w[2] .. " failed: " .. type(err) .. " " .. tostring(err)) end
end

local mark = 0
RegisterKeyBind(Key.F7, function()
    mark = mark + 1
    out("marks.txt", "MARK " .. mark .. "  " .. today())
    out("flags.txt", "---- MARK " .. mark)
    out("counters.txt", "---- MARK " .. mark)
    out("story.txt", "---- MARK " .. mark .. "  " .. last_story)
    print("[P3RAPRecon] mark " .. mark .. "\n")
end)

LoopAsync(100, function() ExecuteInGameThread(function() safe(sweep) end); return false end)
LoopAsync(5000, function() ExecuteInGameThread(function() safe(dungeon); safe(counters_tick) end); return false end)
LoopAsync(1000, function() ExecuteInGameThread(function() if s_ok or not s_tried then safe(story_tick) end end); return false end)
