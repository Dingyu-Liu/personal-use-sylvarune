extends SceneTree
var game
var checks=0
var failures=[]
func _initialize():call_deferred("run")
func check(ok,label):
	checks+=1
	if not ok: failures.append(label);push_error(label)
func move_to(p:Vector2):
	var event=InputEventMouseMotion.new();event.position=game.to_global(p);game._unhandled_input(event)
func button_at(p:Vector2,pressed:bool,index:int=MOUSE_BUTTON_LEFT):
	var event=InputEventMouseButton.new();event.position=game.to_global(p);event.button_index=index;event.pressed=pressed;game._unhandled_input(event)
func press_key(code):
	var event=InputEventKey.new();event.keycode=code;event.pressed=true;game._unhandled_input(event)
func bench_buttons() -> Array:
	return game.buttons.filter(func(b):return is_equal_approx(b.rect.position.y,game.battle_size().y-122))
func bench_point() -> Vector2:
	return game.bench_card_rect(0,maxi(1,game.deployment_queue().size())).get_center()
func frame():
	await process_frame;await process_frame;RenderingServer.force_draw()
func run():
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await frame()
	var path="user://temporary_input_flow.json"
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.locale="en"
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1"]
	game.enter_stage(0,true);await frame()
	button_at(Vector2(1200,835),true);button_at(Vector2(1200,835),false);await frame()
	check(game.screen=="battle" and game.sim.state=="running","prebattle button enters ready battlefield")
	game.paused=true
	var dp=game.sim.dp
	button_at(bench_point(),true);move_to(Vector2(380,360));await frame()
	check(game.picked=="A1" and game.view.dragging and game.view.pointer==Vector2(380,360),"real event path: character follows pointer")
	root.get_texture().get_image().save_png("res://docs/screenshots/hd-input-drag.png")
	var landing=game.view.point(Vector2(11,7))
	move_to(landing);button_at(landing,false);await frame()
	check(game.drag_phase=="facing" and game.sim.heroes.is_empty() and game.sim.dp==dp,"release chooses tile without spending")
	button_at(landing,true);move_to(landing+Vector2(0,-60));button_at(landing+Vector2(0,-60),false);await frame()
	check(game.sim.heroes.size()==1 and game.sim.heroes[0].dir==3 and game.sim.dp==dp-11,"direction drag releases into a single north deployment")
	check(game.deployment_queue()==["F1","D1","W1","H1","S1"] and bench_buttons().size()==5,"deployed card disappears and remaining cards close the gap")
	root.get_texture().get_image().save_png("res://docs/screenshots/hd-input-deployed.png")
	game.sim.dp=100;await frame()
	button_at(bench_point(),true)
	check(game.picked=="F1","first visible card selects next waiting defender")
	move_to(Vector2(20,200));button_at(Vector2(20,200),false);await frame()
	check(game.sim.heroes.size()==1 and game.sim.dp==100,"invalid card drop does not spend DP")
	press_key(KEY_1)
	check(game.picked=="F1","number shortcuts follow visible waiting cards")
	game.clear_selection()
	button_at(landing-Vector2(0,20)*game.view.scale.x,true);button_at(landing-Vector2(0,20)*game.view.scale.x,false);await frame()
	check(game.selected_uid==game.sim.heroes[0].uid,"deployed defender remains selectable on battlefield")
	button_at(game.battle_dialog_rect().position+Vector2(130,499.5),true);button_at(game.battle_dialog_rect().position+Vector2(130,499.5),false);await frame()
	check(game.sim.heroes.is_empty() and game.deployment_queue()==game.sim.squad and bench_buttons().size()==6,"retreat restores card in original squad order")
	check(float(game.sim.redeploy.get("A1",0))>0,"restored card retains redeployment cooldown")
	press_key(KEY_1)
	check(game.picked=="" and game.sim.heroes.is_empty(),"cooling card cannot deploy early")
	game.sim.redeploy.A1=0;game.sim.dp=100
	press_key(KEY_1);game.pending_cell=Vector2i(11,7);press_key(KEY_ENTER);await frame()
	check(game.sim.heroes.size()==1 and not "A1" in game.deployment_queue(),"redeployment hides the card again")
	game.sim.heroes[0].hp=0;game.sim.step(0.05);await frame()
	check(game.sim.heroes.is_empty() and "A1" in game.deployment_queue() and float(game.sim.redeploy.A1)>0,"defeated defender returns with cooldown")
	game.sim.squad=["A1"];game.sim.redeploy.A1=0;game.sim.dp=100
	press_key(KEY_1);game.pending_cell=Vector2i(11,7);press_key(KEY_ENTER);await frame()
	check(game.deployment_queue().is_empty() and bench_buttons().is_empty(),"all deployed leaves no stale card hitboxes")
	root.get_texture().get_image().save_png("res://docs/screenshots/v121-all-deployed.png")
	press_key(KEY_1);button_at(bench_point(),true);button_at(bench_point(),false)
	check(game.picked=="" and game.selected_uid==-1,"empty bench cannot select hidden defenders")
	game.begin_battle();await frame()
	check(game.sim.state=="running" and not game.paused,"start control begins simulation")
	game.go("settings");await frame()
	button_at(Vector2(768,655),true);button_at(Vector2(768,655),false);await frame()
	check(game.locale=="zh","Chinese settings button")
	button_at(Vector2(560,655),true);button_at(Vector2(560,655),false);await frame()
	check(game.locale=="en","English settings button")
	for h in game.content.roster:
		var short=h.name.split("·")[0]
		var english=game.tr_text(short)
		check(english!=short and game.tr_text(h.name).begins_with(english+" · "),"English full and short name agree for "+h.id)
		game.locale="zh"
		check(game.tr_text(h.name)==h.name,"Chinese name remains unchanged for "+h.id)
		game.locale="en"
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1","F2","D2","A2","H2"]
	game.enter_stage(0,true);game.launch_prepared();game.paused=true;game.sim.dp=100;await frame()
	press_key(KEY_0)
	check(game.picked=="H2","zero shortcut selects the tenth visible card")
	game.enter_stage(0,true);await frame()
	move_to(Vector2(1190,520));button_at(Vector2(1190,520),true,MOUSE_BUTTON_WHEEL_DOWN);await frame()
	check(game.detail_scroll==2,"skill panel scroll input")
	var out={"checks":checks,"failures":failures,"method":"Godot GUI rendering with InputEvent objects passed to the actual input handler; no hardware mouse claim"}
	FileAccess.open("res://tests/input_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(out,"\t"));print(JSON.stringify(out))
	DirAccess.remove_absolute(path);game.audio.stop_all();game.queue_free();await create_timer(0.2).timeout
	quit(0 if failures.is_empty()else 1)
