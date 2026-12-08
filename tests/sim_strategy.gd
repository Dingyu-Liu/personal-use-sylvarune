extends SceneTree
var config
var Sim=load("res://game/simulation/battle_sim.gd")
var report=[]
func _initialize():
	config=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	for index in [0,4,9,14,19,24]:run_stage(index)
	FileAccess.open("res://tests/sim_strategy_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"))
	quit()
func run_stage(index):
	var sim=Sim.new()
	var squad=["A1","D1","H1","F1","S1","W1"]
	sim.setup(config,config.stages[index],squad)
	var layouts={
	"cave":[["A1",11,7,3],["D1",10,5,2],["H1",8,6,0],["F1",9,7,3],["S1",7,4,0],["W1",10,6,3]],
	"marsh":[["A1",12,6,3],["D1",11,5,2],["H1",11,4,1],["F1",13,4,2],["S1",9,4,0],["W1",12,5,2]],
	"forest":[["A1",11,4,0],["D1",12,5,1],["H1",13,4,1],["F1",11,7,0],["S1",9,7,0],["W1",13,5,2]],
	"grave":[["D1",10,7,1],["F1",9,7,0],["H1",12,7,2],["A1",12,4,1],["S1",9,4,0],["W1",10,6,1]],
	"rift":[["D1",11,5,3],["H1",11,6,0],["F1",10,4,1],["W1",12,7,1],["A1",13,4,1],["S1",9,7,0]]}
	var commands=layouts[sim.map_data.id]
	sim.start()
	for _tick in range(16000):
		for c in commands:
			var exists=false
			for h in sim.heroes:
				if h.id==c[0]:exists=true
			if not exists:
				if float(sim.redeploy.get(c[0],0))>0:continue
				if sim.dp>=sim.deploy_cost(c[0]):
					var result=sim.deploy(c[0],Vector2i(c[1],c[2]),c[3])
					if result.ok:sim.set_auto(result.uid,true)
				break
		if sim.map_data.id=="forest" and sim.heroes.size()>=4:
			sim.operate_device(Vector2i(12,4));sim.operate_device(Vector2i(7,8))
		if sim.map_data.id=="grave" and sim.heroes.size()>=4:sim.operate_device(Vector2i(9,6))
		sim.step()
		if sim.state!="running":break
	var result={"stage":config.stages[index].id,"state":sim.state,"seconds":sim.time,"kills":sim.kills,"leaks":sim.leaks,"core":sim.core,"heroes":sim.heroes.size(),"inputs":sim.inputs}
	report.append(result)
	print("STRATEGY ",result.stage," ",result.state," t=",result.seconds," kills=",result.kills," leaks=",result.leaks," core=",result.core)
