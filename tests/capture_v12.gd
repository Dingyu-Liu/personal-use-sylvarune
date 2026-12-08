extends SceneTree
var game
func _initialize():call_deferred("run")
func run():
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await process_frame
	var path="user://temporary_v12_capture.json"
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1"]
	game.locale="en"
	var failures=[]
	for i in 25:
		game.enter_stage(i,true);game.launch_prepared()
		await process_frame;await process_frame;RenderingServer.force_draw()
		if not game.view.has_hd_map or not str(game.view.scene_render.resource_path).contains("/levels/"+game.battle_stage.id+"/"):failures.append(game.battle_stage.id)
		if i in [8,13,23,24]:root.get_texture().get_image().save_png("res://docs/screenshots/v12-battle-"+game.battle_stage.id+".png")
	game.enter_stage(24,true);await process_frame;await process_frame;RenderingServer.force_draw()
	root.get_texture().get_image().save_png("res://docs/screenshots/v12-final-stage-preview.png")
	var report={"stage_backgrounds_loaded":25,"failures":failures,"method":"Each stage loaded in actual Godot GUI; displayed map texture path verified against stage ID"}
	FileAccess.open("res://tests/stage_render_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"));print(JSON.stringify(report))
	DirAccess.remove_absolute(path);game.buttons.clear();game.queue_free();await create_timer(0.2).timeout;quit(0 if failures.is_empty()else 1)
