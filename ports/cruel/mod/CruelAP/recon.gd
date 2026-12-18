extends Node
# CRUEL recon (read-only): writes what the game is made of, so the Archipelago mod can hook it.
# Names only (scripts, properties, signals, files), plus how numbers change while you play. No game code is copied.
# Output: <game folder>/CruelAP/recon/recon_<time>.txt. F7 writes a numbered MARK line.

const VERSION := "0.1.0"
const WATCH_WORDS := ["player", "game", "manager", "global", "run", "stat", "save", "shop", "dog", "level", "floor",
	"world", "main", "hud", "ui", "perk", "upgrade", "soda", "can", "weapon", "gun", "gamble", "luck", "diary", "mode",
	"fire", "combo", "score", "enemy", "door", "window", "elevator", "exit", "data", "settings", "achiev", "steam"]
const MAX_LINES := 60000

var _f: FileAccess
var _lines := 0
var _t0 := 0
var _mark := 0
var _seen_scripts := {}      # script path -> true (described once)
var _watched := {}           # instance id -> {node, props: {name: last}}
var _spied := {}             # instance id -> true
var _added := {}             # script path -> count (since last flush)
var _removed := {}
var _scene := ""
var _tick := 0.0
var _flush := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_t0 = Time.get_ticks_msec()
	var dir := OS.get_executable_path().get_base_dir().path_join("CruelAP").path_join("recon")
	DirAccess.make_dir_recursive_absolute(dir)
	var stamp := Time.get_datetime_string_from_system().replace(":", "-")
	_f = FileAccess.open(dir.path_join("recon_%s.txt" % stamp), FileAccess.WRITE)
	if _f == null:
		_f = FileAccess.open("user://cruelap_recon_%s.txt" % stamp, FileAccess.WRITE)
	_w("RECON %s engine=%s dotnet=%s exe=%s" % [VERSION, Engine.get_version_info().string,
		ClassDB.class_exists("CSharpScript"), OS.get_executable_path()])
	_w("PROJECT name=%s main_scene=%s" % [ProjectSettings.get_setting("application/config/name", ""),
		ProjectSettings.get_setting("application/run/main_scene", "")])
	_w("SINGLETONS steam=%s list=%s" % [Engine.has_singleton("Steam"), ", ".join(Engine.get_singleton_list())])
	for p in ProjectSettings.get_property_list():
		var n: String = p["name"]
		if n.begins_with("autoload/"):
			_w("AUTOLOAD %s = %s" % [n.substr(9), ProjectSettings.get_setting(n)])
		elif n.begins_with("input/") and not n.begins_with("input/ui_"):
			_w("INPUT %s" % n.substr(6))
	_list_files("res://", 0)
	_list_files("user://", 0)
	get_tree().node_added.connect(_on_added)
	get_tree().node_removed.connect(_on_removed)
	call_deferred("_scan_all")


func _w(s: String) -> void:
	if _f == null or _lines > MAX_LINES:
		return
	_lines += 1
	_f.store_line("%8.2f %s" % [(Time.get_ticks_msec() - _t0) / 1000.0, s])


func _list_files(path: String, depth: int) -> void:
	if depth > 6:
		return
	var d := DirAccess.open(path)
	if d == null:
		return
	for sub in d.get_directories():
		if sub.begins_with(".") and sub != ".godot":
			continue
		_list_files(path.path_join(sub), depth + 1)
	for file in d.get_files():
		var full := path.path_join(file)
		var size := -1
		var fa := FileAccess.open(full, FileAccess.READ)
		if fa:
			size = fa.get_length()
			fa.close()
		_w("FILE %s %d" % [full, size])
		if path.begins_with("user://") and size > 0 and size < 20000 and (file.ends_with(".cfg") or file.ends_with(".json") or file.ends_with(".ini") or file.ends_with(".txt")):
			_w("SAVEKEYS %s %s" % [full, _keys_of(full)])


func _keys_of(path: String) -> String:
	var txt := FileAccess.get_file_as_string(path)
	if path.ends_with(".json"):
		var j = JSON.parse_string(txt)
		if j is Dictionary:
			return _shape(j, 0)
	var keys := []
	for line in txt.split("\n"):
		line = line.strip_edges()
		if line.begins_with("[") or "=" in line:
			keys.append(line.substr(0, 80))
	return " | ".join(keys.slice(0, 120))


func _shape(v, depth: int) -> String:
	if v is Dictionary:
		if depth > 3:
			return "{...}"
		var parts := []
		for k in v.keys().slice(0, 80):
			parts.append("%s:%s" % [k, _shape(v[k], depth + 1)])
		return "{" + ", ".join(parts) + "}"
	if v is Array:
		return "[%d]" % v.size()
	return str(v).substr(0, 40)


func _is_interesting(n: Node) -> bool:
	var s = n.get_script()
	if s == null:
		return false
	var key := (str(s.resource_path) + " " + str(n.name)).to_lower()
	for w in WATCH_WORDS:
		if w in key:
			return true
	return n.get_parent() == get_tree().root


func _scan_all() -> void:
	for n in get_tree().root.get_children():
		_scan(n, 0)


func _scan(n: Node, depth: int) -> void:
	if n == self or depth > 40:
		return
	_describe(n)
	for c in n.get_children():
		_scan(c, depth + 1)


func _describe(n: Node) -> void:
	var s = n.get_script()
	if s == null or not is_instance_valid(n):
		return
	var sp := str(s.resource_path)
	if not _seen_scripts.has(sp):
		_seen_scripts[sp] = true
		var props := []
		for p in s.get_script_property_list():
			props.append("%s:%s" % [p["name"], type_string(p["type"])])
		var methods := []
		for m in s.get_script_method_list():
			methods.append(m["name"])
		var sigs := []
		for g in s.get_script_signal_list():
			sigs.append("%s(%d)" % [g["name"], g["args"].size()])
		var base = s.get_base_script()
		_w("SCRIPT %s class=%s base=%s node=%s" % [sp, n.get_class(), base.resource_path if base else "", n.get_path()])
		_w("  PROPS %s" % ", ".join(props))
		_w("  METHODS %s" % ", ".join(methods))
		_w("  SIGNALS %s" % ", ".join(sigs))
		_w("  GROUPS %s" % ", ".join(n.get_groups()))
	if _is_interesting(n):
		_watch(n)
		_spy(n)


func _watch(n: Node) -> void:
	var id := n.get_instance_id()
	if _watched.has(id) or _watched.size() > 300:
		return
	var props := {}
	for p in n.get_script().get_script_property_list():
		if p["type"] in [TYPE_INT, TYPE_FLOAT, TYPE_BOOL, TYPE_STRING, TYPE_STRING_NAME]:
			props[p["name"]] = n.get(p["name"])
	if props.is_empty():
		return
	_watched[id] = {"node": n, "props": props}
	_w("WATCH %s %s" % [n.get_path(), _fmt(props)])


func _spy(n: Node) -> void:
	var id := n.get_instance_id()
	if _spied.has(id):
		return
	_spied[id] = true
	var path := str(n.get_path())
	for g in n.get_script().get_script_signal_list():
		var name: String = g["name"]
		var cb := func(a = null, b = null, c = null, d = null, e = null, f = null):
			_w("SIGNAL %s.%s %s" % [path, name, _args([a, b, c, d, e, f])])
		n.connect(name, cb)


func _args(a: Array) -> String:
	var out := []
	for v in a:
		if v == null:
			continue
		if v is Object:
			out.append(str(v.get_class()) + ":" + (str(v.get_script().resource_path) if v.get_script() else ""))
		else:
			out.append(str(v).substr(0, 60))
	return ", ".join(out)


func _fmt(d: Dictionary) -> String:
	var parts := []
	for k in d:
		parts.append("%s=%s" % [k, str(d[k]).substr(0, 40)])
	return " ".join(parts)


func _on_added(n: Node) -> void:
	var s = n.get_script()
	if s:
		var sp := str(s.resource_path)
		_added[sp] = _added.get(sp, 0) + 1
		if not _seen_scripts.has(sp) or _is_interesting(n):
			call_deferred("_describe", n)


func _on_removed(n: Node) -> void:
	var s = n.get_script()
	if s:
		var sp := str(s.resource_path)
		_removed[sp] = _removed.get(sp, 0) + 1
	_watched.erase(n.get_instance_id())
	_spied.erase(n.get_instance_id())


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F7:
		_mark += 1
		_w("MARK %d" % _mark)
		_f.flush()


func _process(delta: float) -> void:
	_tick += delta
	_flush += delta
	var cs = get_tree().current_scene
	var scene := str(cs.scene_file_path) if cs else ""
	if scene != _scene:
		_scene = scene
		_w("SCENE %s" % scene)
	if _tick >= 0.25:
		_tick = 0.0
		for id in _watched.keys():
			var w = _watched[id]
			var n = w["node"]
			if not is_instance_valid(n):
				_watched.erase(id)
				continue
			var changed := []
			for k in w["props"]:
				var v = n.get(k)
				if typeof(v) != typeof(w["props"][k]) or v != w["props"][k]:
					changed.append("%s: %s -> %s" % [k, str(w["props"][k]).substr(0, 30), str(v).substr(0, 30)])
					w["props"][k] = v
			if changed.size() > 0 and changed.size() < 12:
				_w("CHANGE %s %s" % [n.get_path(), " | ".join(changed)])
	if _flush >= 2.0:
		_flush = 0.0
		if not _added.is_empty() or not _removed.is_empty():
			_w("NODES +%s -%s" % [_fmt(_added), _fmt(_removed)])
			_added.clear()
			_removed.clear()
		if _f:
			_f.flush()


func _exit_tree() -> void:
	if _f:
		_w("END")
		_f.close()
