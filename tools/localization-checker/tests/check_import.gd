extends SceneTree


func _initialize() -> void:
	var expected := {
		"en": ["Hello, {player}!", "Shop", "Basket"],
		"ru": ["Привет, {player}!", "Магазин", "Корзина"],
		"kk": ["Сәлем, {player}!", "Дүкен", "Себет"],
	}
	for locale in expected:
		var table := load("res://fixed.%s.translation" % locale) as Translation
		if not table or table.locale != locale:
			push_error("Missing translation table for %s" % locale)
			quit(1)
			return
		var actual := [str(table.get_message("HELLO")), str(table.get_message("SHOP")),
				str(table.get_message("СЕБЕТ"))]
		if actual != expected[locale]:
			push_error("Unexpected import for %s: %s" % [locale, actual])
			quit(1)
			return
	print("PASS: imported translations")
	quit()
