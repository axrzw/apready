-- P3RAPRecon: finds what Persona 3 Reload changes when you play, for the Archipelago mod (My Ready AP).
-- It never changes the game. Everything goes next to this mod: Mods\P3RAPRecon\recon_*.txt
--   functions.txt  every function of the game's GlobalWorkBpLib (the game-state library) with its parameters
--   flags.txt      every story/progress flag that turns on or off, with the time and the in-game date
--   dungeon.txt    what the Tartarus controller holds (floor numbers), each time it changes
--   counters.txt   game counters (0..255) that change; hooks.txt  flags/counters set by game scripts
--   marks.txt      F7 = "I just did something" (beat a boss, reached a floor, ranked up a link): a numbered mark
-- Send the recon_*.txt files back. UE4SS.log (in Win64) says where they are written.
local VERSION = "0.1.4"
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
-- 0.1.4 tries several ways to ask, keeps the first that answers, and writes how the first sweep went.
local FORMS = {
    {"GWorkFlagChk(id)", function(id) return lib:GWorkFlagChk(id) end},
    {"GWorkFlagChkValue(id)", function(id) return lib:GWorkFlagChkValue(id) end},
    {"GWorkFlagChk(sec,bit)", function(id) return lib:GWorkFlagChk(id >> 28, id & 0xFFFFFFF) end},
    {"GWorkFlagChkValue(sec,bit)", function(id) return lib:GWorkFlagChkValue(id >> 28, id & 0xFFFFFFF) end},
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
        local hits, kinds = 0, {}
        for _, id in ipairs({0, 1, 2, 5, 100, (1 << 28) | 3, (2 << 28) | 7}) do
            local ok, r = pcall(f[2], id)
            if ok then
                kinds[#kinds + 1] = type(r) .. "=" .. tostring(r)
                if as_bool(r) ~= nil then hits = hits + 1 end
            elseif not kinds.err then
                kinds.err = true
                errs[#errs + 1] = f[1] .. ": " .. tostring(r)
            end
        end
        out("marks.txt", "try " .. f[1] .. " -> " .. hits .. "/7 " .. table.concat(kinds, " "))
        if hits > 0 and not form then form = f end
    end
    for i = 1, math.min(#errs, 8) do out("marks.txt", "error " .. errs[i]) end
    out("marks.txt", "flag reader: " .. (form and form[1] or "NONE WORKS"))
end

local function check_flag(id)
    if not form then return nil end
    local ok, r = pcall(form[2], id)
    if not ok then return nil end
    return as_bool(r)
end

local function sweep()
    if not lib then
        lib = StaticFindObject(LIB_PATH)
        if not lib or not lib:IsValid() then lib = nil; return end
        list_functions()
    end
    if not form_tried then pick_form() end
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

-- 4) counters (0.1.4): GWorkGetCounter(i) for i 0..255, every 5 s, changes go to counters.txt
local counters, c_form, c_tried = {}, nil, false
local function counters_tick()
    if not lib then return end
    if not c_tried then
        c_tried = true
        for _, f in ipairs({
            {"GWorkGetCounter", function(i) return lib:GWorkGetCounter(i) end},
            {"GWorkGetCounterValue", function(i) return lib:GWorkGetCounterValue(i) end},
        }) do
            local ok, r = pcall(f[2], 1)
            out("marks.txt", "try " .. f[1] .. "(1) -> " .. (ok and (type(r) .. "=" .. tostring(r)) or ("error " .. tostring(r))))
            if ok and not c_form and (type(r) == "number" or (type(r) == "userdata" and safe(function() return r:get() end))) then c_form = f end
        end
        out("marks.txt", "counter reader: " .. (c_form and c_form[1] or "NONE WORKS"))
    end
    if not c_form then return end
    for i = 0, 255 do
        local ok, r = pcall(c_form[2], i)
        if ok then
            if type(r) ~= "number" then r = safe(function() return r:get() end) end
            if r ~= nil and counters[i] ~= nil and counters[i] ~= r then
                out("counters.txt", string.format("counter %d: %s -> %s", i, tostring(counters[i]), tostring(r)))
            end
            if r ~= nil then counters[i] = r end
        end
    end
end

-- 5) hooks (0.1.4): when a game script sets a flag or counter through the library, write it down with its numbers
local function arg(v) local g = safe(function() return v:get() end); if g == nil then g = v end; return tostring(g) end
for _, name in ipairs({"GWorkFlagOn", "GWorkFlagOff", "GWorkFlagSet", "GWorkFlagOnValue", "GWorkFlagOffValue",
        "GWorkFlagSetValue", "GWorkSetCounter", "GWorkSetCounterValue", "GWorkIncCounter", "GWorkIncCounterValue",
        "GWorkAddMoney", "GWorkSetPartyIN"}) do
    local ok, err = pcall(function()
        RegisterHook(CLASS_PATH .. ":" .. name, function(self, a, b, c)
            out("hooks.txt", name .. "(" .. arg(a) .. (b and (", " .. arg(b)) or "") .. (c and (", " .. arg(c)) or "") .. ")")
        end)
    end)
    if not ok then out("marks.txt", "hook " .. name .. " failed: " .. tostring(err)) end
end

local mark = 0
RegisterKeyBind(Key.F7, function()
    mark = mark + 1
    out("marks.txt", "MARK " .. mark .. "  " .. today())
    out("flags.txt", "---- MARK " .. mark)
    print("[P3RAPRecon] mark " .. mark .. "\n")
end)

LoopAsync(100, function() ExecuteInGameThread(function() safe(sweep) end); return false end)
LoopAsync(5000, function() ExecuteInGameThread(function() safe(dungeon); safe(counters_tick) end); return false end)
