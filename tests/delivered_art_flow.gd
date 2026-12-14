extends SceneTree
# Real desktop Godot rendering of supplied artwork, plus metadata/event checks.
# Presentation fixtures are not balance or Android hardware performance tests.
var game
var checks=0
var failures: Array=[]
var seen: Dictionary={}
var observed_poses: Dictionary={}
var sampled_cells=0
var checked_clips=0
var captured: Array=[]
var probe

class InputProbe extends Node:
	func _input(event):
		if event is InputEventMouse and event.device!=-1:
			get_viewport().set_input_as_handled()

class AnimationBoard extends Node2D:
	var battle_view
	var font: Font
	var mode="allies"
	var items: Array=[]
	func _draw():
		draw_rect(Rect2(0,0,1440,900),Color("142e29"))
		draw_string(font,Vector2(24,35),"DELIVERED ART / "+mode.to_upper(),HORIZONTAL_ALIGNMENT_LEFT,-1,24,Color("dbdfc0"))
		if mode=="actions":
			var states=["idle","walk","attack","skill","hurt","death"]
			for i in states.size():
				var state=states[i]
				draw_string(font,Vector2(16,93+i*130),state,HORIZONTAL_ALIGNMENT_LEFT,-1,17,Color("d9bd7d"))
				for side_index in 2:
					var friendly=side_index==0
					var id="A1" if friendly else "G1"
					var clip=battle_view.animation_clip(id,friendly,state)
					for direction in 4:
						var foot=Vector2(175+side_index*635+direction*142,173+i*130)
						var sample=battle_view.animation_sample(id,friendly,state,direction,float(clip.duration)*.52)
						if sample.is_empty():continue
						draw_texture_rect_region(sample.sheet,Rect2(foot-sample.pivot*.88,sample.cell*.88),sample.source)
						draw_line(foot-Vector2(8,0),foot+Vector2(8,0),Color("8bd9c5"),1)
						draw_line(foot-Vector2(0,5),foot+Vector2(0,5),Color("8bd9c5"),1)
						draw_string(font,foot+Vector2(-30,22),id+" "+["E","S","W","N"][direction]+" "+str(sample.frame),HORIZONTAL_ALIGNMENT_LEFT,-1,12,Color("c9d2b9"))
			return
		var friendly=mode=="allies"
		var columns=9 if friendly else 10
		var width=1440.0/columns
		var height=200.0
		for i in items.size():
			var id=str(items[i]);var clip=battle_view.animation_clip(id,friendly,"idle")
			var foot=Vector2((i%columns+.5)*width,220+int(i/columns)*height)
			var sample=battle_view.animation_sample(id,friendly,"idle",1,.5,true)
			if sample.is_empty():continue
			draw_texture_rect_region(sample.sheet,Rect2(foot-sample.pivot*1.1,sample.cell*1.1),sample.source)
			draw_line(foot-Vector2(9,0),foot+Vector2(9,0),Color("8bd9c5"),1)
			draw_string(font,foot+Vector2(-28,26),id,HORIZONTAL_ALIGNMENT_LEFT,-1,16,Color("e3e4d5"))

func _initialize():call_deferred("run")
func check(ok: bool,label: String):
	checks+=1
	if not ok:failures.append(label);push_error(label)
func frame():
	await process_frame;await process_frame;RenderingServer.force_draw()
func shot(name: String):
	await frame()
	var path="res://docs/screenshots/delivered-"+name+".png"
	root.get_texture().get_image().save_png(path)
	captured.append(path)
func mouse_button(at: Vector2,pressed: bool):
	var event=InputEventMouseButton.new();event.button_index=MOUSE_BUTTON_LEFT;event.pressed=pressed;event.position=game.to_global(at);game._unhandled_input(event)
func mouse_move(at: Vector2):
	var event=InputEventMouseMotion.new();event.position=game.to_global(at);game._unhandled_input(event)
func real_events():
	for event in game.sim.drain_events():
		seen[event.type]=int(seen.get(event.type,0))+1
		game.handle_event(event)
		if event.type in ["attack","enemy_attack"]:
			for unit in game.sim.heroes if event.type=="attack" else game.sim.enemies:
				if unit.pos.distance_to(event.from)<.15 and game.view.actor_poses.has(unit.uid):
					var pose=game.view.actor_poses[unit.uid]
					observed_poses[pose.kind]=int(observed_poses.get(pose.kind,0))+1
		elif event.type in ["skill","hurt"] and game.view.actor_poses.has(event.uid):
			var pose=game.view.actor_poses[event.uid]
			observed_poses[pose.kind]=int(observed_poses.get(pose.kind,0))+1
func verify_unit(id: String,friendly: bool):
	var group="characters" if friendly else "enemies"
	var entry=game.unit_art(id,not friendly)
	check(not entry.is_empty() and entry.side==("ally" if friendly else "enemy"),group+" "+id+" manifest mapping")
	for fullbody in [false,true]:
		var path=game.portrait_image_path(id,not friendly,fullbody)
		var texture=game.portrait_texture(path)
		check(path.begins_with("res://assets/delivered/"+group+"/"+id+"/") and texture!=null,group+" "+id+" supplied "+("portrait" if fullbody else "card")+" loads")
		if texture:
			var source=game.portrait_source(id,not friendly,fullbody)
			check(Rect2(Vector2.ZERO,texture.get_size()).encloses(source) and source.size.x>0 and source.size.y>0 and texture.texture_filter==CanvasItem.TEXTURE_FILTER_NEAREST,group+" "+id+" bounded crop and nearest sampling")
	var meta=game.view.animation_meta(id,friendly)
	for state in meta.states:
		var spec=meta.states[state]
		var clip=game.view.animation_clip(id,friendly,state)
		checked_clips+=1
		check(not clip.is_empty() and clip.path.begins_with("res://assets/delivered/"+group+"/"+id+"/") and clip.frames==int(spec.frames) and clip.sheet.get_size()==Vector2(int(spec.frames)*96,512),group+" "+id+" "+state+" supplied sheet size and frame count")
		check(clip.cell==Vector2(96,128) and clip.pivot==Vector2(48,116) and is_equal_approx(float(clip.duration),float(meta.duration[state])),group+" "+id+" "+state+" foot pivot and duration")
		var image=clip.sheet.get_image()
		var frames=[0,int(spec.frames)/2,int(spec.frames)-1]
		for direction in 4:
			for index in frames:
				var elapsed=(float(index)+.05)/float(spec.frames)*float(clip.duration)
				var sample=game.view.animation_sample(id,friendly,state,direction,elapsed)
				var expected_row=[2,0,1,3][direction]
				var expected_source=Rect2(int(index)*96,expected_row*128,96,128)
				var pixels=image.get_region(Rect2i(expected_source))
				sampled_cells+=1
				check(sample.frame==int(index) and sample.row==expected_row and sample.source==expected_source and pixels.get_used_rect().size.x>0 and pixels.get_used_rect().size.y>0,group+" "+id+" "+state+" direction "+str(direction)+" frame "+str(index))
	if not friendly:
		check(game.view.animation_sample(id,false,"skill",1,.3).state=="attack",id+" missing enemy skill safely uses new attack")
	game.clear_portrait_cache()
	# Keep the asset-wide scan bounded; the gameplay captures warm their own textures.
	game.view.animation_clips.clear();game.view.animation_metadata.clear();game.view.textures.clear()
func board(mode: String,items: Array=[]):
	game.visible=false
	var board_node=AnimationBoard.new();board_node.battle_view=game.view;board_node.font=game.font;board_node.mode=mode;board_node.items=items
	root.add_child(board_node)
	await shot("contact-"+mode)
	root.remove_child(board_node);board_node.free();game.visible=true
func stage_fixture(index: int):
	game.enter_stage(index,true);game.launch_prepared();game.paused=true;game.sim.dp=100
	for id in ["A1","D1","W1","H1","F1","S1"]:
		for cell in game.sim.valid_deploy_cells(id):
			if cell.x<4 or cell.x>12:continue
			var outcome=game.sim.deploy(id,cell,2)
			if outcome.ok:game.sim.set_auto(outcome.uid,true);break
	game.sim.start()
	for i in 400:
		game.sim.step()
		real_events()
		game.view.animation_paused=false;game.view._process(.05)
		if i%30==0:await frame()
	game.paused=true;game.view.animation_time=4.2
	await shot("battle-"+game.sim.map_data.id)
func run():
	probe=InputProbe.new();root.add_child(probe)
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await frame()
	var save_path="user://temporary_delivered_art.json"
	if FileAccess.file_exists(save_path):DirAccess.remove_absolute(save_path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,save_path)
	game.locale="en";game.store.profile.practice_squad=["A1","D1","H1","F1","S1","W1","F2","D2","A2","H2"]
	check(game.art_manifest.characters.size()==18 and game.art_manifest.enemies.size()==35,"all 53 authored units indexed")
	for definition in game.content.roster:verify_unit(definition.id,true)
	for definition in game.content.enemies:verify_unit(definition.id,false)
	check(checked_clips==283 and sampled_cells==3396,"all 283 clips sampled in 4 directions at first/middle/last frames")
	var ally_d1=game.view.animation_sample("D1",true,"idle",1,0)
	var enemy_d1=game.view.animation_sample("D1",false,"idle",1,0)
	check(ally_d1.path!=enemy_d1.path and ally_d1.sheet!=enemy_d1.sheet,"same D1 IDs never share ally/enemy textures")
	await shot("camp-en")
	game.enter_stage(0,true);await shot("squad-en")
	game.go("codex");game.chapter_tab=0;game.selected_enemy="G7";await shot("codex-cave-en")
	game.chapter_tab=4;game.selected_enemy="D7";await shot("codex-rift-en")
	await board("allies",game.art_manifest.characters.keys())
	await board("enemies",game.art_manifest.enemies.keys())
	await board("actions")
	game.enter_stage(0,true);game.launch_prepared();game.paused=true;game.sim.dp=100
	await frame()
	var bench=game.bench_card_rect(0,game.deployment_queue().size()).get_center()
	var landing=game.view.point(Vector2(11,7))
	mouse_button(bench,true);mouse_move(landing);await frame()
	check(game.picked=="A1" and game.view.dragging and game.view.animation_sample("A1",true,"idle",0,0).path.begins_with("res://assets/delivered/characters/A1/"),"drag ghost resolves delivered hero and follows real input")
	await shot("drag-new-sprite")
	mouse_button(landing,false);mouse_button(landing,true);mouse_move(landing+Vector2(0,-65));mouse_button(landing+Vector2(0,-65),false);await frame()
	check(game.sim.heroes.size()==1 and game.sim.heroes[0].dir==3,"new four-direction sprite deploys through drag/facing flow")
	game.view.animation_paused=false;game.view.animation_time=100.0;game.view.animation_playback_rate=1.0
	game.view._process(.125);check(is_equal_approx(game.view.animation_time,100.125),"normal animation speed follows elapsed seconds")
	game.speed=2;game._process(0);check(is_equal_approx(game.view.animation_playback_rate,2.0),"main synchronizes 2x battle animation speed")
	game.view.animation_paused=false;game.view.animation_time=100.0;game.view._process(.125)
	check(is_equal_approx(game.view.animation_time,100.25),"2x animation advances twice as fast")
	game.view.animation_paused=true;var frozen=game.view.animation_time;game.view._process(.2)
	check(is_equal_approx(game.view.animation_time,frozen),"paused battle freezes delivered animations")
	game.speed=1
	# Real battle simulation supplies attack/hurt/skill/death events, never fabricated event labels.
	game.enter_stage(0,true);game.launch_prepared();game.paused=true;game.sim.dp=100
	for fixture in [["A1",11,7,3],["D1",10,5,2],["H1",8,6,0],["F1",9,7,3],["S1",7,4,0],["W1",10,6,3]]:
		var outcome=game.sim.deploy(fixture[0],Vector2i(fixture[1],fixture[2]),fixture[3])
		check(outcome.ok,"combat fixture deploys "+fixture[0])
		if outcome.ok:game.sim.set_auto(outcome.uid,true)
	game.sim.start()
	var walked=false
	for i in 1600:
		game.sim.step();real_events();game.view.animation_paused=false;game.view._process(.05)
		if i%30==0:await frame()
		walked=walked or not game.view.last_moved.is_empty()
	for kind in ["attack","hurt","skill","death"]:check(int(seen.get(kind,0))>0,"real simulation emits "+kind+" with delivered animations")
	for kind in ["attack","hurt","skill"]:check(int(observed_poses.get(kind,0))>0,"real "+kind+" event starts delivered pose")
	check(walked,"real movement updates four-direction walking")
	var hero=game.find_hero("A1")
	check(not hero.is_empty(),"removal fixture hero survived")
	if not hero.is_empty():
		game.sim.retreat(hero.uid);real_events()
		check(not game.view.death_ghosts.is_empty(),"real retreat starts supplied death clip")
		if not game.view.death_ghosts.is_empty():
			var ghost=game.view.death_ghosts.back();game.view.animation_paused=true;var age=ghost.age;game.view._process(.2)
			check(ghost.age==age and is_equal_approx(float(ghost.duration),.7),"authored death duration and pause respected")
			game.view.animation_paused=false;game.view._process(.2);check(ghost.age>age,"resume advances supplied death")
	game.enter_stage(0,true);game.launch_prepared();game.paused=true
	var blocker=game.sim.deploy("D1",Vector2i(1,2),2);check(blocker.ok,"enemy attack fixture deploys")
	game.sim.start()
	for i in 600:
		game.sim.step();real_events();game.view.animation_paused=false;game.view._process(.05)
		if i%30==0:await frame()
	check(int(seen.get("enemy_attack",0))>0,"real enemy attack starts new attack sheet")
	for index in [0,5,10]:await stage_fixture(index)
	var report={"checks":checks,"failures":failures,"units":53,"clips":checked_clips,"sampled_direction_frames":sampled_cells,"combat_events":seen,"observed_poses":observed_poses,"screenshots":captured,"method":"Desktop Godot GUI, source-authored manifest and metadata resolved through actual UI/presentation helpers, real simulation events and input handler. 100 DP render fixtures; no balance or Android device claim."}
	FileAccess.open("res://tests/delivered_art_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"));print(JSON.stringify(report))
	DirAccess.remove_absolute(save_path);game.buttons.clear();if game.audio:game.audio.stop_all()
	game.queue_free();probe.queue_free();await create_timer(.2).timeout;quit(0 if failures.is_empty()else 1)
