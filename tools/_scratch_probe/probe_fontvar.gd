extends SceneTree

func _init() -> void:
	var fv := FontVariation.new()
	for p in fv.get_property_list():
		var n := String(p.name)
		if n.findn("variation") != -1 or n.findn("weight") != -1 or n.findn("style") != -1 or n.findn("base") != -1:
			print(n)
	quit()
