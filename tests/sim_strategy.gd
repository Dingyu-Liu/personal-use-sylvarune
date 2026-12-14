extends SceneTree
var config
var Sim=load("res://game/simulation/battle_sim.gd")
var report=[]
var use_unlocks=false
var assist=false
func _initialize():
	config=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	use_unlocks="--unlocks" in OS.get_cmdline_user_args()
	assist="--assist" in OS.get_cmdline_user_args()
	for index in config.stages.size():run_stage(index)
	var path="res://tests/sim_strategy_unlocked_results.json" if use_unlocks else "res://tests/sim_strategy_results.json"
	if assist:path=path.replace("_results.json","_assisted_results.json")
	FileAccess.open(path,FileAccess.WRITE).store_string(JSON.stringify(report,"\t"))
	quit()
func run_stage(index):
	var sim=Sim.new()
	var squad=["A1","D1","F1","W1","H1","S1"]
	# An optional second replay uses only the normal stage unlocks that precede this map.
	if use_unlocks:
		var store=preload("res://game/services/progress_store.gd").new(config,"user://unused_route_strategy.json")
		var available=store.INITIAL.duplicate()
		for n in index:
			for id in store.unlock_stages:
				if store.unlock_stages[id]==config.stages[n].id:available.append(id)
		squad=[]
		for group in [["A3","A2","A1"],["D3","D2","D1"],["F3","F1"],["W3","W2","W1"],["H3","H2","H1"],["F1","F2","A2","S1"],["A2","A1","F2"],["F2","S2","S1"]]:
			for id in group:
				if id in available and id not in squad:
					squad.append(id)
					break
	sim.setup(config,config.stages[index],squad,{},12345+index,-1,assist)
	var commands=preload("res://tests/route_strategy.gd").plan(sim,squad)
	sim.start()
	for _tick in range(16000):
		for c in commands:
			var exists=false
			for h in sim.heroes:
				if h.id==c[0]:exists=true
			if not exists:
				if sim.heroes.size()>=sim.stage_data.deploy_limit:break
				if float(sim.redeploy.get(c[0],0))>0:continue
				if sim.dp>=sim.deploy_cost(c[0]):
					var result=sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
					if result.ok:sim.set_auto(result.uid,true)
				break
		if sim.heroes.size()>=4:
			for device in sim.devices.values():
				if (device.kind in ["lamps","totems"] and not device.active) or device.warning:
					sim.operate_device(device.cell)
		sim.step();sim.drain_events()
		if sim.state!="running":break
	var result={"squad":squad,"stage":config.stages[index].id,"state":sim.state,"seconds":sim.time,"kills":sim.kills,"leaks":sim.leaks,"core":sim.core,"heroes":sim.heroes.size(),"inputs":sim.inputs}
	report.append(result)
	print("STRATEGY ",result.stage," ",result.state," t=",result.seconds," kills=",result.kills," leaks=",result.leaks," core=",result.core)
