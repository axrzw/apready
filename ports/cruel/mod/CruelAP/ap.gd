extends Node
# CRUEL Archipelago mod (My Ready AP): an Archipelago client inside the game + what it does to the game.
# Hooks come from the recon (ports/cruel/design.md): only names of the game's own nodes and properties are used,
# read and written from outside; no game file is changed. Connection: CruelAP/connection.json (My Ready AP writes it).
# Everything about the seed (locations, items) comes from slot_data, so this file has no ids.

const VERSION := "0.2.1"
const GAME := "CRUEL"
const OPEN_FLOORS := 3
const LAST_FLOOR := 10
const NOT_RUN := ["", "res://scenes/GameLoad.tscn", "res://scenes/warning_screen.tscn",
	"res://scenes/main_menu.tscn", "res://scenes/entry-floor.tscn"]
const FINAL_KEYS := ["CREDITS", "FINAL_SHOWDOWN", "SAVED_DOG", "FINAL_PERFECT", "FINAL_MELEE"]
const FINAL_WORDS := ["credit", "final", "saved", "showdown"]
const STAT_PROPS := {"kills": "enemiesKilled", "headshots": "headshots", "windows": "windowKills",
	"gamble": "times_won_gamble"}

var dir := ""
var conn := {}
var ws: WebSocketPeer
var urls: Array = []
var url_i := 0
var state := "off"          # off | connecting | open | connected | refused
var retry_at := 0.0
var now := 0.0

var seed_name := ""
var slot := -1
var team := 0
var my_name := ""
var players := {}           # slot -> alias
var slot_game := {}         # slot -> game
var names := {}             # game -> {"items": {id: name}, "locations": {id: name}}
var slot_data := {}
var locs: Array = []        # [id, kind, n]
var item_kind := {}         # id -> kind
var death_link := false
var dl_mode := "gentle"
var checked := {}           # id -> true (sent or known by the server)
var all_items: Array = []   # every item received, in order
var keys := 0
var start_cans := 0

var save := {"applied": 0, "checked": [], "cum": {}, "best": {}, "pending": {}}
var pre_cum := {}           # stats counted before the room told us the seed
var last := {}              # stat -> last raw value (null = not read yet)
var scene := ""
var run_started := false
var run_check_at := 0.0
var perk_base := -1
var dl_cooldown := 0.0
var killing_until := 0.0
var player_ref: WeakRef
var was_dead := false
var goal_sent := false
var save_dirty := false
var _moved_old := ""
var save_at := 0.0

var layer: CanvasLayer
var log_label: Label
var panel: Label
var lines: Array = []       # [text, time]
var locked_note := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	dir = OS.get_executable_path().get_base_dir().path_join("CruelAP")
	_make_ui()
	_say("CruelAP %s" % VERSION)
	_read_connection()


# ---------------------------------------------------------------- connection
func _read_connection() -> void:
	var path := dir.path_join("connection.json")
	if not FileAccess.file_exists(path):
		_say("Archipelago: no CruelAP/connection.json (press Play in My Ready AP)")
		state = "off"
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(data) != TYPE_DICTIONARY or str(data.get("address", "")) == "" or str(data.get("slot", "")) == "":
		_say("Archipelago: connection.json is incomplete")
		state = "off"
		return
	conn = data
	my_name = str(conn.get("slot"))
	var a := str(conn.get("address")).strip_edges()
	if a.begins_with("ws://") or a.begins_with("wss://"):
		urls = [a]
	elif a.begins_with("localhost") or a.begins_with("127.0.0.1"):
		urls = ["ws://" + a, "wss://" + a]
	else:
		urls = ["wss://" + a, "ws://" + a]
	url_i = 0
	_open()


func _open() -> void:
	ws = WebSocketPeer.new()
	ws.inbound_buffer_size = 1 << 24
	ws.outbound_buffer_size = 1 << 20
	ws.max_queued_packets = 4096
	var url: String = urls[url_i % urls.size()]
	var err
	if url.begins_with("wss://"):
		err = ws.connect_to_url(url, TLSOptions.client())
	else:
		err = ws.connect_to_url(url)
	state = "connecting" if err == OK else "off"
	retry_at = now + 12.0
	if err != OK:
		_lost()


func _lost() -> void:
	if state == "connected":
		_say("Archipelago: connection lost, trying again...")
	state = "off"
	url_i += 1
	retry_at = now + (2.0 if url_i % urls.size() != 0 else 6.0)


func _send(msgs: Array) -> void:
	if ws and ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		ws.send_text(JSON.stringify(msgs))


func _poll() -> void:
	if conn.is_empty():
		return
	if ws == null or state == "off" or state == "refused":
		if now >= retry_at:
			if ws:
				ws.close()
			_open()
		return
	ws.poll()
	var st := ws.get_ready_state()
	if st == WebSocketPeer.STATE_CLOSED:
		_lost()
		return
	if st == WebSocketPeer.STATE_CONNECTING and now > retry_at:
		ws.close()
		_lost()
		return
	if st != WebSocketPeer.STATE_OPEN:
		return
	if state == "connecting":
		state = "open"
	while ws.get_available_packet_count() > 0:
		var data = JSON.parse_string(ws.get_packet().get_string_from_utf8())
		if typeof(data) != TYPE_ARRAY:
			continue
		for m in data:
			if typeof(m) == TYPE_DICTIONARY:
				_on_msg(m)


func _on_msg(m: Dictionary) -> void:
	match str(m.get("cmd", "")):
		"RoomInfo":
			seed_name = str(m.get("seed_name", ""))
			_send([{"cmd": "Connect", "game": GAME, "name": my_name, "password": str(conn.get("password", "")),
				"uuid": "cruelap-" + my_name, "version": {"major": 0, "minor": 6, "build": 4, "class": "Version"},
				"items_handling": 7, "tags": ["AP"], "slot_data": true}])
		"ConnectionRefused":
			state = "refused"
			retry_at = now + 30.0
			_say("Archipelago refused: %s" % ", ".join(PackedStringArray(m.get("errors", []))))
		"Connected":
			_on_connected(m)
		"ReceivedItems":
			_on_items(int(m.get("index", 0)), m.get("items", []))
		"RoomUpdate":
			for l in m.get("checked_locations", []):
				checked[int(l)] = true
		"DataPackage":
			var games = m.get("data", {}).get("games", {})
			for g in games:
				var it := {}
				var lo := {}
				var pkg = games[g]
				for n in pkg.get("item_name_to_id", {}):
					it[int(pkg["item_name_to_id"][n])] = n
				for n in pkg.get("location_name_to_id", {}):
					lo[int(pkg["location_name_to_id"][n])] = n
				names[g] = {"items": it, "locations": lo}
		"PrintJSON":
			_on_print(m)
		"Bounced":
			var tags = m.get("tags", [])
			if "DeathLink" in tags and death_link:
				var d = m.get("data", {})
				if str(d.get("source", "")) != my_name:
					_receive_death(str(d.get("source", "someone")), str(d.get("cause", "")))


func _on_connected(m: Dictionary) -> void:
	state = "connected"
	url_i = url_i % urls.size()
	slot = int(m.get("slot", -1))
	team = int(m.get("team", 0))
	slot_data = m.get("slot_data", {})
	locs = slot_data.get("locations", [])
	item_kind.clear()
	var items = slot_data.get("items", {})
	for k in items:
		item_kind[int(k)] = str(items[k])
	death_link = bool(slot_data.get("death_link", false)) and bool(conn.get("death_link", true))
	dl_mode = str(slot_data.get("death_link_mode", "gentle"))
	players.clear()
	for p in m.get("players", []):
		if int(p.get("team", 0)) == team:
			players[int(p.get("slot"))] = str(p.get("alias", p.get("name", "?")))
	var info = m.get("slot_info", {})
	var games := {}
	for s in info:
		slot_game[int(s)] = str(info[s].get("game", ""))
		games[slot_game[int(s)]] = true
	_load_save()
	for l in m.get("checked_locations", []):
		checked[int(l)] = true
	for l in save["checked"]:
		checked[int(l)] = true
	for k in pre_cum:
		save["cum"][k] = int(save["cum"].get(k, 0)) + int(pre_cum[k])
	pre_cum.clear()
	if death_link:
		_send([{"cmd": "ConnectUpdate", "tags": ["AP", "DeathLink"]}])
	_send([{"cmd": "GetDataPackage", "games": games.keys()}])
	var mine := []
	for l in checked:
		mine.append(l)
	if mine.size() > 0:
		_send([{"cmd": "LocationChecks", "locations": mine}])
	_say("Archipelago: connected as %s%s" % [my_name, " (Death Link on)" if death_link else ""])
	_evaluate()


func _on_items(index: int, items: Array) -> void:
	if index == 0:
		all_items.clear()
	elif index != all_items.size():
		_send([{"cmd": "Sync"}])
		return
	for it in items:
		var pos := all_items.size()
		all_items.append(it)
		var id := int(it.get("item", 0))
		var kind := str(item_kind.get(id, ""))
		if pos >= int(save["applied"]):
			save["applied"] = pos + 1
			if kind in ["can", "heal", "trap_cans", "trap_combo", "trap_health"]:
				save["pending"][kind] = int(save["pending"].get(kind, 0)) + 1
			var from := int(it.get("player", 0))
			var who := "" if from == slot or not players.has(from) else " from %s" % players[from]
			_say("Got %s%s" % [_item_name(GAME, id), who], kind.begins_with("trap"))
			save_dirty = true
	keys = 0
	start_cans = 0
	for it in all_items:
		var k := str(item_kind.get(int(it.get("item", 0)), ""))
		if k == "key":
			keys += 1
		elif k == "start_can":
			start_cans += 1
	_evaluate()


func _on_print(m: Dictionary) -> void:
	if str(m.get("type", "")) != "ItemSend":
		return
	var recv := int(m.get("receiving", -1))
	var item = m.get("item", {})
	var sender := int(item.get("player", -1))
	if sender != slot or recv == slot:
		return
	var g := str(slot_game.get(recv, ""))
	_say("Sent %s to %s" % [_item_name(g, int(item.get("item", 0))), players.get(recv, "?")])


func _item_name(game: String, id: int) -> String:
	if names.has(game) and names[game]["items"].has(id):
		return names[game]["items"][id]
	if game == GAME or game == "":
		match str(item_kind.get(id, "")):
			"key":
				return "Floor Key"
			"start_can":
				return "Starting Can"
			"can":
				return "Can of Soda"
			"heal":
				return "Full Heal"
			"trap_cans":
				return "Can Thief"
			"trap_combo":
				return "Combo Breaker"
			"trap_health":
				return "Half Health"
	return "an item"


# ---------------------------------------------------------------- save (per seed + slot, next to the mod)
# Kept in the game folder (CruelAP/saves), NOT in user://: Steam Cloud syncs the game's user folder, and files we
# added there made Steam ask about a cloud conflict before the game started (owner, Dec 2026). 0.2.0 wrote to
# user://cruelap: such a save is read once, moved here and deleted.
func _save_name() -> String:
	return "%s_%s.json" % [seed_name.validate_filename(), my_name.validate_filename()]


func _save_path() -> String:
	return dir.path_join("saves").path_join(_save_name())


func _load_save() -> void:
	DirAccess.make_dir_recursive_absolute(dir.path_join("saves"))
	var p := _save_path()
	var old := "user://cruelap/" + _save_name()
	if not FileAccess.file_exists(p) and FileAccess.file_exists(old):
		p = old
	if FileAccess.file_exists(p):
		var d = JSON.parse_string(FileAccess.get_file_as_string(p))
		if typeof(d) == TYPE_DICTIONARY:
			for k in save:
				if d.has(k):
					save[k] = d[k]
	save["applied"] = int(save["applied"])
	if p == old:
		save_dirty = true
		_moved_old = old


func _write_save() -> void:
	if seed_name == "" or state != "connected":
		return
	var c := []
	for l in checked:
		c.append(l)
	save["checked"] = c
	var f := FileAccess.open(_save_path(), FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(save))
		f.close()
		if _moved_old != "":
			DirAccess.remove_absolute(_moved_old)
			DirAccess.remove_absolute("user://cruelap")  # only goes if it is empty now
			_moved_old = ""
	save_dirty = false


# ---------------------------------------------------------------- the game
func _gl() -> Node:
	return get_node_or_null("/root/GlobalLogic")


func _num(v) -> int:
	match typeof(v):
		TYPE_INT:
			return v
		TYPE_FLOAT:
			return int(v)
		TYPE_BOOL:
			return 1 if v else 0
	return 0


func _argc(obj: Object, method: String) -> int:
	# required argument count of a script method, -1 if it isn't there
	if obj == null or not obj.has_method(method):
		return -1
	var s = obj.get_script()
	if s:
		for d in s.get_script_method_list():
			if d["name"] == method:
				return d["args"].size() - d["default_args"].size()
	return 0


func _call0(obj: Object, method: String):
	if _argc(obj, method) == 0:
		return obj.call(method)
	return null


func _allowed_floor() -> int:
	return min(LAST_FLOOR, OPEN_FLOORS + keys)


func _player() -> Node:
	return get_node_or_null("/root/Level/Player")


func _in_run() -> bool:
	return not (scene in NOT_RUN)


func _process(delta: float) -> void:
	now += delta
	_poll()
	_tick_ui()
	var cs = get_tree().current_scene
	var sp: String = cs.scene_file_path if cs else ""
	if sp != scene:
		_scene_changed(sp)
	if not _in_run():
		return
	var gl := _gl()
	if gl == null:
		return
	_watch_player()
	_read_stats(gl)
	_break_room(gl)
	_apply_pending(gl)
	if run_check_at > 0.0 and now >= run_check_at:
		run_check_at = 0.0
		_run_start(gl)
	_evaluate()
	if save_dirty and now >= save_at:
		save_at = now + 2.0
		_write_save()


func _scene_changed(sp: String) -> void:
	var was_run := _in_run()
	scene = sp
	perk_base = -1
	locked_note = ""
	if not _in_run():
		run_started = false
		return
	var gl := _gl()
	if (not was_run or not run_started) and gl and _num(gl.get("currentLevel")) <= 1 \
			and get_node_or_null("/root/BreakRoom") == null:
		run_started = false
		run_check_at = now + 1.5      # a new run: let the game finish its own setup first
	_check_goal(gl)


func _run_start(gl: Node) -> void:
	if run_started:
		return
	run_started = true
	if start_cans > 0:
		_add_cans(gl, start_cans)
		_say("Starting Cans: +%d" % start_cans)


func _add_cans(gl: Node, n: int) -> int:
	# returns how many fitted
	var cur := _num(gl.get("drinks"))
	var lim = _call0(gl, "getDrinkLimit")
	var cap := _num(lim) if lim != null else 3
	var add = clamp(cap - cur, 0, n)
	if add > 0:
		gl.set("drinks", cur + add)
		_refresh(gl)
	return add


func _refresh(gl: Node) -> void:
	var p := _player()
	if p and p.has_signal("updatedResources"):
		p.emit_signal("updatedResources")
	var ps := get_node_or_null("/root/PlayerStats")
	if ps:
		if _argc(ps, "updateCan") == 0:
			ps.call("updateCan")
		elif _argc(ps, "updateCan") == 1:
			ps.call("updateCan", _num(gl.get("drinks")))
		if _argc(ps, "updateHealth") == 0:
			ps.call("updateHealth")


func _apply_pending(gl: Node) -> void:
	var pend: Dictionary = save["pending"]
	if pend.is_empty():
		return
	var p := _player()
	var in_level := p != null and not bool(p.get("isDead"))
	var in_break := get_node_or_null("/root/BreakRoom") != null
	if int(pend.get("can", 0)) > 0 and (in_level or in_break):
		var got := _add_cans(gl, int(pend["can"]))
		if got > 0:
			pend["can"] = int(pend["can"]) - got
			save_dirty = true
	if not in_level or now < killing_until:
		return
	if int(pend.get("heal", 0)) > 0:
		var mx = _call0(gl, "getMaxHealth")
		if mx != null:
			gl.set("playerHealth", mx)
			_refresh(gl)
		pend["heal"] = int(pend["heal"]) - 1
		save_dirty = true
	if int(pend.get("trap_cans", 0)) > 0:
		gl.set("drinks", 0)
		_refresh(gl)
		pend["trap_cans"] = int(pend["trap_cans"]) - 1
		_say("Can Thief: your cans are gone", true)
		save_dirty = true
	if int(pend.get("trap_combo", 0)) > 0:
		var ps := get_node_or_null("/root/PlayerStats")
		if ps:
			if _call0(ps, "clearCombo") == null and _argc(ps, "clearCombo") != 0:
				ps.set("currentCombo", 0)
		pend["trap_combo"] = int(pend["trap_combo"]) - 1
		_say("Combo Breaker!", true)
		save_dirty = true
	if int(pend.get("trap_health", 0)) > 0:
		_halve_health(gl)
		pend["trap_health"] = int(pend["trap_health"]) - 1
		_say("Half Health!", true)
		save_dirty = true
	for k in pend.keys():
		if int(pend[k]) <= 0:
			pend.erase(k)


func _halve_health(gl: Node) -> void:
	var h = gl.get("playerHealth")
	if typeof(h) == TYPE_INT:
		gl.set("playerHealth", max(1, h / 2))
	elif typeof(h) == TYPE_FLOAT:
		gl.set("playerHealth", max(1.0, h / 2.0))
	_refresh(gl)


func _read_stats(gl: Node) -> void:
	for k in STAT_PROPS:
		_bump(k, _num(gl.get(STAT_PROPS[k])))
	# the dog: fedDog and dog_fatness (either one going up = one feed)
	var fed := _num(gl.get("fedDog"))
	var fat = gl.get("dog_fatness")
	var fatv: float = float(fat) if typeof(fat) in [TYPE_INT, TYPE_FLOAT] else 0.0
	var up := false
	if last.has("fed") and fed > int(last["fed"]):
		up = true
	if last.has("fat") and fatv > float(last["fat"]) + 0.0001:
		up = true
	last["fed"] = fed
	last["fat"] = fatv
	if up:
		_add_cum("dog", 1)
	var ps := get_node_or_null("/root/PlayerStats")
	if ps:
		_best("combo", _num(ps.get("currentCombo")))
	var perks = gl.get("playerPerks")
	if typeof(perks) == TYPE_ARRAY:
		_best("run_perks", perks.size())


func _bump(k: String, v: int) -> void:
	if not last.has(k):
		last[k] = v
		return
	var prev := int(last[k])
	var d := v - prev if v >= prev else v   # lower = a new run started
	last[k] = v
	if d > 0:
		_add_cum(k, d)


func _add_cum(k: String, d: int) -> void:
	if state == "connected":
		save["cum"][k] = int(save["cum"].get(k, 0)) + d
		save_dirty = true
	else:
		pre_cum[k] = int(pre_cum.get(k, 0)) + d


func _best(k: String, v: int) -> void:
	if v > int(save["best"].get(k, 0)):
		save["best"][k] = v
		save_dirty = true


func _break_room(gl: Node) -> void:
	var br := get_node_or_null("/root/BreakRoom")
	if br == null:
		return
	var nxt := _num(gl.get("currentLevel"))       # in the break room this is the NEXT floor
	# a perk taken here
	var perks = gl.get("playerPerks")
	if typeof(perks) == TYPE_ARRAY:
		if perk_base < 0 or perks.size() < perk_base:
			perk_base = perks.size()
		elif perks.size() > perk_base and nxt - 1 <= _allowed_floor():
			_check_kind("perk", nxt - 1)
	# the gate
	var locked := nxt <= LAST_FLOOR and nxt > _allowed_floor() and state != "off" and not locs.is_empty()
	var btn = br.get("progress_button")
	if btn is Object and is_instance_valid(btn):
		if "disabled" in btn:
			btn.set("disabled", locked)
		elif btn is CanvasItem or btn is Node3D:
			btn.visible = not locked
	if locked:
		var need := nxt - OPEN_FLOORS
		locked_note = "FLOOR %d IS LOCKED: needs %d Floor Keys (you have %d)" % [nxt, need, keys]
		var lab = br.get("progressLabel")
		if lab is Object and is_instance_valid(lab) and "text" in lab:
			lab.set("text", "LOCKED  %d/%d KEYS" % [keys, need])
	else:
		locked_note = ""


func _watch_player() -> void:
	var p := _player()
	if p == null:
		return
	if player_ref == null or player_ref.get_ref() != p:
		player_ref = weakref(p)
		was_dead = bool(p.get("isDead"))
		if p.has_signal("onDeath"):
			p.connect("onDeath", _on_player_death)
	var dead := bool(p.get("isDead"))
	if dead and not was_dead:
		_on_player_death()
	was_dead = dead


func _on_player_death() -> void:
	run_started = false
	if now < dl_cooldown:
		return
	dl_cooldown = now + 3.0
	if now < killing_until or not death_link or state != "connected":
		return
	var gl := _gl()
	var fl := _num(gl.get("currentLevel")) if gl else 0
	var cause := "%s died on floor %d of the building (CRUEL)." % [my_name, fl]
	_send([{"cmd": "Bounce", "tags": ["DeathLink"], "data": {"time": Time.get_unix_time_from_system(),
		"source": my_name, "cause": cause}}])
	_say("Death Link sent")


func _receive_death(source: String, cause: String) -> void:
	_say("Death Link from %s%s" % [source, (": " + cause) if cause != "" else ""], true)
	var gl := _gl()
	var p := _player()
	if gl == null or p == null or bool(p.get("isDead")):
		return
	if dl_mode != "die":
		gl.set("drinks", 0)
		_halve_health(gl)
		return
	killing_until = now + 5.0
	gl.set("playerHealth", 0)
	if _argc(p, "checkDeath") == 0:
		p.call("checkDeath")
	await get_tree().create_timer(0.4).timeout
	p = _player()
	if p and not bool(p.get("isDead")) and _argc(p, "hitPlayer") >= 0:
		p.callv("hitPlayer", _fake_args(p, "hitPlayer"))


func _fake_args(obj: Object, method: String) -> Array:
	var out := []
	for d in obj.get_script().get_script_method_list():
		if d["name"] != method:
			continue
		var need: int = d["args"].size() - d["default_args"].size()
		var first_num := true
		for i in need:
			var t: int = d["args"][i]["type"]
			match t:
				TYPE_INT:
					out.append(9999 if first_num else 0)
					first_num = false
				TYPE_FLOAT:
					out.append(9999.0 if first_num else 0.0)
					first_num = false
				TYPE_STRING:
					out.append("Death Link")
				TYPE_BOOL:
					out.append(true)
				TYPE_VECTOR3:
					out.append(Vector3.ZERO)
				TYPE_NIL:
					out.append(9999 if first_num else null)
					first_num = false
				_:
					out.append(null)
		break
	return out


func _check_goal(gl: Node) -> void:
	if goal_sent or gl == null or state != "connected":
		return
	var finals := []
	var sl := get_node_or_null("/root/SceneLoader")
	if sl:
		for k in FINAL_KEYS:
			var v = sl.get(k)
			if v is String:
				finals.append(v)
			elif v is Resource:
				finals.append(v.resource_path)
	var is_final := scene in finals
	if not is_final:
		var low := scene.to_lower()
		for w in FINAL_WORDS:
			if w in low:
				is_final = true
	if is_final and _num(gl.get("currentLevel")) >= LAST_FLOOR and keys >= int(slot_data.get("keys_total", 7)):
		goal_sent = true
		_send([{"cmd": "StatusUpdate", "status": 30}])
		_say("You escaped the building! Goal done.")


func _check_kind(kind: String, n: int) -> void:
	for l in locs:
		if str(l[1]) == kind and int(l[2]) == n:
			_check(int(l[0]))


func _check(id: int) -> void:
	if checked.has(id) or state != "connected":
		return
	checked[id] = true
	save_dirty = true
	_send([{"cmd": "LocationChecks", "locations": [id]}])


func _value(kind: String) -> int:
	if kind in ["combo", "run_perks"]:
		return int(save["best"].get(kind, 0))
	return int(save["cum"].get(kind, 0))


func _evaluate() -> void:
	if state != "connected":
		return
	var gl := _gl()
	var floor_now := 0
	if gl and _in_run() and get_node_or_null("/root/BreakRoom") == null:
		floor_now = _num(gl.get("currentLevel"))
	var allowed := _allowed_floor()
	for l in locs:
		var id := int(l[0])
		if checked.has(id):
			continue
		var kind := str(l[1])
		var n := int(l[2])
		match kind:
			"floor":
				if n <= floor_now and n <= allowed:
					_check(id)
			"perk":
				pass
			_:
				if _value(kind) >= n:
					_check(id)


# ---------------------------------------------------------------- in-game text
func _make_ui() -> void:
	layer = CanvasLayer.new()
	layer.layer = 120
	add_child(layer)
	log_label = Label.new()
	log_label.position = Vector2(16, 12)
	log_label.add_theme_font_size_override("font_size", 18)
	log_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	log_label.add_theme_constant_override("shadow_offset_x", 2)
	log_label.add_theme_constant_override("shadow_offset_y", 2)
	log_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(log_label)
	panel = Label.new()
	panel.position = Vector2(16, 220)
	panel.add_theme_font_size_override("font_size", 17)
	panel.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.95))
	panel.add_theme_constant_override("shadow_offset_x", 2)
	panel.add_theme_constant_override("shadow_offset_y", 2)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.visible = false
	layer.add_child(panel)


func _say(text: String, bad := false) -> void:
	lines.append([("! " if bad else "") + text, now])
	while lines.size() > 6:
		lines.pop_front()
	print("[CruelAP] ", text)


func _tick_ui() -> void:
	var shown := []
	for l in lines:
		if now - float(l[1]) < 9.0:
			shown.append(l[0])
	if locked_note != "":
		shown.append(locked_note)
	log_label.text = "\n".join(PackedStringArray(shown))
	if panel.visible:
		panel.text = _status_text()


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F9:
		panel.visible = not panel.visible


func _status_text() -> String:
	var out := ["ARCHIPELAGO  (F9)", "room: %s" % state, "Floor Keys: %d/%d  (floors open: 1-%d)" % [keys,
		int(slot_data.get("keys_total", 7)), _allowed_floor()], "Starting Cans: %d" % start_cans]
	var left := {}
	for l in locs:
		if not checked.has(int(l[0])):
			var k := str(l[1])
			if not left.has(k) or int(l[2]) < int(left[k]):
				left[k] = int(l[2])
	var label := {"floor": "next floor check", "perk": "break room perk after floor", "combo": "combo",
		"kills": "kills", "headshots": "headshots", "windows": "window kills", "gamble": "gamble wins",
		"dog": "dog fed", "run_perks": "perks in one run"}
	for k in label:
		if left.has(k):
			if k in ["floor", "perk"]:
				out.append("%s: %d" % [label[k], left[k]])
			else:
				out.append("%s: %d/%d" % [label[k], _value(k), left[k]])
	var c := 0
	for l in locs:
		if checked.has(int(l[0])):
			c += 1
	out.append("checks: %d/%d" % [c, locs.size()])
	return "\n".join(PackedStringArray(out))
