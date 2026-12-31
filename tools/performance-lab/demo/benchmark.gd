extends Node

var positions := PackedInt32Array()
var frames_us: Array[int] = []
var previous_us := 0
var warmup: int
var samples: int
var delay_ms: int


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		push_error("Launch the fixture with performance_lab.py run")
		get_tree().quit(2)
		return
	warmup = int(args[0])
	samples = int(args[1])
	delay_ms = int(args[2])
	positions.resize(4096)


func _process(_delta: float) -> void:
	# Fixed simulation delta hides real stalls. Time consecutive frame starts instead.
	var now := Time.get_ticks_usec()
	if previous_us != 0:
		if warmup > 0:
			warmup -= 1
		else:
			frames_us.append(now - previous_us)
	previous_us = now
	if frames_us.size() == samples:
		print("PERF_LAB ", JSON.stringify({
			"engine": Engine.get_version_info().string,
			"os": OS.get_name(),
			"arch": Engine.get_architecture_name(),
			"display": DisplayServer.get_name(),
			"frames_us": frames_us,
		}))
		get_tree().quit()
		return
	for i in positions.size():
		positions[i] = (positions[i] + 1 + i % 17) % 4096
	if delay_ms > 0:
		OS.delay_msec(delay_ms)
