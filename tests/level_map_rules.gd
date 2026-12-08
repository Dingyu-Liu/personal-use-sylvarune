extends SceneTree
const Sim=preload("res://game/simulation/battle_sim.gd")
const Store=preload("res://game/services/progress_store.gd")
var checks=0
var failures=[]
var data:Dictionary
var layouts:Dictionary
func check(ok:bool,label:String):
	checks+=1
	if not ok:failures.append(label);push_error(label)
func test_stage(stage:Dictionary):
	var sim=Sim.new();sim.setup(data,stage,["A1","D1","H1"])
	var m=sim.map_data
	var label=str(stage.id)+" "
	check(m.get("layout_id","")==stage.id,label+"selects its own layout")
	check(sim.spawn_queue.size()==int(stage.scheduled_enemy_count),label+"keeps scheduled count")
	check(sim.core_states.size()==m.cores.size(),label+"initializes all cores")
	var road={}
	for lane in sim.ground_route_ids:
		for c in sim.routes[lane]:road[Vector2i(c)]=true
	var highs={}
	for c in m.high:
		var cell=Vector2i(c[0],c[1]);highs[cell]=true
		check(not road.has(cell),label+"platform separate from road "+str(cell))
		check(not sim.is_core_cell(cell),label+"platform separate from heart "+str(cell))
	check(highs.size()==m.high.size(),label+"unique platforms")
	for heart in sim.core_states:
		check(heart.hp==int(stage.core_hp) and heart.max_hp==int(stage.core_hp),label+"independent core integrity "+heart.id)
		check(not sim.valid_deploy_cells("D1").has(heart.cell) and not sim.valid_deploy_cells("A1").has(heart.cell),label+"all cores reject deployment "+heart.id)
	for key in sim.routes:
		var route=sim.routes[key]
		var target=sim.core_for_route(key)
		check(route.size()>2,label+key+" has a traversable route")
		check(route[-1]==Vector2(target.cell),label+key+" reaches assigned core")
		for i in route.size():
			var p=Vector2i(route[i])
			check(p.x>=0 and p.x<15 and p.y>=0 and p.y<11,label+key+" stays in bounds")
			if i>0:check(absf(route[i].x-route[i-1].x)+absf(route[i].y-route[i-1].y)==1,label+key+" uses adjacent cells")
			if i<route.size()-1:check(not sim.is_core_cell(p),label+key+" never passes through a core")
		if key in sim.ground_route_ids:
			check(not sim.valid_deploy_cells("D1").has(Vector2i(route[0])),label+key+" entrance excluded")
			var supported=false
			for p in m.high:
				if Vector2(p[0],p[1]).distance_to(route[-2])<=3.0:supported=true
			check(supported,label+key+" has a platform near final defense")
	var used={}
	for spawn in sim.spawn_queue:
		check(sim.routes.has(spawn.route),label+"scheduled route exists")
		used[spawn.route]=true
		check((spawn.route in sim.air_route_ids)==bool(sim.enemy_defs[spawn.enemy_id].air),label+"scheduled unit uses correct route layer")
	if sim.ground_route_ids.size()==3:
		for lane in sim.ground_route_ids:check(used.has(lane),label+lane+" is used by the actual waves")
	if sim.air_route_ids.size()>1:
		for lane in sim.air_route_ids:check(used.has(lane),label+lane+" is used by the actual waves")
func test_integrity():
	var stage=data.stages[3].duplicate(true);stage.core_hp=3
	stage.waves=[{"index":1,"groups":[{"enemy_id":"G1","count":1,"interval":1,"route":"A","spawn_delay":1000}]}]
	var sim=Sim.new();sim.setup(data,stage,["D1"])
	sim.start()
	var first=sim.core_for_route("A");var second=sim.core_for_route("B")
	check(first.id!=second.id,"multicore fixture targets different hearts")
	sim._spawn("G1","B",999);sim.step()
	check(first.hp==3 and second.hp==2 and sim.core==2,"B leak damages only its assigned heart")
	sim._spawn("G1","A",999);sim.step()
	check(first.hp==2 and second.hp==2 and sim.core==2,"A leak keeps independent integrity")
	sim._spawn("G4","AIR_2",999);sim.step()
	check(first.hp==2 and second.hp==1,"air leak preserves the secondary destination")
	check(sim.state=="running","surviving hearts continue defense")
	sim._spawn("G1","B",999);sim.step()
	check(first.hp==2 and second.hp==0 and sim.core==0 and sim.state=="defeat","any depleted heart causes defeat")
	var events=sim.drain_events().filter(func(e):return e.type=="leak")
	check(events.back().core_id==second.id and events.back().core_hp==0,"leak feedback identifies damaged heart")
	# Split summons retain the parent's lane and target, including lane C.
	sim=Sim.new();sim.setup(data,data.stages[3],["D1"])
	var parent=sim._spawn("L5","C",3);parent.hp=0;sim._cleanup()
	check(sim.enemies.size()==2 and sim.enemies[0].route=="C" and sim.enemies[1].route=="C","split summons preserve lane C")
	check(sim.core_for_route(sim.enemies[0].route).id=="II","split summons preserve secondary core destination")
	var boss=sim._spawn("G7","A",0)
	sim._summon_group(boss,["G1","G1","G1"],true)
	check(sim.enemies[-1].route=="C","entrance summons cycle every ground lane")
	# Multiple cores reveal forest enemies around either destination.
	sim=Sim.new();sim.setup(data,data.stages[13],["D1"])
	var enemy=sim._spawn("Wf1","B",0)
	enemy.pos=Vector2(sim.core_for_route("B").cell)+Vector2(0,1)
	check(sim.is_visible(enemy),"forest visibility surrounds the second heart")
	# Terrain remains deployable when it applies a penalty; fixtures are not props.
	sim=Sim.new();sim.setup(data,data.stages[6],["D1","A1"])
	var bog_ground=false
	for c in sim.map_data.special.bog:
		if sim.valid_deploy_cells("D1").has(Vector2i(c[0],c[1])):bog_ground=true
	check(bog_ground,"bog penalties can affect deployed ground units")
func _initialize():
	data=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	layouts=JSON.parse_string(FileAccess.get_file_as_string("res://data/level_maps.json"))
	check(layouts.size()==25,"all 25 authored layouts present")
	var signatures={};var cores_seen={};var multicore=0;var three_lane=0
	for stage in data.stages:
		test_stage(stage)
		var m=layouts[stage.id]
		var sig=JSON.stringify([m.routes,m.cores,m.high])
		check(not signatures.has(sig),stage.id+" distinct topology")
		signatures[sig]=true
		if m.cores.size()>1:multicore+=1
		if m.routes.size()>=3:three_lane+=1
		for c in m.cores:cores_seen[str(c.cell)]=true
		if int(stage.id.split("-")[1])==1:
			var original=data.maps[int(stage.chapter)-1]
			check(m.routes==original.routes and m.high==original.high and m.core==original.core,stage.id+" preserves first chapter map")
	check(multicore>=5 and three_lane>=5,"campaign has multiple multicore and three-lane stages")
	check(cores_seen.size()>10,"heart positions vary across the campaign")
	test_integrity()
	var store=Store.new(data,"user://temporary_level_map_rules.json")
	for n in range(1,31):
		var stage=store.make_endless(n,12345,{"max_core":20})
		check(layouts.has(stage.layout_id),"endless uses a valid authored layout %d"%n)
		check(layouts[stage.layout_id].id==stage.map_id,"endless layout keeps theme %d"%n)
	var report={"checks":checks,"failures":failures,"distinct_layouts":signatures.size(),"multicore_stages":multicore,"three_lane_stages":three_lane,"integrity_rule":"each heart has stage.core_hp; any zero is defeat; legacy core is minimum remaining HP"}
	FileAccess.open("res://tests/level_map_rules_results.json",FileAccess.WRITE).store_string(JSON.stringify(report,"\t"))
	print(JSON.stringify(report));quit(0 if failures.is_empty() else 1)
