extends SceneTree


func _initialize() -> void:
	var scene := load("res://main.tscn") as PackedScene
	if scene == null:
		quit(1)
		return
	var swatch := scene.instantiate() as Sprite2D
	var texture := swatch.texture as GradientTexture1D
	var loaded := texture != null and texture.gradient != null
	swatch.free()
	if not loaded or ResourceSaver.save(scene, "res://copy.tscn") != OK:
		quit(1)
		return
	quit(0)
