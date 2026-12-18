extends Node
# CRUEL Archipelago mod (My Ready AP). Loaded by override.cfg next to the game (autoload CruelAP).
# ap.gd = the Archipelago client + what it does in the game. recon.gd (0.1.x) is only loaded when
# CruelAP/recon.on exists, for a new recon after a game update.

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var base := OS.get_executable_path().get_base_dir().path_join("CruelAP")
	_add("ap.gd", "CruelAPClient", base)
	if FileAccess.file_exists(base.path_join("recon.on")):
		_add("recon.gd", "CruelAPRecon", base)


func _add(file: String, node_name: String, base: String) -> void:
	var s = load("res://CruelAP/" + file)
	if s == null:
		s = load(base.path_join(file))
	if s:
		var n: Node = s.new()
		n.name = node_name
		add_child(n)
