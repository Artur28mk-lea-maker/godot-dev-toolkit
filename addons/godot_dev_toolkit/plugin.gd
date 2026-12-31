@tool
extends EditorPlugin

const SCENES := "Scene Doctor: Check Project"
const CSV := "Localization Checker: Choose CSV…"
const ADDON := "res://addons/godot_dev_toolkit/"

var picker: EditorFileDialog
var worker := Thread.new()


func _enter_tree() -> void:
	set_process(false)
	picker = EditorFileDialog.new()
	picker.file_mode = EditorFileDialog.FILE_MODE_OPEN_FILE
	picker.access = EditorFileDialog.ACCESS_RESOURCES
	picker.add_filter("*.csv", "Translation CSV")
	picker.file_selected.connect(_check_csv)
	EditorInterface.get_base_control().add_child(picker)
	add_tool_menu_item(SCENES, _check_scenes)
	add_tool_menu_item(CSV, _choose_csv)


func _exit_tree() -> void:
	remove_tool_menu_item(SCENES)
	remove_tool_menu_item(CSV)
	picker.queue_free()
	if worker.is_started():
		worker.wait_to_finish()


func _choose_csv() -> void:
	picker.popup_centered_ratio(0.6)


func _check_scenes() -> void:
	_start("scene_doctor.py", "res://")


func _check_csv(path: String) -> void:
	_start("localization_checker.py", path)


func _start(script_name: String, target: String) -> void:
	if worker.is_started():
		print("[Toolkit] A check is already running.")
		return
	var script_path := ProjectSettings.globalize_path(ADDON + script_name)
	if not FileAccess.file_exists(script_path):
		push_error("Install the complete add-on from scripts/package_addon.py.")
		return
	var windows := OS.get_name() == "Windows"
	var executable := "py.exe" if windows else "python3"
	# Resolve through absolute PATH entries, never an executable in the working directory.
	for folder in OS.get_environment("PATH").split(";" if windows else ":", false):
		var binary := folder.path_join(executable)
		if not folder.is_absolute_path() or not FileAccess.file_exists(binary):
			continue
		var args := PackedStringArray(["-I", "-B", "-X", "utf8", script_path, ProjectSettings.globalize_path(target)])
		if windows:
			args.insert(0, "-3")
		if worker.start(_run.bind(binary, args)) == OK:
			print("[Toolkit] Running ", script_name)
			set_process(true)
		else:
			push_error("Could not start the Toolkit worker.")
		return
	push_error("Godot Dev Toolkit requires Python 3.9+ on PATH (" + executable + ").")


static func _run(binary: String, args: PackedStringArray) -> Array:
	var output := []
	var code := OS.execute(binary, args, output, true)
	return [code, "\n".join(output).strip_edges()]


func _process(_delta: float) -> void:
	if worker.is_alive():
		return
	set_process(false)
	var result: Array = worker.wait_to_finish()
	var status := "PASS" if result[0] == 0 else ("FAIL" if result[0] == 1 else "ERROR")
	var message: String = result[1]
	if message.length() > 8192:
		message = message.left(8192) + "\n… Truncated. Run the CLI for all findings."
	print("[Toolkit] ", status, "\n", message)
