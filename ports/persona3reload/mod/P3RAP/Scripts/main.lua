-- P3RAP: the game side of Persona 3 Reload for Archipelago (My Ready AP).
-- It talks to the "Persona 3 Reload Client" (inside the p3r apworld) through small text files next to this mod:
--   ap_state.txt    written every second: is a save loaded, highest Tartarus floor, money, story position, moon...
--   ap_events.txt   appended: "gameover <time>" (for Death Link), "boss <time>"
--   ap_inbox.txt    written by the client: "seed <seed>" then "<n> <action> <value> <item name>" for every item
--   ap_applied.txt  written here: "<seed> <n>" = items 1..n of that seed were already given in this game
--   ap_log.txt      what happened (connection-free: the client does the network)
--   ap_traps.txt    traps waiting for a battle / Tartarus, and a teammate a trap took out (survives a restart)
--   ap_test.txt     optional, for testing: "<action> <value>" lines are done as if an item asked for them, then
--                   the file is deleted (e.g. "status 4" = Fear at the next battle)
-- Only the calls the recorder (P3RAPRecon) proved on a real PC are used: GlobalWorkBpLib on its default object,
-- GWorkGetCounterValue (counter 213 = highest floor), GetSequenceParam (story position), money functions.
local VERSION = "0.2.0"
local BRIDGE = 1  -- bump when the file format changes; the client checks it

local function script_dir()
    local ok, info = pcall(function() return debug.getinfo(1, "S") end)
    local src = ok and info and info.source or ""
    return (src:gsub("^@", "")):match("^(.*[\\/])Scripts[\\/][^\\/]*$")
end
local DIR = nil
for _, c in ipairs({script_dir() or "", "Mods\\P3RAP\\"}) do
    local f = c ~= "" and io.open(c .. "ap_log.txt", "a")
    if f then f:close(); DIR = c; break end
end
DIR = DIR or ""

local function stamp() return os.date("%Y-%m-%d %H:%M:%S") end
local function log(line)
    local f = io.open(DIR .. "ap_log.txt", "a")
    if f then f:write(stamp() .. "  " .. line .. "\n"); f:close() end
    print("[P3RAP] " .. line .. "\n")
end
local function append(file, line)
    local f = io.open(DIR .. file, "a")
    if f then f:write(line .. "\n"); f:close() end
end
local function write_all(file, text)
    local f = io.open(DIR .. file, "w")
    if f then f:write(text); f:close(); return true end
    return false
end
local function safe(fn, ...) local ok, r = pcall(fn, ...); if ok then return r end; return nil end
local function valid(o) return o ~= nil and safe(function() return o:IsValid() end) == true end

log("P3RAP " .. VERSION .. " loaded, files in " .. DIR)

-- the game-state library and the game instance
local lib, cld, gw = nil, nil, nil
local function find()
    if not valid(lib) then lib = safe(function() return StaticFindObject("/Script/xrd777.Default__GlobalWorkBpLib") end) end
    if not valid(cld) then cld = safe(function() return StaticFindObject("/Script/xrd777.Default__CldBpFuncLib") end) end
    if not valid(gw) then gw = safe(function() return FindFirstOf("GlobalWork") end) end
    return valid(lib) and valid(gw)
end

-- the story position: major 101 = title screen, 201 = town/school, 299 = Tartarus (minor = 224 + floor)
local function story()
    local t = {}
    local ok = pcall(function() gw:GetSequenceParam(t, t, t, t) end)
    if not ok then return nil end
    return tonumber(t.major), tonumber(t.Minor)
end

local function num(fn) local v = safe(fn); if type(v) == "number" then return v end; return nil end

-- battle: UBtlCoreComponent.PlayerList holds the party's battle actors; HP/SP/ailments go through
-- UBtlDataBaseComponent (names from UE4SS's CXXHeaderDump of P3R)
local function battle()
    local core = safe(function() return FindFirstOf("BtlCoreComponent") end)
    if not valid(core) then return nil end
    local players = {}
    safe(function()
        core.PlayerList:ForEach(function(_, e) local a = e:get(); if valid(a) then players[#players + 1] = a end end)
    end)
    if #players == 0 then return nil end
    local db = safe(function() return FindFirstOf("BtlDataBaseComponent") end)
    if not valid(db) then return nil end
    return core, db, players
end

-- traps that wait: {action, value} until the next battle (status/hpdrain/spdrain) or Tartarus (partyout)
local pending, out_pcid, out_until = {}, nil, 0
local function save_traps()
    local lines = {}
    for _, t in ipairs(pending) do lines[#lines + 1] = "pending " .. t[1] .. " " .. t[2] end
    if out_pcid then lines[#lines + 1] = "out " .. out_pcid .. " " .. out_until end
    write_all("ap_traps.txt", table.concat(lines, "\n") .. "\n")
end
do
    local f = io.open(DIR .. "ap_traps.txt", "r")
    if f then
        for line in f:lines() do
            local a, v = line:match("^pending%s+(%S+)%s+(%-?%d+)")
            if a then pending[#pending + 1] = {a, tonumber(v)} end
            local p, u = line:match("^out%s+(%d+)%s+(%d+)")
            if p then out_pcid, out_until = tonumber(p), tonumber(u) end
        end
        f:close()
    end
end

local BATTLE_TRAPS = {
    status = function(db, players, v)
        local got = 0
        for _, a in ipairs(players) do
            if (num(function() return db:GetUnitHP(a) end) or 0) > 0 then
                db:SetBadStatus(a, v)
                if safe(function() return db:GetBadStatus(a, v) end) then got = got + 1 end
            end
        end
        return "ailment " .. v .. " on " .. got .. "/" .. #players
    end,
    hpdrain = function(db, players, v)
        for _, a in ipairs(players) do
            local hp, max = num(function() return db:GetUnitHP(a) end), num(function() return db:GetUnitMaxHP(a) end)
            if hp and max and hp > 0 then db:SetUnitHP(a, math.max(1, hp - math.floor(max * v / 100))) end
        end
        return "hp -" .. v .. "% of max"
    end,
    spdrain = function(db, players, v)
        for _, a in ipairs(players) do
            local sp = num(function() return db:GetUnitSP(a) end)
            if sp then db:SetUnitSP(a, sp - math.floor(sp * v / 100)) end
        end
        return "sp -" .. v .. "%"
    end,
}

-- items: what each action does in the game
local ACTIONS = {
    money = function(v) lib:GWorkAddMoney(v) end,
    heal = function() lib:GWorkFullRecoveryAllPartyMember() end,
    yenloss = function(v)
        local m = num(function() return lib:GWorkGetMoney() end) or 0
        lib:GWorkSetMoney(math.max(0, m - math.floor(m * v / 100)))
    end,
}
for a in pairs(BATTLE_TRAPS) do ACTIONS[a] = function(v) pending[#pending + 1] = {a, v}; save_traps() end end
ACTIONS.partyout = function(v) pending[#pending + 1] = {"partyout", v}; save_traps() end

-- in battle: the waiting battle traps, once the battle has run 3 seconds (the party is set up by then)
local battle_seen, battle_key = 0, nil
local function battle_traps()
    local core, db, players = battle()
    if not core then battle_key = nil; return false end
    local key = tostring(safe(function() return core:GetAddress() end))
    if key ~= battle_key then battle_key, battle_seen = key, os.time() end
    if os.time() - battle_seen < 3 then return true end
    local keep, changed = {}, false
    for _, t in ipairs(pending) do
        local fn = BATTLE_TRAPS[t[1]]
        if fn then
            local ok, r = pcall(fn, db, players, t[2])
            log("trap " .. t[1] .. " " .. t[2] .. ": " .. (ok and tostring(r) or ("FAILED " .. tostring(r))))
            changed = true
        else
            keep[#keep + 1] = t
        end
    end
    if changed then pending = keep; save_traps() end
    return true
end

-- Missing Member: in Tartarus and out of battle, a random teammate leaves; back after the minutes run out, when
-- you leave Tartarus, or at the next save load
local function party_traps(major, in_battle)
    if in_battle then return end
    if out_pcid and (os.time() >= out_until or major ~= 299) then
        local ok, err = pcall(function() lib:GWorkSetPartyIN(out_pcid) end)
        log("trap partyout: member " .. out_pcid .. " back " .. (ok and "" or ("FAILED " .. tostring(err))))
        out_pcid = nil; save_traps()
    end
    if major ~= 299 or out_pcid then return end
    for i, t in ipairs(pending) do
        if t[1] == "partyout" then
            local ids = {}
            for idx = 1, 3 do
                local id = num(function() return lib:GWorkGetPartyID(idx) end)
                if id and id > 1 then ids[#ids + 1] = id end
            end
            table.remove(pending, i)
            if #ids > 0 then
                local id = ids[math.random(#ids)]
                local ok, err = pcall(function() lib:GWorkSetPartyOUT(id) end)
                log("trap partyout: member " .. id .. " out for " .. t[2] .. " min " .. (ok and "" or ("FAILED " .. tostring(err))))
                if ok then out_pcid, out_until = id, os.time() + 60 * t[2] end
            else
                log("trap partyout: nobody to take out")
            end
            save_traps()
            return
        end
    end
end

-- ap_test.txt: test a trap without a seed
local function test_file()
    local f = io.open(DIR .. "ap_test.txt", "r")
    if not f then return end
    for line in f:lines() do
        local a, v = line:match("^(%S+)%s+(%-?%d+)")
        if a and ACTIONS[a] then
            local ok, err = pcall(ACTIONS[a], tonumber(v))
            log("test " .. a .. " " .. v .. (ok and "" or (" FAILED " .. tostring(err))))
        end
    end
    f:close()
    os.remove(DIR .. "ap_test.txt")
end

local applied_seed, applied_n = nil, 0
do
    local f = io.open(DIR .. "ap_applied.txt", "r")
    if f then
        local s, n = (f:read("l") or ""):match("^(%S+)%s+(%d+)")
        f:close()
        if s then applied_seed, applied_n = s, tonumber(n) end
    end
end

local function inbox()
    local f = io.open(DIR .. "ap_inbox.txt", "r")
    if not f then return end
    local seed = (f:read("l") or ""):match("^seed%s+(%S+)")
    if not seed then f:close(); return end
    if seed ~= applied_seed then
        log("new seed " .. seed .. ": items start from the first one")
        applied_seed, applied_n = seed, 0
        pending = {}; save_traps()
    end
    local done = applied_n
    for line in f:lines() do
        local n, action, value, name = line:match("^(%d+)%s+(%S+)%s+(%-?%d+)%s*(.*)$")
        n = tonumber(n)
        if n and n == done + 1 then
            local fn = ACTIONS[action]
            if fn then
                local ok, err = pcall(fn, tonumber(value))
                log("item " .. n .. " " .. name .. ": " .. (ok and action or ("FAILED " .. tostring(err))))
            else
                log("item " .. n .. " " .. name .. " (kept by the client)")
            end
            done = n
        end
    end
    f:close()
    if done ~= applied_n then
        applied_n = done
        write_all("ap_applied.txt", applied_seed .. " " .. applied_n .. "\n")
    end
end

local last_major, best_floor = nil, 0
local function tick()
    if not find() then
        write_all("ap_state.txt", "bridge=" .. BRIDGE .. "\nversion=" .. VERSION .. "\nloaded=0\ntime=" .. os.time() .. "\nend=1\n")
        return
    end
    local major, minor = story()
    local loaded = major ~= nil and major ~= 101 and major ~= 0
    if last_major == 101 and loaded then
        best_floor = 0; log("save loaded")
        if out_pcid then out_until = 0 end  -- a teammate taken out before a reload comes back now
    end
    last_major = major
    local lines = {"bridge=" .. BRIDGE, "version=" .. VERSION, "loaded=" .. (loaded and 1 or 0), "time=" .. os.time(),
        "major=" .. tostring(major), "minor=" .. tostring(minor)}
    if loaded then
        local floor = num(function() return lib:GWorkGetCounterValue(213) end)
        if floor and floor > best_floor then best_floor = floor end
        lines[#lines + 1] = "floor=" .. tostring(floor or -1)
        lines[#lines + 1] = "money=" .. tostring(num(function() return lib:GWorkGetMoney() end) or -1)
        if valid(cld) then  -- for the Full Moon checks of a later version: written now, read by nobody yet
            lines[#lines + 1] = "moon=" .. tostring(num(function() return cld:GetNowMoonAge() end) or -1)
            lines[#lines + 1] = "timezone=" .. tostring(num(function() return cld:GetNowTimeZone() end) or -1)
            lines[#lines + 1] = "season=" .. tostring(num(function() return cld:GetNowSeason() end) or -1)
        end
        safe(inbox)
        safe(test_file)
        local in_battle = safe(battle_traps)
        local ok, err = pcall(party_traps, major, in_battle)
        if not ok then log("party trap error " .. tostring(err)) end
        lines[#lines + 1] = "battle=" .. (in_battle and 1 or 0)
        lines[#lines + 1] = "pending_traps=" .. #pending
    end
    lines[#lines + 1] = "end=1"
    write_all("ap_state.txt", table.concat(lines, "\n") .. "\n")
end

-- Death Link: the game-over screen. Bosses: noted for later versions.
for _, w in ipairs({{"/Script/xrd777.UIGameOverPoem", "gameover"}, {"/Script/xrd777.FldBossBattleScript", "boss"}}) do
    local ok, err = pcall(function()
        NotifyOnNewObject(w[1], function()
            append("ap_events.txt", w[2] .. " " .. os.time())
            log("seen " .. w[2])
        end)
    end)
    if not ok then log("can't watch " .. w[2] .. ": " .. tostring(err)) end
end

LoopAsync(1000, function() ExecuteInGameThread(function() local ok, err = pcall(tick); if not ok then log("tick error " .. tostring(err)) end end); return false end)
