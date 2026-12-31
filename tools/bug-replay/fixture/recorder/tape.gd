extends RefCounted
## A local diagnostic recorder for instrumented Godot debug/test projects.
## Do not configure the allowlists with user-generated strings.
const FORMAT := "gdt-bug-replay-1"
const LATEST := "bug-replay-latest.json"
const LIMIT := 1000
const WINDOW_MS := 60_000

# Logger callbacks may originate on worker threads. This logger owns its data;
# nothing here calls back into a Node or prints through the logger recursively.
class SafeLog extends Logger:
	var mutex := Mutex.new()
	var events: Array = []
	var allowed_logs: Dictionary
	var window_ms: int
	var limit: int
	var active := true
	var dropped := false
	var tick := 0
	var epoch := 0
	var counter := 0
	func _init(messages: Dictionary, window: int, capacity: int) -> void:
		allowed_logs = messages.duplicate()
		window_ms = window
		limit = capacity
		epoch = Time.get_ticks_msec()
	func trim_locked(now: int) -> void:
		while not events.is_empty() and (now - events[0].ms > window_ms or events.size() > limit):
			events.pop_front()
			dropped = true
	func put(kind: String, code: String, edge: int = -1, safe_text: String = "") -> void:
		mutex.lock()
		if active:
			var now := Time.get_ticks_msec() - epoch
			var row := {"n": counter, "ms": now, "tick": tick, "kind": kind, "code": code}
			if not safe_text.is_empty():
				row["message"] = safe_text
			if edge >= 0:
				row["pressed"] = edge == 1
			counter += 1
			events.push_back(row)
			trim_locked(now)
		mutex.unlock()
	func advance(value: int) -> void:
		mutex.lock()
		tick = maxi(value, tick)
		mutex.unlock()
	func read() -> Dictionary:
		mutex.lock()
		trim_locked(Time.get_ticks_msec() - epoch)
		var result := {"events": events.duplicate(true), "truncated": dropped}
		mutex.unlock()
		return result
	func _log_message(message: String, error: bool) -> void:
		# Exact static matches only, never capture raw text or arbitrary suffixes.
		var key := message.trim_suffix("\n").trim_suffix("\r")
		if allowed_logs.has(key):
			put("stderr" if error else "log", allowed_logs[key], -1, key)
	func _log_error(_function: String, _file: String, _line: int, code: String, rationale: String, _editor: bool, kind: int, _backtraces: Array[ScriptBacktrace]) -> void:
		var key := rationale if not rationale.is_empty() else code
		# Even unknown errors can be useful as a timed signal, without their text.
		put("warning" if kind == Logger.ERROR_TYPE_WARNING else "error", allowed_logs.get(key, "REDACTED"), -1, key if allowed_logs.has(key) else "")
	func stop() -> void:
		mutex.lock()
		active = false
		mutex.unlock()

var _log: SafeLog
var _actions := PackedStringArray()
var _markers := PackedStringArray()
var _meta: Dictionary = {}

static func _safe_id(value: String) -> bool:
	if value.is_empty() or value.length() > 64:
		return false
	for ch in value:
		if not ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-":
			return false
	return true

## Pure opt-in: nothing is installed or written by default. configure() is not
## permitted in release exports. A project calls close() before freeing this object.
func configure(requested: bool, build: String, adapter: String, actions: PackedStringArray, markers: PackedStringArray, safe_logs: Dictionary, window_ms: int = WINDOW_MS, capacity: int = LIMIT) -> bool:
	close()
	if not requested or not OS.is_debug_build() or not _safe_id(build) or not _safe_id(adapter):
		return false
	if actions.size() > 64 or markers.size() > 64 or safe_logs.size() > 128:
		return false
	for entry in actions + markers:
		if not _safe_id(entry):
			return false
	for key in safe_logs:
		if not key is String or key.is_empty() or key.length() > 120 or not safe_logs[key] is String or not _safe_id(safe_logs[key]):
			return false
	_actions = actions.duplicate()
	_markers = markers.duplicate()
	_meta = {"format": FORMAT, "build": build, "adapter": adapter,
		"engine": Engine.get_version_info().string, "platform": OS.get_name(),
		"window_ms": clampi(window_ms, 1, WINDOW_MS), "capacity": clampi(capacity, 1, LIMIT)}
	_log = SafeLog.new(safe_logs, _meta.window_ms, _meta.capacity)
	OS.add_logger(_log)
	return true

## Tick is supplied by the game on the main thread (most recently observed tick
## for asynchronous logs). Actions should be sent where gameplay accepts them,
## not from global key input; don't call action() for text-entry fields.
func tick(value: int) -> void:
	if _log:
		_log.advance(value)

func action(name: String, pressed: bool) -> void:
	if _log and name in _actions:
		_log.put("action", name, 1 if pressed else 0)

func marker(name: String) -> void:
	if _log and name in _markers:
		_log.put("marker", name)

func snapshot() -> Dictionary:
	if not _log:
		return {}
	var result := _meta.duplicate()
	result.merge(_log.read())
	return result

## One target per directory; caller supplies a PRIVATE directory, never a path
## obtained from the captured data. No automatic writes, uploads or destructive
## rotation. Only an explicit export replaces this tool's own latest report.
func export_latest(directory: String = "user://") -> Error:
	if not _log:
		return ERR_UNCONFIGURED
	var local := DirAccess.open(directory)
	if not local:
		return ERR_FILE_BAD_PATH
	var tmp := LATEST + ".tmp"
	var file := FileAccess.open(directory.path_join(tmp), FileAccess.WRITE)
	if not file:
		return FileAccess.get_open_error()
	var ok := file.store_string(JSON.stringify(snapshot(), "\t"))
	file.flush()
	var err := file.get_error()
	file.close()
	if not ok or err != OK:
		local.remove(tmp)
		return ERR_FILE_CANT_WRITE
	var result := local.rename(tmp, LATEST)
	if result != OK:
		local.remove(tmp)
	return result

static func clear_latest(directory: String = "user://") -> Error:
	var local := DirAccess.open(directory)
	if not local:
		return ERR_FILE_BAD_PATH
	if local.file_exists(LATEST):
		return local.remove(LATEST)
	return OK

func close() -> void:
	if _log:
		_log.stop()
		OS.remove_logger(_log)
		_log = null
	_meta.clear()
