extends SceneTree
var game
var checks=0
var failures: Array=[]
var touch_last=Vector2.ZERO
func _initialize():call_deferred("run")
func check(ok: bool,label: String):
	checks+=1
	if not ok:failures.append(label);push_error(label)
func frame():
	await process_frame
	await process_frame
	RenderingServer.force_draw()
func tap(at: Vector2):
	for down in [true,false]:
		var e=InputEventMouseButton.new();e.position=root.get_final_transform()*game.to_global(at);e.button_index=MOUSE_BUTTON_LEFT;e.pressed=down
		Input.parse_input_event(e);Input.flush_buffered_events()
func key(code):
	var e=InputEventKey.new();e.keycode=code;e.pressed=true;Input.parse_input_event(e);Input.flush_buffered_events()
func touch(at: Vector2,down: bool):
	var e=InputEventScreenTouch.new();e.position=root.get_final_transform()*game.to_global(at);e.index=0;e.pressed=down;touch_last=e.position
	Input.parse_input_event(e);Input.flush_buffered_events()
func drag(at: Vector2):
	var e=InputEventScreenDrag.new();e.position=root.get_final_transform()*game.to_global(at);e.index=0;e.relative=e.position-touch_last;touch_last=e.position
	Input.parse_input_event(e);Input.flush_buffered_events()
func shot(name):
	await frame();root.get_texture().get_image().save_png("res://docs/screenshots/"+name+".png")
func run():
	Input.emulate_mouse_from_touch=true
	Input.emulate_touch_from_mouse=true
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await frame()
	var path="user://temporary_archive_flow.json"
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1"]
	var before=JSON.stringify(game.store.profile)
	game.locale="en"
	await shot("v140-camp-en")
	tap(Vector2(210,606));await frame()
	check(game.screen=="characters","camp character button navigates")
	await shot("v140-characters-en")
	var count=0
	for lang in ["en","zh"]:
		game.locale=lang
		for id in game.archives.data(game).characters:
			game.archives.open_character(id)
			for tab in 3:
				game.archives.select_tab(tab);await frame()
				check(game.archives.scroll.visible and game.archives.prose.get_parsed_text().length()>80,"full character text "+lang+id+str(tab))
				var bar=game.archives.scroll.get_v_scroll_bar()
				check(bar.max_value>bar.page,"long character text can scroll "+lang+id+str(tab))
				game.archives.scroll.scroll_vertical=int(bar.max_value);await frame()
				check(game.archives.scroll.scroll_vertical>0,"end of character text reachable "+lang+id+str(tab))
			count+=1
		check(game.store.profile.unlocked.size()==6,"locked reading does not recruit "+lang)
	game.locale="en";game.archives.open_character("S3");game.archives.select_tab(1);await frame()
	await shot("v140-character-story-en")
	key(KEY_ESCAPE);await frame();check(game.archives.selected_character=="" and not game.archives.scroll.visible,"Escape closes character detail")
	game.go("camp");await frame();tap(Vector2(535,607));await frame()
	check(game.screen=="stories","camp story button navigates")
	await shot("v140-stories-en")
	for lang in ["en","zh"]:
		game.locale=lang
		for article in ["world","synopsis","prologue","epilogue","timeline"]:
			game.archives.open_article(article);await frame()
			check(game.archives.prose.get_parsed_text().length()>100 and game.archives.scroll.visible,"complete article "+lang+article)
		for i in 5:
			for section in ["body","dialogue","stages"]:
				game.archives.open_article("chapter:"+str(i));game.archives.chapter_section=section;await frame()
				check(game.archives.scroll.visible==(section!="stages"),"chapter view "+lang+str(i)+section)
		for id in game.archives.data(game).stages:
			game.archives.open_article("stage:"+id);await frame()
			check(game.archives.reader_source.contains(str(game.archives.data(game).stages[id].body)),"full per-stage reading "+lang+id)
	game.locale="en";game.archives.open_article("chapter:4");await shot("v140-chapter-en")
	game.locale="zh";game.archives.open_article("world");await shot("v140-world-zh")
	check(JSON.stringify(game.store.profile)==before,"archives leave progress, stars, unlocks and squads unchanged")
	# Native ScrollContainer receives physical viewport coordinates, including centered wide menus.
	root.size=Vector2i(1440,648);await create_timer(.15).timeout;await frame()
	game.locale="en";game.archives.open_article("world");await frame()
	var area: Rect2=game.archives.reader_rect
	var wheel=InputEventMouseButton.new();wheel.position=root.get_final_transform()*game.to_global(area.get_center());wheel.button_index=MOUSE_BUTTON_WHEEL_DOWN;wheel.pressed=true
	Input.parse_input_event(wheel);Input.flush_buffered_events();await frame()
	check(game.archives.scroll.scroll_vertical>0,"native mouse wheel scrolls long article")
	game.archives.scroll.scroll_vertical=0;await frame()
	touch(area.position+Vector2(400,410),true);await frame()
	for n in 8:
		drag(area.position+Vector2(400,390-n*28));await frame()
	touch(area.position+Vector2(400,180),false);await frame()
	check(game.archives.scroll.scroll_vertical>0,"native touch drag scrolls long article")
	game.archives.back_to_stories();await frame();check(not game.archives.scroll.visible,"story index hides native reader")
	game.enter_stage(24,true);game.launch_prepared();game.begin_battle();await frame()
	tap(game.story_button_rect().get_center());await frame()
	check(game.story_open and game.battle_has_modal(),"battle story button opens modal")
	var stopped=game.sim.time;await create_timer(.2).timeout;await frame()
	check(is_equal_approx(game.sim.time,stopped),"reading freezes combat")
	check(game.archives.reader_source.contains(game.archives.data(game).stages['5-5'].dialogue),"whole battle dialogue is immediately available")
	key(KEY_SPACE);key(KEY_TAB);await frame()
	check(not game.paused and game.speed==1,"battle shortcuts cannot affect open story")
	tap(game.bench_card_rect(0,game.deployment_queue().size()).get_center());await frame()
	check(game.picked=="" and game.sim.heroes.is_empty(),"story modal blocks background deployment")
	await shot("v140-stage-story-20x9-en")
	key(KEY_ESCAPE);await frame();check(not game.story_open and not game.paused and not game.archives.scroll.visible,"Escape closes story and preserves running state")
	game.paused=true;game.open_stage_story();await frame();game.mobile_back();await frame()
	check(not game.story_open and game.paused,"Android Back closes story and preserves paused state")
	game.open_briefing();await frame();game.open_stage_story();await frame()
	check(game.story_open and not game.briefing_open,"story and briefing are exclusive")
	game.open_briefing();await frame();check(not game.story_open and not game.archives.scroll.visible,"briefing hides native story reader")
	game.close_briefing();game.open_stage_story();await frame()
	var rect=Rect2((game.battle_size()-Vector2(1120,760))*.5,Vector2(1120,760))
	tap(rect.end-Vector2(92,715));await frame()
	check(not game.story_open,"story Close button works on expanded viewport")
	game.locale="zh";game.open_stage_story();await shot("v140-stage-story-20x9-zh")
	game.go("camp");await frame();check(not game.story_open and not game.archives.scroll.visible,"return to camp closes reader")
	var result={"checks":checks,"failures":failures,"character_locales_read":count,"method":"Godot desktop GUI with native RichTextLabel/ScrollContainer, mouse wheel and ScreenTouch/ScreenDrag injection at 20:9; isolated save. No physical phone claim."}
	FileAccess.open("res://tests/archive_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(result,"\t"));print(JSON.stringify(result))
	game.buttons.clear();game.audio.stop_all();game.queue_free();game=null
	await create_timer(.3).timeout
	if FileAccess.file_exists(path):DirAccess.remove_absolute(path)
	quit(0 if failures.is_empty() else 1)
