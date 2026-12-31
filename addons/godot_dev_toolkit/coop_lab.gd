@tool
extends Window

signal run_requested(mode: int, players: int, scene: String, expected: String, redact: bool)

var scenario := OptionButton.new()
var players := OptionButton.new()
var redact := CheckBox.new()
var run_button := Button.new()
var scene := LineEdit.new()
var expected := LineEdit.new()
var adapter_box := VBoxContainer.new()
var status := Label.new()
var output := TextEdit.new()
var report_path := LineEdit.new()
var last_report := ""
var state := "Ready"


func _ready() -> void:
	title = "Coop Tester | Reconnect Lab"
	visible = false
	transient = true
	min_size = Vector2i(560, 490)
	size = Vector2i(680, 540)
	close_requested.connect(hide)
	var margin := MarginContainer.new()
	add_child(margin)
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "top", "right", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 16)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	margin.add_child(box)
	var heading := Label.new()
	heading.text = "Coop Tester  /  Reconnect Lab"
	heading.add_theme_font_size_override("font_size", 22)
	box.add_child(heading)
	var intro := Label.new()
	intro.text = "Start peers → disconnect one client → rejoin → compare state."
	box.add_child(intro)
	scenario.add_item("Bundled demo · healthy reconnect")
	scenario.add_item("Bundled demo · grant a duplicate item (expect FAIL)")
	scenario.add_item("Current project · trusted adapter scene")
	scenario.tooltip_text = "The bundled demo runs in a separate synthetic project."
	_row(box, "Scenario", scenario)
	for n in range(2, 5):
		players.add_item("%d total (1 host + %d client%s)" % [n, n - 1, "" if n == 2 else "s"])
	_row(box, "Peers", players)
	box.add_child(adapter_box)
	scene.placeholder_text = "res://tests/reconnect.tscn"
	expected.placeholder_text = "Optional: res://tests/expected.json"
	_path_row("Adapter", scene, "*.tscn", "Godot scene")
	_path_row("Baseline", expected, "*.json", "Expected state (JSON)")
	adapter_box.hide()
	scenario.item_selected.connect(func(index: int): adapter_box.visible = index == 2)
	redact.text = "Redact snapshot values in the local report"
	redact.button_pressed = true
	box.add_child(redact)
	run_button.text = "Run reconnect test"
	box.add_child(run_button)
	run_button.pressed.connect(func(): run_requested.emit(scenario.selected, players.selected + 2,
			scene.text.strip_edges(), expected.text.strip_edges(), redact.button_pressed))
	status.add_theme_font_size_override("font_size", 18)
	box.add_child(status)
	output.editable = false
	output.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	output.size_flags_vertical = Control.SIZE_EXPAND_FILL
	box.add_child(output)
	report_path.editable = false
	report_path.placeholder_text = "A new local JSON report is written for each completed run."
	_row(box, "Report", report_path)
	set_result("Ready", "Try the healthy demo first, then inject a duplicate to see a real failure.")


func _row(parent: Control, caption: String, control: Control) -> HBoxContainer:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var label := Label.new()
	label.text = caption
	label.custom_minimum_size.x = 76
	row.add_child(label)
	control.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(control)
	return row


func _path_row(caption: String, field: LineEdit, glob: String, desc: String) -> void:
	var row := _row(adapter_box, caption, field)
	var browse := Button.new()
	browse.text = "Choose…"
	row.add_child(browse)
	var picker := EditorFileDialog.new()
	picker.file_mode = EditorFileDialog.FILE_MODE_OPEN_FILE
	picker.access = EditorFileDialog.ACCESS_RESOURCES
	for ext in glob.split(","):
		picker.add_filter(ext, desc)
	add_child(picker)
	picker.file_selected.connect(func(path: String): field.text = path)
	browse.pressed.connect(func(): picker.popup_centered_ratio(0.6))


func set_result(next_state: String, message: String, path := "") -> void:
	state = next_state
	status.text = next_state
	output.text = message
	last_report = path
	report_path.text = path
	run_button.disabled = next_state == "Running"
