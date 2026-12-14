extends SceneTree
const Sim=preload("res://game/simulation/battle_sim.gd")
var failures=[]
var checks=0
func check(passed: bool, message: String):
	checks+=1
	if not passed:failures.append(message)

func _initialize():
	var data=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	for stage in data.stages:
		var sim=Sim.new()
		sim.setup(data,stage,["A1","F1","H1","D1"])
		var key=str(stage.id)
		var relaxed=Sim.new()
		var untouched=stage.duplicate(true)
		relaxed.setup(data,stage,sim.squad,{},12345,-1,true)
		check(relaxed.dp==sim.dp+28 and relaxed.max_core==sim.max_core+4,key+" relaxed opening resources")
		check(untouched==stage and relaxed.stage_data.enemy_hp_multiplier<stage.enemy_hp_multiplier,key+" only the encounter changes")
		var endless=stage.duplicate(true)
		endless.endless=true
		var run_buffs={"B09":2}
		relaxed.setup(data,endless,sim.squad,run_buffs,12345,5,true)
		check(relaxed.stage_data==endless and relaxed.dp==sim.dp and relaxed.buffs==run_buffs and relaxed.core==5,key+" endless ignores difficulty")
		check(not sim.rally_wave(),key+" cannot rush before starting")
		var tile=sim.available_cells("A1")[0]
		var result=sim.deploy("A1",tile,0)
		check(result.ok and not sim.available_cells("H1").has(tile),key+" no occupied tiles")
		sim.start()
		var waiting=sim.incoming_wave()
		var t=sim.time
		var cd=sim.heroes[0].skill_cd
		var dp=sim.dp
		check(not waiting.is_empty() and sim.rally_wave(),key+" can call the first wave")
		check(is_equal_approx(sim.dp,dp+waiting.bonus) and waiting.bonus<=5,key+" quoted DP")
		check(sim.time==t and sim.heroes[0].skill_cd==cd,key+" no instant cooldown")
		check(not sim.rally_wave() and sim.dp==dp+waiting.bonus,key+" resists double tap")
		sim.step()
		check(sim.wave==1 and not sim.enemies.is_empty(),key+" arrives on next tick")
		if sim.spawn_cursor<sim.spawn_queue.size() and sim.spawn_queue[sim.spawn_cursor].wave==1:
			check(not sim.rally_wave(),key+" no rush in the middle of a wave")
		sim.retreat(result.uid)
		check(sim.available_cells("H1").has(tile),key+" retreat frees platform")
	print(JSON.stringify({"checks":checks,"failures":failures}))
	quit(0 if failures.is_empty() else 1)
