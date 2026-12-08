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
	var layouts={"cave":[["A1",11,7,3],["D1",10,5,2],["H1",8,6,0],["F1",9,7,3],["S1",7,4,0],["W1",10,6,3],["A2",5,4,0],["W2",10,7,3]],"marsh":[["A1",12,6,3],["D1",11,5,2],["H1",11,4,1],["F1",13,4,2],["S1",9,4,0],["W1",12,5,2],["A2",7,6,3],["W2",10,5,2]],"forest":[["A1",11,4,0],["D1",12,5,1],["H1",13,4,1],["F1",11,7,0],["S1",9,7,0],["W1",13,5,2],["A2",7,7,0],["W2",12,6,1]],"grave":[["D1",10,7,1],["F1",9,7,0],["H1",12,7,2],["A1",12,4,1],["S1",9,4,0],["W1",10,6,1],["A2",7,7,0],["W2",13,7,1]],"rift":[["D1",11,5,3],["H1",11,6,0],["F1",10,4,1],["W1",12,7,1],["A1",13,4,1],["S1",9,7,0],["A2",7,5,0],["W2",12,5,1]]}
	var report=[]
	for n in range(1,31):
		var run=service.profile.endless
		var stage=service.make_endless(n,run.seed,run)
		var sim=Sim.new();sim.setup(config,stage,squad,run.buffs,run.seed+n,run.core);sim.start()
		var commands=layouts[stage.map_id]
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
