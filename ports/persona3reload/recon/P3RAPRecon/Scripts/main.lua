-- P3RAPRecon: finds what Persona 3 Reload changes when you play, for the Archipelago mod (My Ready AP).
-- It never changes the game. Everything goes to Mods\P3RAPRecon\recon\:
--   functions.txt  every function of the game's GlobalWorkBpLib (the game-state library) with its parameters
--   flags.txt      every story/progress flag that turns on or off, with the time and the in-game date
--   dungeon.txt    what the Tartarus controller holds (floor numbers), each time it changes
--   marks.txt      F7 = "I just did something" (beat a boss, reached a floor, ranked up a link): a numbered mark
-- Send the whole recon folder back.
local VERSION = "0.1.0"
local DIR = "Mods\\P3RAPRecon\\recon\\"
os.execute('mkdir "' .. DIR .. '" 2>nul')

local function out(file, line)
    local f = io.open(DIR .. file, "a")
    if f then f:write(os.date("%Y-%m-%d %H:%M:%S") .. "  " .. line .. "\n"); f:close() end
end
local function safe(fn, ...) local ok, r = pcall(fn, ...); if ok then return r end; return nil end

out("marks.txt", "P3RAPRecon " .. VERSION .. " loaded")
print("[P3RAPRecon] " .. VERSION .. " loaded\n")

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
        safe(function() fn:ForEachProperty(function(p)
            params[#params + 1] = p:GetFName():ToString() .. ":" .. p:GetClass():GetFName():ToString()
        end) end)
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
local CHUNK = 800  -- flags read per tick (every 200 ms): a full sweep in about 3 s

local function today()
    local d = safe(function() return lib:GWorkGetDay() end) or safe(function() return lib:GWorkGetDate() end)
    return d and ("day " .. tostring(d)) or ""
end

local function check_flag(id)
    return safe(function() return lib:GWorkFlagChk(id) end)
end

local function sweep()
    if not lib then
        lib = StaticFindObject(LIB_PATH)
        if not lib or not lib:IsValid() then lib = nil; return end
        list_functions()
    end
    local last = math.min(pos + CHUNK - 1, #ids)
    for i = pos, last do
        local id = ids[i]
        local v = check_flag(id)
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
        if first_pass then first_pass = false; out("marks.txt", "first sweep done: watching flags") end
    end
end

-- 3) Tartarus: dump the dungeon controller's number properties when they change
local last_dump = ""
local function dungeon()
    local a = safe(function() return FindFirstOf("FldDungeonControlActor") end)
    if not a or not a:IsValid() then return end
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

local mark = 0
RegisterKeyBind(Key.F7, function()
    mark = mark + 1
    out("marks.txt", "MARK " .. mark .. "  " .. today())
    out("flags.txt", "---- MARK " .. mark)
    print("[P3RAPRecon] mark " .. mark .. "\n")
end)

LoopAsync(200, function() ExecuteInGameThread(function() safe(sweep) end); return false end)
LoopAsync(3000, function() ExecuteInGameThread(function() safe(dungeon) end); return false end)
