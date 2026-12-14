extends SceneTree
var game
var checks=0
var failures=[]
var seen={}
func _initialize():call_deferred("run")
func check(ok,label):
	checks+=1
	if not ok:failures.append(label);push_error(label)
func run():
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await process_frame
	var path="user://temporary_animation_flow.json"
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.store.profile.practice_squad=["A1","D1","H1","F1","S1","W1"]
	game.enter_stage(0,true);game.launch_prepared()
	# A presentation fixture: enough DP to exercise events, not a balance replay.
	game.sim.dp=100
	for c in [["A1",11,7,3],["D1",10,5,2],["H1",8,6,0],["F1",9,7,3],["S1",7,4,0],["W1",10,6,3]]:
		var result=game.sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
		check(result.ok,"fixture deployment "+c[0])
		if result.ok:game.sim.set_auto(result.uid,true)
	game.sim.start();game.paused=true
	# Drive the real simulation and render every fourth tick through the normal view.
	var walked=false
	for tick in 1600:
		game.sim.step()
		for event in game.sim.drain_events():
			seen[event.type]=int(seen.get(event.type,0))+1
			game.handle_event(event)
		if tick%4==0:
			game.view.animation_paused=false
			await process_frame
			if seen.has("attack") and not FileAccess.file_exists("res://docs/screenshots/hd-animation-combat.png"):
				await RenderingServer.frame_post_draw
				root.get_texture().get_image().save_png("res://docs/screenshots/hd-animation-combat.png")
		walked=walked or not game.view.last_moved.is_empty()
	for kind in ["attack","hurt","death","skill"]:
		check(int(seen.get(kind,0))>0,"real combat emits "+kind)
	check(walked,"enemy routes update walking direction")
	var hero=game.find_hero("A1")
	check(not hero.is_empty(),"retreat fixture survives")
	if not hero.is_empty():
		var facing=hero.dir
		game.sim.retreat(hero.uid)
		for event in game.sim.drain_events():game.handle_event(event)
		var ghost=game.view.death_ghosts.back()
		check(ghost.id=="A1" and ghost.dir==facing,"removal preserves actor facing")
		game.view.animation_paused=true
		var age=ghost.age
		game.view._process(0.2)
		check(ghost.age==age,"pause freezes death animation")
		game.view.animation_paused=false;game.view._process(0.2)
		check(ghost.age>age,"resume advances death animation")
	# A lone defender at the entrance ensures enemies reach melee range.
	game.enter_stage(0,true);game.launch_prepared()
	var defender=game.sim.deploy("D1",Vector2i(1,2),2)
	check(defender.ok,"melee fixture deployment")
	game.sim.start();game.paused=true
	var enemy_pose_observed=false
	for tick in 600:
		game.sim.step()
		for event in game.sim.drain_events():
			seen[event.type]=int(seen.get(event.type,0))+1
			game.handle_event(event)
			if event.type=="enemy_attack":
				for enemy in game.sim.enemies:
					if game.view.actor_poses.get(enemy.uid,{}).get("kind","")=="attack":enemy_pose_observed=true
		if tick%4==0:await process_frame
	check(int(seen.get("enemy_attack",0))>0 and enemy_pose_observed,"enemy melee event starts attack animation")
	var report={"checks":checks,"failures":failures,"combat_events":seen,"method":"Actual simulation and Godot GUI frames; 100 DP presentation fixture, not a balance test"}
	FileAccess.open("res://tests/animation_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"));print(JSON.stringify(report))
	DirAccess.remove_absolute(path);game.buttons.clear();game.audio.stop_all();game.queue_free()
	await create_timer(0.2).timeout
	quit(0 if failures.is_empty() else 1)
