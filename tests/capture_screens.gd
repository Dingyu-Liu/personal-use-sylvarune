extends SceneTree
var game
func _initialize():
	call_deferred("run")
func run():
	game=load("res://main.tscn").instantiate()
	root.add_child(game);game.transition_enabled=false
	await process_frame
	await process_frame
	await shot("01-camp")
	game.practice=true;game.go("campaign")
	await shot("02-campaign")
	game.enter_stage(0,true)
	await shot("10-prebattle-squad")
	game.launch_prepared()
	await shot("03-battle-preparation")
	game.pick_hero("A1");game.pending_cell=Vector2i(11,7);game.direction=3
	await shot("04-direction-preview")
	game.clear_selection()
	game.sim.start()
	var commands=[["A1",11,7,3],["D1",10,5,2],["H1",8,6,0],["F1",9,7,3],["S1",7,4,0],["W1",10,6,3]]
	for t in range(1600):
		for c in commands:
			var found=false
			for h in game.sim.heroes:
				if h.id==c[0]:found=true
			if not found:
				if game.sim.dp>=game.sim.deploy_cost(c[0]):
					var r=game.sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
					if r.ok: game.sim.set_auto(r.uid,true)
				break
		game.sim.step()
	game.paused=true;game.view.show_routes=false
	await shot("05-live-battle")
	for t in range(9000):
		for c in commands:
			var found=false
			for h in game.sim.heroes:
				if h.id==c[0]:found=true
			if not found and float(game.sim.redeploy.get(c[0],0))<=0:
				if game.sim.dp>=game.sim.deploy_cost(c[0]):
					var r=game.sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
					if r.ok:game.sim.set_auto(r.uid,true)
				break
		game.sim.step();game.sim.drain_events()
		if game.sim.state!="running":break
	game.finish_battle()
	await shot("08-first-stage-result")
	game.selected_roster="F2";game.go("roster")
	await shot("06-roster")
	game.go("codex");game.chapter_tab=4;game.selected_enemy="D7"
	await shot("07-boss-codex")
	var test_path="user://temporary_capture_profile.json"
	game.store=load("res://game/services/progress_store.gd").new(game.content,test_path)
	game.store.start_endless(["A1","F1","D1","W1","H1","S1"])
	game.store.endless_won(18,"")
	game.go("boons")
	await shot("09-boon-interface")
	DirAccess.remove_absolute(test_path)
	game.queue_free();await create_timer(0.2).timeout
	quit()
func shot(name: String):
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var img=root.get_texture().get_image()
	img.save_png("res://docs/screenshots/"+name+".png")
	print("SCREENSHOT ",name)
