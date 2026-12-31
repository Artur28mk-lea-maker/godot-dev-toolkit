@tool
extends EditorPlugin

func _enter_tree() -> void:
	call_deferred("_exercise")


func _exercise() -> void:
	for plugin in get_tree().root.find_children("*", "EditorPlugin", true, false):
		if plugin.get_script() != load("res://addons/godot_dev_toolkit/plugin.gd"):
			continue
		plugin._open_coop()
		var dialog = plugin.lab
		if not dialog.visible or not dialog.redact.button_pressed:
			break
		for test in [[0, 2, "PASS"], [1, 4, "FAIL"], [2, 2, "ERROR"]]:
			dialog.scenario.select(test[0])
			dialog.scenario.item_selected.emit(test[0])
			dialog.players.select(test[1] - 2)
			dialog.run_button.pressed.emit()
			while plugin.worker.is_started():
				await get_tree().process_frame
			print("COOP_EDITOR ", dialog.scenario.get_item_text(test[0]), " [", test[1], " peers]: ", dialog.state, " | ", dialog.output.text)
			if dialog.state != test[2]:
				get_tree().quit(1)
				return
			if test[0] != 2 and not FileAccess.file_exists(dialog.last_report):
				get_tree().quit(1)
				return
		if OS.has_environment("GDT_TEST_ADAPTER"):
			dialog.scene.text = "res://fixture.tscn"
			dialog.expected.text = "res://expected.json"
			dialog.run_button.pressed.emit()
			while plugin.worker.is_started():
				await get_tree().process_frame
			print("COOP_EDITOR adapter: ", dialog.state, " | ", dialog.output.text)
			if dialog.state != "PASS":
				get_tree().quit(1)
				return
		print("COOP_EDITOR probe finished")
		get_tree().quit()
		return
	push_error("Coop Tester was not enabled or dialog did not open")
	get_tree().quit(1)
