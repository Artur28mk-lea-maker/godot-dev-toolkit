extends Node
const Tape := preload("res://recorder/tape.gd")
const BUILD := "latch-fixture-1"
const ADAPTER := "latch-v1"
const ACTIONS := ["step_right", "open_latch"]
const MARKERS := ["fresh_room"]
const MESSAGES := {"Locker latch jammed.": "LATCH_JAM", "Locker opened.": "LATCH_OPEN"}
const MAX_BYTES := 512 * 1024
var tape := Tape.new()
var lane := 0
var label := "Start"
var directory := "user://"
var mode := ""
var source := ""
var steps := 0
var enabled := false
var capture_error: Error = OK
var preview := false
var capture_key := "report_bug"

func bind(name_: String, key: Key) -> void:
	if not InputMap.has_action(name_):
		InputMap.add_action(name_)
		var e := InputEventKey.new()
		e.physical_keycode = key
		InputMap.action_add_event(name_, e)

func _ready() -> void:
	# The demo owns its keys. An embedding game should use its own InputMap.
	bind("step_right", KEY_D)
	bind("open_latch", KEY_E)
	bind(capture_key, KEY_F8)
	bind("preview_report", KEY_P)
	bind("delete_report", KEY_DELETE)
	var requested := false
	for arg in OS.get_cmdline_user_args():
		if arg == "--enable-bug-replay":
			requested = true
		elif arg.begins_with("--mode="):
			mode = arg.trim_prefix("--mode=")
		elif arg.begins_with("--dir="):
			directory = arg.trim_prefix("--dir=")
		elif arg.begins_with("--source="):
			source = arg.trim_prefix("--source=")
	enabled = tape.configure(requested, BUILD, ADAPTER, ACTIONS, MARKERS, MESSAGES,
		8 if mode == "rollover_time" else Tape.WINDOW_MS,
		3 if mode == "rollover_count" else Tape.LIMIT)
	tape.marker("fresh_room")
	refresh()
	if not mode.is_empty():
		call_deferred("automate")

func _exit_tree() -> void:
	tape.close()

func _physics_process(_delta: float) -> void:
	tape.tick(Engine.get_physics_frames())

func _unhandled_input(event: InputEvent) -> void:
	tape.tick(Engine.get_physics_frames())
	if event.is_action_pressed(capture_key):
		capture_error = tape.export_latest(directory)
		label = "Report saved locally. P: preview; Delete: erase." if capture_error == OK else "Capture unavailable."
	elif event.is_action_pressed("delete_report"):
		var err := Tape.clear_latest(directory)
		preview = false
		label = "Local report cleared." if err == OK else "Could not clear report."
	elif event.is_action_pressed("preview_report"):
		# Local plain-text preview; no remote reader or external program.
		preview = not preview
	elif event.is_action_pressed("step_right") or event.is_action_released("step_right"):
		apply_action("step_right", event.is_action_pressed("step_right"))
	elif event.is_action_pressed("open_latch") or event.is_action_released("open_latch"):
		apply_action("open_latch", event.is_action_pressed("open_latch"))
	else:
		return
	get_viewport().set_input_as_handled()
	refresh()

func apply_action(name_: String, pressed: bool) -> void:
	tape.action(name_, pressed)
	if not pressed:
		return
	steps += 1
	if name_ == "step_right":
		lane += 1
		label = "Stepped right."
	elif lane == 2:
		label = "Latch jammed!"
		push_error("Locker latch jammed.")
	else:
		label = "Locker opened."
		print("Locker opened.")

func refresh() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var help := "Latch fixture | D: move right | E: open locker | F8: save | P: preview | Delete: erase\n"
	help += "Position: %d. Recorder: %s. %s" % [lane, "ON" if enabled else "OFF", label]
	if preview:
		var p := directory.path_join(Tape.LATEST)
		var handle := FileAccess.open(p, FileAccess.READ)
		help += "\n" + (handle.get_as_text().left(1600) if handle and handle.get_length() <= MAX_BYTES else "No local report.")
	$Info.text = help

func inject(name_: String, pressed: bool) -> void:
	# Goes through the same viewport/InputMap/game handler as manual play.
	var event := InputEventAction.new()
	event.action = name_
	event.pressed = pressed
	get_viewport().push_input(event, true)

func press(name_: String) -> void:
	inject(name_, true)
	inject(name_, false)

func finish(status: String, code: int = 0) -> void:
	print("BUG_REPLAY_RESULT " + JSON.stringify({"status": status, "steps": steps, "position": lane}))
	get_tree().quit(code)

func automate() -> void:
	match mode:
		"capture_bug", "capture_clean", "redact", "disabled", "rollover_time", "rollover_count", "delete", "replace":
			if mode != "disabled" and not enabled:
				finish("recorder_not_enabled", 5)
				return
			press("step_right")
			if mode != "capture_clean":
				await get_tree().physics_frame
				press("step_right")
			await get_tree().physics_frame
			if mode == "rollover_time":
				OS.delay_msec(25)
			if mode == "redact":
				# Deliberately synthetic, not real credentials. Neither string may
				# reach the bundle; the warning should keep just its severity.
				print("SYNTHETIC_CHAT_DO_NOT_CAPTURE")
				push_warning("SYNTHETIC_SECRET_DO_NOT_CAPTURE")
				tape.action("SYNTHETIC_UNLISTED_INPUT", true)
				tape.marker("SYNTHETIC_PRIVATE_MARKER")
			press("open_latch")
			if mode == "replace":
				press(capture_key)
				if capture_error != OK:
					finish("write_failed", 5)
					return
				press("step_right")
			press(capture_key)
			if mode == "disabled":
				finish("disabled" if capture_error == ERR_UNCONFIGURED else "unexpected_capture", 0 if capture_error == ERR_UNCONFIGURED else 5)
			elif capture_error != OK:
				finish("write_failed", 5)
			elif mode == "delete":
				press("delete_report")
				finish("deleted" if not FileAccess.file_exists(directory.path_join(Tape.LATEST)) else "delete_failed")
			else:
				finish("captured")
		"replay":
			replay()
		_:
			finish("unknown_mode", 2)

func valid_nonnegative(x: Variant) -> bool:
	return (x is int or x is float) and is_finite(float(x)) and float(x) == floor(float(x)) and float(x) >= 0.0

func projection(row: Dictionary) -> Array:
	return [row.kind, row.code, row.get("pressed", null)]

func replay() -> void:
	# Restricted fixture parser: does not load resources, paths, scripts, saves
	# or game input names supplied by the bundle. A report is evidence, not code.
	var file := FileAccess.open(source, FileAccess.READ)
	if not file or file.get_length() > MAX_BYTES:
		finish("invalid_report", 2)
		return
	var report: Variant = JSON.parse_string(file.get_as_text())
	if not report is Dictionary or not report.get("format") is String or report.get("format") != Tape.FORMAT or not report.get("events") is Array:
		finish("invalid_report", 2)
		return
	var events: Array = report.events
	if events.size() > Tape.LIMIT:
		finish("invalid_report", 2)
		return
	# Validate Variant types before comparison; wrong types raise engine errors.
	if not report.get("adapter") is String or not report.get("build") is String or not report.get("engine") is String or not report.get("truncated") is bool:
		finish("invalid_report", 2)
		return
	if not enabled or report.get("adapter") != ADAPTER or report.get("build") != BUILD or report.get("engine") != Engine.get_version_info().string or report.get("truncated") != false or events.is_empty():
		finish("diagnostic_only", 3)
		return
	if not events[0] is Dictionary or not events[0].get("kind") is String or not events[0].get("code") is String:
		finish("invalid_report", 2)
		return
	if events[0].get("kind") != "marker" or events[0].get("code") != "fresh_room":
		finish("diagnostic_only", 3)
		return
	var previous_ms := -1
	var previous_tick := -1
	var expected: Array = []
	var errors := 0
	for i in events.size():
		var row: Variant = events[i]
		if not row is Dictionary or not row.get("kind") is String or not row.get("code") is String or not valid_nonnegative(row.get("n")) or row.n != i or not valid_nonnegative(row.get("ms")) or not valid_nonnegative(row.get("tick")) or row.ms < previous_ms or row.tick < previous_tick:
			finish("invalid_report", 2)
			return
		previous_ms = int(row.ms)
		previous_tick = int(row.tick)
		match row.kind:
			"marker":
				if i != 0 or row.code != "fresh_room":
					finish("diagnostic_only", 3)
					return
			"action":
				if not row.code in ACTIONS or not row.get("pressed") is bool:
					finish("invalid_report", 2)
					return
			"log", "stderr", "error", "warning":
				if row.code == "REDACTED":
					finish("diagnostic_only", 3)
					return
				if not row.get("message") is String or MESSAGES.get(row.message, "") != row.code:
					finish("invalid_report", 2)
					return
				if row.kind == "error" and row.code == "LATCH_JAM":
					errors += 1
			_:
				finish("invalid_report", 2)
				return
		expected.append(projection(row))
	for row: Dictionary in events:
		if row.kind == "action":
			inject(row.code, row.pressed)
	var observed: Array = []
	for row: Dictionary in tape.snapshot().events:
		observed.append(projection(row))
	if expected != observed:
		finish("diverged", 4)
	else:
		finish("reproduced" if errors else "verified_clean")
