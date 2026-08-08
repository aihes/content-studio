extends Node3D

const PACK := "res://assets/gamified-starter"
const SAMPLE_FRAMES := 90

var player_holder: Node3D
var enemy_holder: Node3D
var effect_rect: TextureRect
var target_rect: TextureRect
var status_label: Label
var effect_frames: Array[Texture2D] = []


func _ready() -> void:
	build_world()
	build_stage()
	build_hud()
	load_effect_frames()
	play_confirmation()


func build_world() -> void:
	var environment := WorldEnvironment.new()
	var settings := Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color("07111e")
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color("7fb4dc")
	settings.ambient_light_energy = 0.55
	settings.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.environment = settings
	add_child(environment)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-54, -32, 0)
	key.light_color = Color("d7edff")
	key.light_energy = 1.6
	key.shadow_enabled = true
	add_child(key)

	var rim := OmniLight3D.new()
	rim.position = Vector3(-2.5, 2.8, 2.5)
	rim.light_color = Color("55e3ff")
	rim.light_energy = 5.0
	rim.omni_range = 9.0
	add_child(rim)

	var camera := Camera3D.new()
	camera.position = Vector3(7.2, 4.6, 8.8)
	camera.fov = 46.0
	add_child(camera)
	camera.look_at(Vector3(0, 0.5, 0), Vector3.UP)


func build_stage() -> void:
	var room := instantiate_scene(PACK + "/3d/environment/room-small.glb")
	if room != null:
		add_child(room)
		normalize_model(room, Vector3(0, -0.5, -0.7), 9.5)

	player_holder = instantiate_scene(PACK + "/3d/characters/female-mannequin.glb")
	if player_holder != null:
		add_child(player_holder)
		normalize_model(player_holder, Vector3(-1.15, 0.05, 0.6), 2.2)
		apply_material(player_holder, Color("55e3ff"))

	enemy_holder = instantiate_scene(PACK + "/3d/characters/female-mannequin.glb")
	if enemy_holder != null:
		add_child(enemy_holder)
		normalize_model(enemy_holder, Vector3(1.35, 0.0, -0.15), 2.05)
		enemy_holder.rotation_degrees.y = -24.0
		apply_material(enemy_holder, Color("ff5470"))

	var library := instantiate_scene(PACK + "/3d/animations/ual2-standard.glb")
	if library != null:
		library.visible = false
		add_child(library)


func instantiate_scene(path: String) -> Node3D:
	var packed := load(path) as PackedScene
	if packed == null:
		push_error("Cannot load bundled scene: " + path)
		return null
	return packed.instantiate() as Node3D


func model_bounds(root: Node3D) -> AABB:
	var bounds := AABB()
	var initialized := false
	for descendant in root.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := descendant as MeshInstance3D
		if mesh_instance.mesh == null:
			continue
		var transformed: AABB = mesh_instance.global_transform * mesh_instance.mesh.get_aabb()
		if initialized:
			bounds = bounds.merge(transformed)
		else:
			bounds = transformed
			initialized = true
	return bounds


func normalize_model(model: Node3D, target_center: Vector3, target_size: float) -> void:
	var bounds := model_bounds(model)
	var largest: float = maxf(bounds.size.x, maxf(bounds.size.y, bounds.size.z))
	if largest <= 0.0001:
		return
	var factor: float = target_size / largest
	model.scale = Vector3.ONE * factor
	model.position = target_center - bounds.get_center() * factor


func apply_material(root: Node3D, color: Color) -> void:
	for descendant in root.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := descendant as MeshInstance3D
		var material := StandardMaterial3D.new()
		material.albedo_color = color
		material.metallic = 0.12
		material.roughness = 0.48
		mesh_instance.material_override = material


func texture_rect(path: String, position: Vector2, size: Vector2) -> TextureRect:
	var rect := TextureRect.new()
	rect.texture = load(path) as Texture2D
	rect.position = position
	rect.size = size
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	return rect


func build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)

	var shade := ColorRect.new()
	shade.position = Vector2(0, 270)
	shade.size = Vector2(640, 90)
	shade.color = Color(0.01, 0.03, 0.06, 0.82)
	layer.add_child(shade)

	layer.add_child(texture_rect(PACK + "/ui/hud-panel.png", Vector2(16, 14), Vector2(230, 68)))
	layer.add_child(texture_rect(PACK + "/ui/health-bar.png", Vector2(30, 31), Vector2(175, 30)))
	layer.add_child(texture_rect(PACK + "/ui/crosshair.png", Vector2(296, 155), Vector2(48, 48)))
	layer.add_child(texture_rect(PACK + "/ui/quest-button.png", Vector2(492, 20), Vector2(125, 58)))
	layer.add_child(texture_rect(PACK + "/ui/reward-trophy.png", Vector2(528, 282), Vector2(68, 60)))

	target_rect = texture_rect(PACK + "/ui/quest-target.png", Vector2(430, 125), Vector2(72, 72))
	layer.add_child(target_rect)

	effect_rect = TextureRect.new()
	effect_rect.position = Vector2(414, 112)
	effect_rect.size = Vector2(110, 110)
	effect_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	effect_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	layer.add_child(effect_rect)

	var title := Label.new()
	title.position = Vector2(28, 286)
	title.text = "EVIDENCE CRYSTAL  ·  STARTER PACK"
	title.add_theme_font_size_override("font_size", 18)
	title.add_theme_color_override("font_color", Color("d9f7ff"))
	layer.add_child(title)

	status_label = Label.new()
	status_label.position = Vector2(29, 318)
	status_label.text = "PLAYER READY  ·  QUEST 01"
	status_label.add_theme_font_size_override("font_size", 12)
	status_label.add_theme_color_override("font_color", Color("55e3ff"))
	layer.add_child(status_label)


func load_effect_frames() -> void:
	for index in range(9):
		var texture := load(PACK + "/effects/flash/flash%02d.png" % index) as Texture2D
		if texture != null:
			effect_frames.append(texture)


func play_confirmation() -> void:
	var player := AudioStreamPlayer.new()
	player.stream = load(PACK + "/audio/confirmation_001.ogg") as AudioStream
	add_child(player)
	player.play()


func _process(_delta: float) -> void:
	var frame := Engine.get_process_frames()
	if player_holder != null:
		player_holder.rotation_degrees.y = sin(frame * 0.055) * 8.0 + 12.0
	if enemy_holder != null:
		enemy_holder.position.y += sin(frame * 0.12) * 0.0008
	if target_rect != null:
		target_rect.modulate.a = 0.65 + 0.35 * sin(frame * 0.14)
	if not effect_frames.is_empty():
		effect_rect.texture = effect_frames[int(frame / 3) % effect_frames.size()]
	if status_label != null and frame > SAMPLE_FRAMES / 2:
		status_label.text = "EVIDENCE COLLECTED  ·  GATE OPEN"
