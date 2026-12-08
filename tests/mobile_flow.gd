extends SceneTree
var game
var checks=0
var failures=[]
var touch_last={}
class EventProbe extends Node:
	var touches=0
	var drags=0
	var mouse_buttons=0
	var mouse_moves=0
	func _input(event):
		# Keep the user's desktop mouse from moving the injected touch pointer.
		if event is InputEventMouse and event.device!=-1:
			get_viewport().set_input_as_handled();return
		if event is InputEventScreenTouch:touches+=1
		if event is InputEventScreenDrag:drags+=1
		if event is InputEventMouseButton:mouse_buttons+=1
		if event is InputEventMouseMotion:mouse_moves+=1
func _initialize():call_deferred("run")
func check(ok,label):
	checks+=1
	if not ok:failures.append(label);push_error(label)
func frame():
	await process_frame;await process_frame;RenderingServer.force_draw()
func touch(at:Vector2,down:bool,index:int=0,canceled:bool=false):
	var event=InputEventScreenTouch.new()
	event.position=root.get_final_transform()*game.to_global(at);event.index=index;event.pressed=down;event.canceled=canceled
	touch_last[index]=event.position
	Input.parse_input_event(event);Input.flush_buffered_events()
func drag(at:Vector2,index:int=0):
	var event=InputEventScreenDrag.new()
	event.position=root.get_final_transform()*game.to_global(at);event.index=index
	event.relative=event.position-touch_last.get(index,event.position);touch_last[index]=event.position
	Input.parse_input_event(event);Input.flush_buffered_events()
func tap(at:Vector2):
	touch(at,true);touch(at,false)
func bench_point() -> Vector2:
	return game.bench_card_rect(0,maxi(1,game.deployment_queue().size())).get_center()
func run():
	Input.emulate_mouse_from_touch=true
	Input.emulate_touch_from_mouse=false
	var probe=EventProbe.new();root.add_child(probe)
	game=load("res://main.tscn").instantiate();game.touch_controls=true;root.add_child(game)
	game.transition_enabled=false
	await frame()
	var path="user://temporary_mobile_flow.json"
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.locale="en";game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1"]
	game.enter_stage(0,true);await frame()
	tap(Vector2(1200,835));await frame()
	check(game.screen=="battle" and game.sim!=null and game.sim.state=="running","screen touch starts battle through Godot mouse emulation")
	if game.sim==null:
		print("No emulated mouse: ",probe.mouse_buttons," touches ",probe.touches);quit(1);return
	game.paused=true
	var dp=game.sim.dp
	touch(bench_point(),true);drag(Vector2(380,360));await frame()
	check(game.picked=="A1" and game.view.dragging and game.view.pointer.distance_to(Vector2(380,360))<0.1,"screen drag moves deployment ghost")
	var landing=game.view.point(Vector2(11,7))
	drag(landing);touch(landing,false);await frame()
	check(game.drag_phase=="facing" and game.sim.heroes.is_empty() and game.sim.dp==dp,"touch release chooses tile without spending DP")
	touch(landing,true);drag(landing+Vector2(0,-60));touch(landing+Vector2(0,-60),false);await frame()
	check(game.sim.heroes.size()==1 and game.sim.heroes[0].dir==3 and game.sim.dp==dp-11,"second touch drag confirms one north-facing deployment")
	check(not "A1" in game.deployment_queue(),"deployed character remains hidden from bench on mobile")
	tap(landing-Vector2(0,20)*game.view.scale.x);await frame()
	check(game.selected_uid==game.sim.heroes[0].uid,"touch selects deployed defender")
	game.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST);await frame()
	check(game.selected_uid==-1 and not game.quitting,"Android Back dismisses selected defender without exiting battle")
	game.paused=false;game.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST);await frame()
	check(game.paused and not game.quitting,"Android Back pauses running battle")
	game.sim.dp=100;await frame()
	touch(bench_point(),true);drag(Vector2(400,350));touch(Vector2(400,350),false,0,true);await frame()
	check(game.picked=="" and game.sim.heroes.size()==1 and game.sim.dp==100,"system-canceled touch never deploys or spends")
	touch(bench_point(),true);drag(Vector2(400,350));game.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(game.picked=="" and game.paused,"backgrounding clears unfinished drag and pauses")
	touch(Vector2(400,350),false);game.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	game.go("codex");await frame()
	# Use a naturally long boss description so the existing text viewport overflows.
	game.selected_enemy=game.content.enemies.back().id;await frame()
	if game.text_scroll_rects.is_empty():
		for enemy in game.content.enemies:
			game.selected_enemy=enemy.id;await frame()
			if not game.text_scroll_rects.is_empty():break
	check(not game.text_scroll_rects.is_empty(),"long mobile text exposes a scroll area")
	if not game.text_scroll_rects.is_empty():
		var rect:Rect2=game.text_scroll_rects[0];var at=rect.get_center()
		touch(at,true);drag(at-Vector2(0,96));touch(at-Vector2(0,96),false);await frame()
		check(game.detail_scroll>=3,"screen drag scrolls long description without a mouse wheel")
	game.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST);await frame()
	check(game.screen=="camp" and not game.quitting,"Android Back returns from menus to camp")
	game.go("settings");await frame();tap(Vector2(768,655));await frame()
	check(game.locale=="zh","touch changes language to Chinese")
	tap(Vector2(560,655));await frame();check(game.locale=="en","touch changes language to English")
	root.size=Vector2i(1280,720);await frame()
	game.enter_stage(0,true);await frame()
	tap(Vector2(1200,835));await frame()
	check(game.screen=="battle" and game.sim.state=="running","16:9 expanded viewport correctly transforms touch coordinates")
	game.paused=true;await create_timer(0.15).timeout;await frame();root.get_texture().get_image().save_png("res://docs/screenshots/android-16x9-touch.png")
	root.size=Vector2i(1440,648);await frame()
	game.enter_stage(0,true);await frame();tap(Vector2(1200,835));await frame()
	check(game.screen=="battle" and game.sim.state=="running","20:9 expanded viewport correctly transforms touch coordinates")
	game.paused=true;await create_timer(0.15).timeout;await frame();root.get_texture().get_image().save_png("res://docs/screenshots/android-20x9-touch.png")
	check(probe.touches>0 and probe.drags>0 and probe.mouse_buttons>0 and probe.mouse_moves>0,"Godot generated actual emulated mouse events from injected touch events")
	var report={"checks":checks,"failures":failures,"touch_events":probe.touches,"drag_events":probe.drags,"emulated_mouse_buttons":probe.mouse_buttons,"mouse_motion_events":probe.mouse_moves,"method":"Godot macOS GUI with InputEventScreenTouch/ScreenDrag injected via Input.parse_input_event, native mouse emulation, 16:9 and 20:9 expanded viewport transforms; Android Back notification injection; no Android device claim"}
	FileAccess.open("res://tests/mobile_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"));print(JSON.stringify(report))
	DirAccess.remove_absolute(path);game.buttons.clear();game.queue_free();probe.queue_free();await create_timer(0.2).timeout;quit(0 if failures.is_empty()else 1)
