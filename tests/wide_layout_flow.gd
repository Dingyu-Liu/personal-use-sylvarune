extends SceneTree
# Desktop-rendered regression for Android landscape coordinates and modal input.
# Touches pass through Godot's real touch-to-mouse emulation, including the
# viewport transform and the centered menu's Node2D transform.
var game
var checks = 0
var failures: Array = []
var touch_last: Dictionary = {}
var layouts: Array = []

class EventProbe extends Node:
	var touches = 0
	var drags = 0
	var mouse_buttons = 0
	var mouse_moves = 0
	func _input(event):
		if event is InputEventMouse and event.device != -1:
			get_viewport().set_input_as_handled()
			return
		if event is InputEventScreenTouch: touches += 1
		if event is InputEventScreenDrag: drags += 1
		if event is InputEventMouseButton: mouse_buttons += 1
		if event is InputEventMouseMotion: mouse_moves += 1

func _initialize(): call_deferred("run")

func check(ok: bool, label: String):
	checks += 1
	if not ok:
		failures.append(label)
		push_error(label)

func frame():
	await process_frame
	await process_frame
	RenderingServer.force_draw()

func touch(at: Vector2, down: bool, index: int = 0):
	var event = InputEventScreenTouch.new()
	event.position = root.get_final_transform() * game.to_global(at)
	event.index = index
	event.pressed = down
	touch_last[index] = event.position
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func drag(at: Vector2, index: int = 0):
	var event = InputEventScreenDrag.new()
	event.position = root.get_final_transform() * game.to_global(at)
	event.index = index
	event.relative = event.position - touch_last.get(index, event.position)
	touch_last[index] = event.position
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func tap(at: Vector2):
	touch(at, true)
	touch(at, false)

func screenshot(filename: String) -> Image:
	await frame()
	var image = root.get_texture().get_image()
	image.save_png("res://docs/screenshots/" + filename)
	return image

func verify_grid(label: String):
	var fitted: Rect2 = game.view.fitted_map_rect()
	var field: Rect2 = game.battle_field_rect()
	var fitted_inside = field.grow(0.2).encloses(fitted)
	var cells_inside = true
	var roundtrip = true
	for y in 11:
		for x in 15:
			var cell = Vector2i(x, y)
			var p: Vector2 = game.view.point(Vector2(cell))
			cells_inside = cells_inside and field.has_point(p) and fitted.has_point(p)
			roundtrip = roundtrip and game.view.screen_to_cell(p) == cell and game.view.contains_screen_point(p)
	check(fitted_inside and cells_inside, label + ": entire grid fits between HUD and bench")
	check(roundtrip, label + ": all 165 cell centers round-trip through display transform")
	check(is_equal_approx(game.view.scale.x, game.view.scale.y), label + ": map keeps its proportions")
	var outside = fitted.position - Vector2(10, 10)
	check(not game.view.contains_screen_point(outside), label + ": environmental extension is not a deployment cell")

func verify_edge_pixels(image: Image, label: String):
	# A fixed-aspect viewport would produce black vertical bars in these samples.
	# The environment fill is deliberately dark, so reject black, not dark colors.
	var visible = true
	for x in [2, image.get_width() - 3]:
		for frac in [0.3, 0.5, 0.7]:
			var pixel = image.get_pixel(x, int(image.get_height() * frac))
			visible = visible and maxf(pixel.r, maxf(pixel.g, pixel.b)) > 0.025
	check(visible, label + ": both physical screen edges contain rendered environment")

func run():
	Input.emulate_mouse_from_touch = true
	Input.emulate_touch_from_mouse = false
	var probe = EventProbe.new()
	root.add_child(probe)
	game = load("res://main.tscn").instantiate()
	game.touch_controls = true
	root.add_child(game)
	game.transition_enabled = false
	await frame()
	var path = "user://temporary_wide_layout_flow.json"
	if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	game.store = load("res://game/services/progress_store.gd").new(game.content, path)
	game.locale = "en"
	game.store.profile.practice_squad = ["A1", "F1", "D1", "W1", "H1", "S1"]
	var cases = [
		{"name": "16x9", "size": Vector2i(1280, 720), "stage": 0},
		{"name": "20x9", "size": Vector2i(1440, 648), "stage": 7},
		{"name": "4x3", "size": Vector2i(1024, 768), "stage": 12},
	]
	for sample in cases:
		var label: String = sample.name
		root.size = sample.size
		await create_timer(0.15).timeout
		await frame()
		game.enter_stage(sample.stage, true)
		await frame()
		var viewport: Vector2 = root.get_visible_rect().size
		check(game.position.distance_to((viewport - Vector2(1440, 900)) * 0.5) < 0.2, label + ": preparation screen is centered")
		tap(Vector2(1200, 835))
		await frame()
		check(game.screen == "battle" and game.sim != null and game.sim.state == "running", label + ": centered prebattle Start responds to native touch")
		if game.sim == null:
			failures.append("Cannot continue without a battle")
			break
		game.paused = true
		await frame()
		check(game.position.distance_to(Vector2.ZERO) < 0.1, label + ": battle uses the expanded viewport origin")
		check(game.battle_size().distance_to(viewport) < 0.1, label + ": battlefield layout fills logical viewport")
		var physical_origin: Vector2 = root.get_final_transform() * Vector2.ZERO
		var physical_end: Vector2 = root.get_final_transform() * viewport
		check(physical_origin.length() < 1 and physical_end.distance_to(Vector2(root.size)) < 2, label + ": viewport reaches physical edges without letterboxing")
		check(not game.briefing_open, label + ": battle starts without permanent briefing panel")
		verify_grid(label)
		var waiting: Array = game.deployment_queue()
		var card: Rect2 = game.bench_card_rect(0, waiting.size())
		var cells: Array = game.sim.valid_deploy_cells("A1")
		cells.sort_custom(func(a, b): return a.x > b.x or (a.x == b.x and a.y > b.y))
		check(not cells.is_empty(), label + ": available ranged deployment tile")
		if cells.is_empty(): continue
		var landing: Vector2 = game.view.point(Vector2(cells[0]))
		game.sim.dp = 100
		var cost = game.sim.deploy_cost("A1")
		touch(card.get_center(), true)
		drag(landing)
		await frame()
		check(game.picked == "A1" and game.view.dragging and game.view.pointer.distance_to(landing) < 0.2, label + ": defender follows touch to an edge tile")
		touch(landing, false)
		await frame()
		check(game.pending_cell == cells[0] and game.drag_phase == "facing" and game.sim.heroes.is_empty() and game.sim.dp == 100, label + ": drop selects transformed edge tile without spending")
		touch(landing, true)
		drag(landing + Vector2(0, -70))
		touch(landing + Vector2(0, -70), false)
		await frame()
		check(game.sim.heroes.size() == 1 and game.sim.heroes[0].dir == 3 and game.sim.dp == 100 - cost, label + ": second touch drag deploys north exactly once")
		check(not "A1" in game.deployment_queue(), label + ": deployed defender stays out of the bench")
		tap(landing - Vector2(0, 20) * game.view.scale.x)
		await frame()
		check(game.selected_uid >= 0, label + ": transformed defender remains touch-selectable")
		game.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
		await frame()
		check(game.selected_uid == -1, label + ": Android Back dismisses defender details")
		game.paused = false
		await frame()
		tap(game.briefing_button_rect().get_center())
		await frame()
		check(game.briefing_open, label + ": top-left briefing button opens the modal")
		var stopped_at = game.sim.time
		await create_timer(0.2).timeout
		await frame()
		check(is_equal_approx(game.sim.time, stopped_at), label + ": open briefing freezes combat")
		var before_count = game.sim.heroes.size()
		tap(game.bench_card_rect(0, game.deployment_queue().size()).get_center())
		tap(landing)
		await frame()
		check(game.briefing_open and game.picked == "" and game.selected_uid == -1 and game.sim.heroes.size() == before_count, label + ": briefing prevents input reaching cards and field")
		if label == "20x9": await screenshot("android-wide-20x9-briefing.png")
		tap(game.briefing_close_rect().get_center())
		await frame()
		check(not game.briefing_open and not game.paused, label + ": Close restores previously running combat")
		game.paused = true
		tap(game.briefing_button_rect().get_center())
		await frame()
		tap(game.briefing_close_rect().get_center())
		await frame()
		check(not game.briefing_open and game.paused, label + ": Close preserves an existing pause")
		game.paused = false
		tap(game.briefing_button_rect().get_center())
		await frame()
		game.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
		await frame()
		check(not game.briefing_open and not game.paused and not game.quitting, label + ": Android Back closes briefing and returns to battle")
		game.paused = true
		await frame()
		var image: Image = await screenshot("android-wide-" + label + "-battle.png")
		verify_edge_pixels(image, label)
		layouts.append({"ratio": label, "physical": [root.size.x, root.size.y], "logical": [viewport.x, viewport.y], "map_rect": str(game.view.fitted_map_rect()), "stage": game.battle_stage.id, "cell": str(cells[0]), "screenshot": "docs/screenshots/android-wide-" + label + "-battle.png"})
		game.go("camp")
		await frame()
		check(game.position.distance_to((viewport - Vector2(1440, 900)) * 0.5) < 0.2, label + ": returning to camp restores centered menu")
		game.go("settings")
		await frame()
		tap(Vector2(768, 655))
		await frame()
		check(game.locale == "zh", label + ": centered settings retain Chinese touch target")
		tap(Vector2(560, 655))
		await frame()
		check(game.locale == "en", label + ": centered settings retain English touch target")
	check(probe.touches > 0 and probe.drags > 0 and probe.mouse_buttons > 0 and probe.mouse_moves > 0, "native touch injection generated real emulated mouse events")
	var report = {"checks": checks, "failures": failures, "layouts": layouts, "touch_events": probe.touches, "drag_events": probe.drags, "emulated_mouse_buttons": probe.mouse_buttons, "method": "Godot desktop GUI at 16:9, 20:9, and 4:3. Input.parse_input_event injects ScreenTouch/ScreenDrag through native mouse emulation and full viewport/menu transforms. Android Back notification injected. Pixel edge sampling and screenshots verify rendered fill. No Android device validation claim."}
	FileAccess.open("res://tests/wide_layout_flow_results.json", FileAccess.WRITE).store_string(JSON.stringify(report, "\t"))
	print(JSON.stringify(report))
	if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	game.buttons.clear()
	if game.audio: game.audio.stop_all()
	game.queue_free()
	probe.queue_free()
	await create_timer(0.2).timeout
	quit(0 if failures.is_empty() else 1)
