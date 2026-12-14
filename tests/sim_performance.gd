extends SceneTree
func _initialize():
	var Sim=load("res://game/simulation/battle_sim.gd")
	var data=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	var stage=data.stages[4].duplicate(true)
	stage.core_hp=10000;stage.initial_dp=70;stage.deploy_limit=8
	stage.waves=[{"index":1,"groups":[{"enemy_id":"G1","count":1,"interval":1,"route":"A","spawn_delay":1000}]}]
	var sim=Sim.new();sim.setup(data,stage,["D1","D2","W1","F1","F3","H1","A1","S1"])
	for c in [["D1",6,6,2],["D2",8,6,0],["W1",5,6,2],["F1",7,7,3],["F3",4,5,0],["H1",9,5,2],["A1",11,7,3],["S1",3,7,0]]:
		sim.dp=100;var r=sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
		if not r.ok:push_error(str(c)+str(r));quit(1);return
		sim.set_auto(r.uid,true)
	for i in range(120):sim._spawn(["G1","G3","G4","G5","G6"][i%5],"A" if i%2==0 else "B",float(i%11))
	sim.start()
	var micros=Time.get_ticks_usec()
	var frames=400
	var max_tick=0
	for i in range(frames):
		var before=Time.get_ticks_usec();sim.step();max_tick=maxi(max_tick,Time.get_ticks_usec()-before)
	var elapsed=(Time.get_ticks_usec()-micros)/1000000.0
	var result={"starting_enemies":120,"starting_heroes":8,"fixed_ticks":frames,"simulated_seconds":20,"wall_seconds":elapsed,"average_tick_ms":elapsed*1000/frames,"maximum_tick_ms":max_tick/1000.0,"ending_enemies":sim.enemies.size(),"ending_heroes":sim.heroes.size(),"bounded_effects":sim.effects.size()}
	FileAccess.open("res://tests/sim_performance_results.json",FileAccess.WRITE).store_string(JSON.stringify(result,"\t"))
	print("PERFORMANCE ",JSON.stringify(result))
	quit()
