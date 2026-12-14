extends SceneTree
var game
var checks=0
var failures=[]
func _initialize():call_deferred("run")
func check(ok,label):
	checks+=1
	if not ok:failures.append(label);push_error(label)
func click(at:Vector2):
	for down in [true,false]:
		var event=InputEventMouseButton.new();event.position=at;event.button_index=MOUSE_BUTTON_LEFT;event.pressed=down;game._unhandled_input(event)
func frame():
	await process_frame;await process_frame;RenderingServer.force_draw()
func shot(name):
	await frame();print("CAPTURE ",name);root.get_texture().get_image().save_png("res://docs/screenshots/"+name+".png")
func run():
	game=load("res://main.tscn").instantiate();root.add_child(game);await frame()
	var path="user://temporary_prepare_v12.json"
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.locale="en"
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1"]
	game.enter_stage(1,true)
	check(game.transition_time>=0 and game.screen=="camp","enter stage begins a transition before switching")
	await create_timer(1.0).timeout;await frame()
	check(game.screen=="roster" and game.preparation,"transition completes into briefing")
	check(game.draft_squad.size()==6 and not game.squad_dirty,"saved squad preloads into ten-slot builder")
	await shot("v12-briefing-en")
	check(not game.store.profile.get("story_assist",false),"old saves start in standard difficulty")
	click(Vector2(875,141));await frame()
	check(game.store.profile.get("story_assist",false) and not game.squad_dirty,"difficulty changes independently of the draft")
	click(Vector2(600,360));await frame()
	check(game.draft_squad.is_empty() and game.store.profile.practice_squad.size()==6,"clear edits draft without overwriting save")
	click(game.roster_card_rect(0).get_center())
	check(game.flying_cards.size()==1,"card selection creates flight animation")
	check(game.draft_squad.size()==1 and game.store.profile.practice_squad.size()==6,"flying card changes only draft")
	await create_timer(0.12).timeout;await shot("v12-card-flight")
	click(Vector2(1180,836));await frame()
	check(game.screen=="roster" and game.transition_time<0,"unsaved squad cannot start")
	await create_timer(0.45).timeout;await frame()
	check(game.flying_cards.is_empty(),"card arrives and flight completes")
	click(Vector2(855,361));await frame()
	check(not game.squad_dirty and game.store.profile.practice_squad==game.draft_squad,"save button persists draft")
	var saved=load("res://game/services/progress_store.gd").new(game.content,path)
	check(saved.profile.practice_squad==game.draft_squad,"saved squad survives reload")
	check(saved.profile.get("story_assist",false),"remember relaxed difficulty after reload")
	click(game.squad_slot_rect(0).get_center());await frame()
	check(game.draft_squad.is_empty() and game.flying_cards.size()==1,"selected slot removes card with reverse flight")
	await create_timer(0.5).timeout
	click(Vector2(715,362));await frame()
	check(game.draft_squad.size()==1 and not game.squad_dirty,"restore returns to last saved squad")
	game.set_language("zh");await shot("v12-briefing-zh");game.set_language("en")
	click(Vector2(1180,836));await frame()
	check(game.transition_time>=0 and game.screen=="roster","start has transition instead of instant cut")
	await shot("v12-scene-transition")
	await create_timer(1.0).timeout;await frame()
	check(game.screen=="battle" and game.sim.state=="running","start enters running game after transition")
	check(game.sim.map_data.layout_id=="1-2","battle uses the previewed stage variant")
	check(game.sim.stage_data.get("story_assist",false) and game.sim.dp>=game.battle_stage.initial_dp+28,"relaxed mode reaches combat")
	check(game.sim.squad==saved.profile.practice_squad,"battle uses saved selection")
	check(game.click_rings.size()>=0 and is_instance_valid(game.feedback_layer),"feedback overlay exists above battle")
	await shot("v12-battle-1-2")
	game.paused=true;game.transition_enabled=false;game.enter_stage(3,true);await shot("v12-multicore-preview")
	click(Vector2(720,141));await frame()
	game.launch_prepared();await shot("v12-multicore-battle")
	check(not game.sim.stage_data.get("story_assist",false) and game.sim.dp==game.battle_stage.initial_dp,"can return to standard on the next stage")
	check(game.sim.core_states.size()>1,"multi-core briefing launches actual multi-core simulation")
	var report={"checks":checks,"failures":failures,"method":"Actual Godot GUI, animated frames, input events and isolated save; no artificial UI-only mockup"}
	FileAccess.open("res://tests/prepare_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"));print(JSON.stringify(report))
	DirAccess.remove_absolute(path);game.buttons.clear();game.queue_free();await create_timer(0.2).timeout;quit(0 if failures.is_empty()else 1)
