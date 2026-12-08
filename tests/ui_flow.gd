extends SceneTree
var checks=0
var failures: Array=[]
var game
func check(ok: bool,label: String):
	checks+=1
	if not ok: failures.append(label);push_error(label)
func _initialize(): call_deferred("run")
func run():
	game=load("res://main.tscn").instantiate();root.add_child(game);game.transition_enabled=false
	await process_frame
	# All progress mutations use a separate test save, never the player's profile.
	var path="user://temporary_ui_verification.json"
	if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	game.store=load("res://game/services/progress_store.gd").new(game.content,path)
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1","F2","D2","A2","H2"]
	game.enter_stage(0,false)
	check(game.screen=="roster" and game.preparation,"every stage opens squad preparation")
	game.launch_prepared()
	check(game.sim.state=="ready" and game.paused,"preparation phase")
	game.pick_hero("A1");game.pending_cell=Vector2i(11,7);game.direction=3;game.confirm_deploy()
	check(game.sim.heroes.size()==1 and game.sim.heroes[0].dir==3,"UI deployment and direction")
	check(game.sim.heroes[0].auto_skill,"new deploy has explicit automatic skill default")
	game.begin_battle();check(not game.paused and game.sim.state=="running","start combat")
	game.toggle_pause();check(game.paused,"pause")
	game.pick_hero("A1");check(game.selected_uid==game.sim.heroes[0].uid,"select deployed hero")
	game.clear_selection()
	game.go("roster");check(not game.view.visible,"battle draw hidden after navigation")
	game.roster_practice=true;game.begin_squad_edit();game.toggle_squad("A1");game.toggle_squad("S3");game.update_presentation(0.5);game.save_squad_draft()
	check("S3" in game.store.profile.practice_squad and not "S3" in game.store.profile.squad,"practice squad can use locked hero without unlocking campaign")
	game.enter_stage(24,true)
	check(game.screen=="roster","late practice stage opens preparation")
	game.launch_prepared()
	check("S3" in game.sim.squad,"practice loads chosen squad")
	check(game.sim.spawn_queue.size()==game.content.stages[24].scheduled_enemy_count,"full late stage wave load")
	game.sim.state="defeat";game.finish_battle()
	check(game.result.stars==0 and game.store.profile.clears==0,"practice never grants progress")
	game.store.start_endless(game.store.profile.squad)
	game.practice=false;game.launch_endless_stage();game.launch_prepared()
	check(game.battle_stage.endless and game.sim.core==20,"endless initialization")
	game.sim.core=18;game.sim.state="victory";game.finish_battle()
	check(game.store.profile.endless.pending,"endless victory waits for rewards")
	game.go("boons")
	var ids=game.store.profile.endless.offers.duplicate()
	game.select_boon(ids[0]);game.select_boon(ids[1]);game.launch_endless_stage();game.launch_prepared()
	check(game.store.profile.endless.stage==2 and game.battle_stage.id=="E-2","two boons advance")
	game.sim.state="defeat";game.finish_battle()
	check(not game.store.profile.endless.active,"defeat ends run")
	game.retry_battle();game.launch_prepared();check(game.store.profile.endless.stage==1,"restart creates fresh run")
	game.store.profile.practice_squad=["A1","F1","D1","W1","H1","S1"]
	game.enter_stage(0,true);game.launch_prepared()
	game.locale="en"
	check(game.tr_text("返回营地")=="Return to camp","English UI translation")
	game.set_language("zh");check(game.tr_text("返回营地")=="返回营地","Chinese language switch")
	var reloaded=load("res://game/services/progress_store.gd").new(game.content,path)
	check(reloaded.profile.language=="zh","language persists in isolated profile")
	game.set_language("en")
	var initial_dp=game.sim.dp
	var initial_cost=game.sim.deploy_cost("A1")
	game.mouse=Vector2(60,780);game.start_card_drag("A1")
	check(game.drag_phase=="card" and game.picked=="A1","card drag exposes character preview")
	game.finish_card_drag(Vector2(-100,-100))
	check(game.picked=="" and game.sim.dp==initial_dp,"invalid drop cancels without spending DP")
	game.start_card_drag("A1");var at=game.view.point(Vector2(11,7))
	game.finish_card_drag(at)
	check(game.pending_cell==Vector2i(11,7) and game.drag_phase=="facing","tile drop enters facing gesture")
	check(game.sim.heroes.is_empty() and game.sim.dp==initial_dp,"tile selection does not deploy or spend")
	for pair in [[Vector2(60,0),0],[Vector2(0,60),1],[Vector2(-60,0),2],[Vector2(0,-60),3]]:
		game.update_drag_direction(at+pair[0]);check(game.direction==pair[1],"cardinal drag direction "+str(pair[1]))
	game.confirm_deploy()
	check(game.sim.heroes.size()==1 and game.sim.heroes[0].dir==3,"drag flow deploys with chosen direction")
	check(game.sim.dp==initial_dp-initial_cost,"deploy spends DP exactly once")
	game.start_card_drag("F1");game.clear_selection()
	check(game.drag_phase=="" and game.pending_cell.x<0,"cancel resets gesture state")
	for cell in [Vector2i(0,0),Vector2i(14,10),Vector2i(5,6)]:
		check(game.view.screen_to_cell(game.view.point(Vector2(cell)))==cell,"map projection roundtrip "+str(cell))
	game.queue_free();await create_timer(0.2).timeout
	DirAccess.remove_absolute(path)
	var result={"checks":checks,"failures":failures}
	FileAccess.open("res://tests/ui_flow_results.json",FileAccess.WRITE).store_string(JSON.stringify(result,"\t"))
	print(JSON.stringify(result));quit(0 if failures.is_empty() else 1)
