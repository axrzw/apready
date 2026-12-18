-- CI: the traps (0.2.0) with UE4SS and the battle faked: lua5.4 ports/persona3reload/mod/test_traps.lua <copy of P3RAP>
-- fake UE4SS + P3R for P3RAP main.lua
local DIR = arg[1] .. "/"
local clock = 1000
os.time = function() return clock end
local function obj(t) t.IsValid = function() return true end; return t end
local money, party, partyin = 100000, {1, 2, 3, 4}, {}
local lib = obj{GWorkGetMoney=function() return money end, GWorkSetMoney=function(_, v) money = v end,
  GWorkAddMoney=function(_, v) money = money + v end, GWorkFullRecoveryAllPartyMember=function() end,
  GWorkGetCounterValue=function() return 30 end, GWorkGetPartyID=function(_, i) return party[i + 1] or 0 end,
  GWorkSetPartyOUT=function(_, id) for i, p in ipairs(party) do if p == id then table.remove(party, i) end end end,
  GWorkSetPartyIN=function(_, id) party[#party + 1] = id end}
local major = 299
local gw = obj{GetSequenceParam=function(_, t) t.major = major; t.Minor = 254 end}
local actors = {}
for i = 1, 4 do actors[i] = obj{name="pc" .. i, hp=100, max=200, sp=80, st={}} end
actors[3].hp = 0  -- knocked out: no ailment
local in_battle, addr = false, 1
local core = obj{GetAddress=function() return addr end,
  PlayerList={ForEach=function(_, fn) for i, a in ipairs(actors) do fn(i, {get=function() return a end}) end end}}
local db = obj{GetUnitHP=function(_, a) return a.hp end, GetUnitMaxHP=function(_, a) return a.max end,
  SetUnitHP=function(_, a, v) a.hp = v end, GetUnitSP=function(_, a) return a.sp end, SetUnitSP=function(_, a, v) a.sp = v end,
  SetBadStatus=function(_, a, t) a.st[t] = true end, GetBadStatus=function(_, a, t) return a.st[t] == true end}
StaticFindObject = function(p) if p:find("GlobalWork") then return lib end; return nil end
FindFirstOf = function(c)
  if c == "GlobalWork" then return gw end
  if c == "BtlCoreComponent" then return in_battle and core or nil end
  if c == "BtlDataBaseComponent" then return in_battle and db or nil end
end
local loop; LoopAsync = function(_, f) loop = f end
ExecuteInGameThread = function(f) f() end
NotifyOnNewObject = function() end
print = function() end
debug.getinfo = function() return {source="@" .. DIR .. "Scripts/main.lua"} end
dofile(DIR .. "Scripts/main.lua")
local function tick(n) for _ = 1, (n or 1) do loop(); clock = clock + 1 end end
local function w(f, t) local h = io.open(DIR .. f, "w"); h:write(t); h:close() end
local failed = 0
local function check(c, m) if not c then failed = failed + 1 end; io.write((c and "ok   " or "FAIL ") .. m .. "\n") end
w("ap_inbox.txt", "seed S1\n1 yenloss 25 Heavy Yen Loss Trap\n2 status 4 Fear Trap\n3 hpdrain 40 HP Drain Trap\n4 spdrain 50 SP Drain Trap\n5 partyout 5 Missing Member Trap\n6 status 8 Poison Trap\n")
tick()
check(money == 75000, "heavy yen loss: 100000 -> " .. money)
check(#party == 3, "missing member applied in Tartarus out of battle, party size " .. #party)
tick(2); check(actors[1].st[4] == nil, "fear waits for a battle")
in_battle = true; tick(1); check(actors[1].st[4] == nil, "not in the first 3 s of a battle")
tick(3)
check(actors[1].st[4] and actors[2].st[4] and actors[4].st[4] and not actors[3].st[4], "fear on the 3 standing, not the KO one")
check(actors[1].st[8] == true, "poison too")
check(actors[1].hp == 20 and actors[2].hp == 20 and actors[3].hp == 0, "hp drain 40% of max: 100 -> " .. actors[1].hp)
check(actors[1].sp == 40, "sp halved: " .. actors[1].sp)
actors[1].hp = 50; tick(5); check(actors[1].hp == 50, "applied once only")
in_battle = false; tick(1)
check(#party == 3, "member still out before 5 min")
clock = clock + 300; tick(1)
check(#party == 4, "member back after 5 min")
w("ap_test.txt", "status 3\n"); tick(1)
check(io.open(DIR .. "ap_test.txt") == nil, "ap_test.txt consumed")
in_battle, addr = true, 2; tick(4); check(actors[2].st[3] == true, "test file: panic at next battle")
in_battle = false; w("ap_inbox.txt", "seed S1\n1 yenloss 25 a\n2 status 4 b\n3 hpdrain 40 c\n4 spdrain 50 d\n5 partyout 5 e\n6 status 8 f\n7 partyout 5 Missing Member Trap\n")
major = 201; tick(2); check(#party == 4, "missing member waits outside Tartarus")
major = 299; tick(1); check(#party == 3, "then happens in Tartarus")
major = 201; tick(1); check(#party == 4, "back when leaving Tartarus")
local st = io.open(DIR .. "ap_state.txt"):read("a"); check(st:find("pending_traps=0") ~= nil, "state shows no pending traps")
os.exit(failed == 0 and 0 or 1)
