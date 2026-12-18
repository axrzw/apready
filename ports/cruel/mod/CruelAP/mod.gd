extends Node
# CRUEL Archipelago mod (My Ready AP). Loaded by override.cfg next to the game (autoload CruelAP).
# 0.1.x: recon only.

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var recon = load("res://CruelAP/recon.gd")
	if recon == null:
		recon = load(OS.get_executable_path().get_base_dir().path_join("CruelAP/recon.gd"))
	if recon:
		var r: Node = recon.new()
		r.name = "CruelAPRecon"
		add_child(r)
