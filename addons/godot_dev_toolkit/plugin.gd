@tool
extends EditorPlugin

const COOP := "Coop Tester: Reconnect Lab…"
const LAB := preload("coop_lab.gd")
const SCENES := "Scene Doctor: Check Project"
const CSV := "Localization Checker: Choose CSV…"
const ADDON := "res://addons/godot_dev_toolkit/"

var picker: EditorFileDialog
var worker := Thread.new()
var lab: Window
var coop_report := ""


func _enter_tree() -> void:
	set_process(false)
	picker = EditorFileDialog.new()
	picker.file_mode = EditorFileDialog.FILE_MODE_OPEN_FILE
	picker.access = EditorFileDialog.ACCESS_RESOURCES
	picker.add_filter("*.csv", "Translation CSV")
	picker.file_selected.connect(_check_csv)
	EditorInterface.get_base_control().add_child(picker)
	lab = LAB.new()
	EditorInterface.get_base_control().add_child(lab)
	lab.run_requested.connect(_start_coop)
	add_tool_menu_item(COOP, _open_coop)
	add_tool_menu_item(SCENES, _check_scenes)
	add_tool_menu_item(CSV, _choose_csv)


func _exit_tree() -> void:
	remove_tool_menu_item(COOP)
	lab.queue_free()
	remove_tool_menu_item(SCENES)
	remove_tool_menu_item(CSV)
	picker.queue_free()
	if worker.is_started():
		worker.wait_to_finish()


func _open_coop() -> void:
	lab.popup_centered()


func _start_coop(mode: int, players: int, scene: String, expected: String, redact: bool) -> void:
	if worker.is_started():
		lab.set_result("Busy", "Finish the current check before starting another.")
		return
	var binary := OS.get_executable_path()
	# Official Windows builds offer a console twin whose stdout can be captured.
	if OS.get_name() == "Windows" and not binary.get_basename().ends_with("_console"):
		var console := binary.get_basename() + "_console.exe"
		if FileAccess.file_exists(console):
			binary = console
	var args := PackedStringArray(["--godot", binary, "--players", str(players)])
	if mode == 1:
		args.append("--inject-duplicate")
	elif mode == 2:
		if not _valid_resource(scene, ["tscn"]):
			lab.set_result("ERROR", "Choose a saved adapter scene inside this project.")
			return
		if not expected.is_empty() and not _valid_resource(expected, ["json"]):
			lab.set_result("ERROR", "Choose a saved expected-state JSON file or leave the field empty.")
			return
		args.append_array(["--project", ProjectSettings.globalize_path("res://"), "--scene", scene])
		if not expected.is_empty():
			args.append_array(["--expect", ProjectSettings.globalize_path(expected)])
	if redact:
		args.append("--redact")
	var folder := OS.get_user_data_dir().path_join("godot-dev-toolkit/reports")
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		lab.set_result("ERROR", "Could not create the local report directory.")
		return
	coop_report = folder.path_join("reconnect-%d-%d-%d.json" % [int(Time.get_unix_time_from_system()), OS.get_process_id(), Time.get_ticks_usec()])
	args.append_array(["--report", coop_report])
	lab.set_result("Running", "Starting one host and %d client(s) on localhost…" % (players - 1))
	_start_args("runtime/coop_tester.py", args)


func _valid_resource(path: String, extensions: Array) -> bool:
	return path.begins_with("res://") and not path.contains("..") and path.get_extension().to_lower() in extensions and FileAccess.file_exists(path)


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
	coop_report = ""
	_start_args(script_name, PackedStringArray([ProjectSettings.globalize_path(target)]))


func _start_args(script_name: String, tail: PackedStringArray) -> void:
	var script_path := ProjectSettings.globalize_path(ADDON + script_name)
	if not FileAccess.file_exists(script_path):
		_start_error("Install the complete editor add-on ZIP. A bundled checker is missing.")
		return
	var windows := OS.get_name() == "Windows"
	var executable := "py.exe" if windows else "python3"
	# Resolve through absolute PATH entries, never an executable in the working directory.
	for folder in OS.get_environment("PATH").split(";" if windows else ":", false):
		var binary := folder.path_join(executable)
		if not folder.is_absolute_path() or not FileAccess.file_exists(binary):
			continue
		var args := PackedStringArray(["-I", "-B", "-X", "utf8", script_path])
		args.append_array(tail)
		if windows:
			args.insert(0, "-3")
		if worker.start(_run.bind(binary, args)) == OK:
			print("[Toolkit] Running ", script_name)
			set_process(true)
		else:
			_start_error("Could not start the Toolkit worker.")
		return
	_start_error("Godot Dev Toolkit requires Python 3.9+ on PATH (" + executable + ").")


func _start_error(message: String) -> void:
	if not coop_report.is_empty():
		lab.set_result("ERROR", message)
		coop_report = ""
	push_error(message)


static func _run(binary: String, args: PackedStringArray) -> Array:
	var output := []
	var code := OS.execute(binary, args, output, true)
	return [code, "\n".join(output).strip_edges()]


func _process(_delta: float) -> void:
	if not worker.is_started() or worker.is_alive():
		return
	set_process(false)
	var result: Array = worker.wait_to_finish()
	var status := "PASS" if result[0] == 0 else ("FAIL" if result[0] == 1 else "ERROR")
	var message: String = result[1]
	if message.length() > 8192:
		message = message.left(8192) + "\n… Truncated. Run the CLI for all findings."
	if not coop_report.is_empty():
		var path := coop_report if FileAccess.file_exists(coop_report) else ""
		lab.set_result(status, message, path)
		coop_report = ""
	print("[Toolkit] ", status, "\n", message)
