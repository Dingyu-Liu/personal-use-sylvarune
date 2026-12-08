extends SceneTree
var game
func _initialize(): call_deferred("run")
func run():
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await process_frame
	var save_path="user://temporary_hd_capture.json"
	if FileAccess.file_exists(save_path):DirAccess.remove_absolute(save_path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,save_path)
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1","F2","D2","A2","H2"]
	game.locale="en"
	await shot("hd-camp-en")
	game.go("settings");await shot("hd-settings-en")
	game.enter_stage(0,true);await shot("hd-squad-en")
	game.launch_prepared()
	game.mouse=game.view.point(Vector2(11,7))+Vector2(0,-12);game.start_card_drag("A1")
	await shot("hd-drag-character")
	game.finish_card_drag(game.view.point(Vector2(11,7)));game.update_drag_direction(game.view.point(Vector2(11,7))+Vector2(0,-55))
	await shot("hd-drag-facing")
	game.clear_selection()
	for index in [0,5,10,15,20]:
		game.enter_stage(index,true);game.launch_prepared()
		game.sim.dp=100
		for id in ["A1","D1","W1","H1","F1","S1"]:
			for cell in game.sim.valid_deploy_cells(id):
				if cell.x<6 or cell.x>12:continue
				var r=game.sim.deploy(id,cell,0)
				if r.ok:game.sim.set_auto(r.uid,true);break
		game.begin_battle()
		for i in 360:
			game.sim.step()
			for event in game.sim.drain_events(): game.view.receive_event(event)
		game.paused=true;game.view.animation_time=2.7
		await shot("hd-map-"+game.sim.map_data.id)
		if index==5:
			game.picked="";game.view.animation_paused=false
			for frame in 12:
				game.view.animation_time=2.7+frame*0.12
				await shot("hd-marsh-motion-%02d"%frame)
	game.locale="zh";game.go("roster");game.selected_roster="F2";await shot("hd-squad-zh")
	game.locale="en";game.go("codex");game.chapter_tab=4;game.selected_enemy="D7";await shot("hd-codex-en")
	DirAccess.remove_absolute(save_path)
	game.buttons.clear();game.audio.stop_all();game.queue_free()
	await create_timer(0.3).timeout
	quit()
func shot(name: String):
	await process_frame;await process_frame;RenderingServer.force_draw()
	root.get_texture().get_image().save_png("res://docs/screenshots/"+name+".png")
	print("CAPTURE ",name)
