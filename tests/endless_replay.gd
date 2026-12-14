extends SceneTree
var Sim=preload("res://game/simulation/battle_sim.gd")
var Store=preload("res://game/services/progress_store.gd")
func _initialize():
	var config=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	var save_path="user://temporary_endless_replay.json"
	if FileAccess.file_exists(save_path):DirAccess.remove_absolute(save_path)
	var service=Store.new(config,save_path)
	# These eight heroes are legitimately available after campaign 1-5.
	var squad=["A1","D1","H1","F1","S1","W1","A2","W2"]
	service.start_endless(squad);service.profile.endless.seed=20261202
	var report=[]
	for n in range(1,31):
		var run=service.profile.endless
		var stage=service.make_endless(n,run.seed,run)
		var sim=Sim.new();sim.setup(config,stage,squad,run.buffs,run.seed+n,run.core);sim.start()
		var commands=preload("res://tests/route_strategy.gd").plan(sim,["A1","D1","A2","F1","H1","W1","S1","W2"])
		for tick in range(20000):
			for c in commands:
				var exists=false
				for h in sim.heroes:
					if h.id==c[0]:exists=true
				if exists or float(sim.redeploy.get(c[0],0))>0:continue
				if sim.dp>=sim.deploy_cost(c[0]):
					var r=sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
					if r.ok:sim.set_auto(r.uid,true)
				break
			if sim.heroes.size()>4:
				for d in sim.devices.values():
					if d.kind in ["lamps","totems"] or d.warning:sim.operate_device(d.cell)
			sim.step();sim.drain_events()
			if sim.state!="running":break
		var record={"stage":n,"map":stage.map_id,"state":sim.state,"core":sim.core,"kills":sim.kills,"leaks":sim.leaks,"seconds":sim.time,"buffs":run.buffs.duplicate(),"inputs":sim.inputs}
		report.append(record);print("ENDLESS ",n," ",sim.state," core=",sim.core," kills=",sim.kills)
		if sim.state!="victory":break
		service.endless_won(sim.core,stage.boss)
		var offers=run.offers.duplicate()
		var priority=["B34","B35","B02","B16","B03","B04","B01","B05","B11","B17","B12","B15","B29","B23","B36"]
		offers.sort_custom(func(a,b):return (priority.find(a) if a in priority else 99)<(priority.find(b) if b in priority else 99))
		service.choose_buff(offers[0]);service.choose_buff(offers[1])
	FileAccess.open("res://tests/endless_replay_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"))
	DirAccess.remove_absolute(save_path);quit()
