extends SceneTree
func _initialize():
	var script=load("res://game/simulation/battle_sim.gd")
	var sim=script.new()
	var data=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	sim.setup(data,data.stages[0],["A1","D1","H1","F1","W1","S1","F2","A2","D2","H2"])
	print("SETUP OK ",sim.spawn_queue.size()," enemies")
	print(sim.deploy("A1",Vector2i(11,7),1))
	sim.start()
	for i in range(10000):
		sim.step()
		if sim.state!="running":break
	print("RESULT ",sim.state," t=",sim.time," kills=",sim.kills," leaks=",sim.leaks)
	quit(0)
