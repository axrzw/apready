-- CI: runs mod/P3RAP/Scripts/main.lua with UE4SS faked (lua5.4 ports/persona3reload/mod/test_mod.lua <copy dir>).
local dir = arg[1]
local money, floor, major, healed = 1000, 14, 101, 0
local lib = {IsValid=function() return true end,
  GWorkGetCounterValue=function(self, i) return i == 213 and floor or 0 end,
  GWorkGetMoney=function() return money end,
  GWorkAddMoney=function(self, v) money = money + v; return money end,
  GWorkSetMoney=function(self, v) money = v end,
  GWorkFullRecoveryAllPartyMember=function() healed = healed + 1 end}
local cld = {IsValid=function() return true end, GetNowMoonAge=function() return 15 end,
  GetNowTimeZone=function() return 7 end, GetNowSeason=function() return 1 end}
StaticFindObject = function(p) if p:match("GlobalWork") then return lib else return cld end end
local gw = {IsValid=function() return true end,
  GetSequenceParam=function(self, a, b, c, d) a.Type = 1; b.major = major; c.Minor = 239; d.mKfEvent = 0 end}
FindFirstOf = function(n) if n == "GlobalWork" then return gw end end
local watch = {}
NotifyOnNewObject = function(c, f) watch[c] = f end
local loops = {}
LoopAsync = function(ms, f) loops[#loops + 1] = f end
ExecuteInGameThread = function(f) f() end
debug.getinfo = function() return {source = "@" .. dir .. "/Scripts/main.lua"} end
local f = io.open(dir .. "/ap_inbox.txt", "w")
f:write("seed S1\n1 money 5000 Yen x5000\n2 keep 0 Tartarus Pass: Arqa\n3 yenloss 10 Yen Loss Trap\n4 heal 0 SP Bundle\n")
f:close()
dofile(dir .. "/Scripts/main.lua")
loops[1](); assert(money == 1000, "gave items on the title screen")
major = 201; loops[1]()
assert(money == 5400 and healed == 1, "items: money " .. money .. " healed " .. healed)
loops[1](); assert(money == 5400, "gave an item twice")
local st = io.open(dir .. "/ap_state.txt"):read("a")
assert(st:find("floor=14", 1, true) and st:find("end=1", 1, true), st)
assert(io.open(dir .. "/ap_applied.txt"):read("a") == "S1 4\n")
watch["/Script/xrd777.UIGameOverPoem"]()
assert(io.open(dir .. "/ap_events.txt"):read("a"):match("^gameover %d+\n$"))
print("mod test OK")
