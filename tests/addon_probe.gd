@tool
extends EditorPlugin

# Invoke the installed menu callbacks in a temporary headless editor project.
func _enter_tree() -> void:
	call_deferred("_exercise")


func _exercise() -> void:
	for plugin in get_tree().root.find_children("*", "EditorPlugin", true, false):
		if plugin.get_script() != load("res://addons/godot_dev_toolkit/plugin.gd"):
			continue
		plugin._check_scenes()
		while plugin.worker.is_started():
			await get_tree().process_frame
		plugin.picker.file_selected.emit("res://translations.csv")
		while plugin.worker.is_started():
			await get_tree().process_frame
		print("Toolkit probe finished")
		get_tree().quit()
		return
	push_error("Installed plugin was not loaded")
	get_tree().quit(1)
