# Synthetic fixture for the optional headless interoperability test only.
extends SceneTree

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or FileAccess.file_exists(args[0]):
		quit(2)
		return
	var file := FileAccess.open(args[0], FileAccess.WRITE)
	if file == null:
		quit(3)
		return
	file.store_string(JSON.stringify({"schema_version": 7, "crew": [{"ready": true, "callsign": "Demo-only"}]}))
	file.close()
	quit(0)
