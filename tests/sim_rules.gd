extends SceneTree
var Sim=load("res://game/simulation/battle_sim.gd")
var config
var failures=[]
var checks=0
func check(condition: bool, label: String):
	checks+=1
	if not condition:failures.append(label);push_error(label)
func fresh(map_id="cave", buffs={}):
	var stage=config.stages[0].duplicate(true)
	stage.map_id=map_id;stage.core_hp=100;stage.initial_dp=70;stage.deploy_limit=18
	stage.waves=[{"index":1,"groups":[{"enemy_id":"G1","count":1,"interval":1,"route":"A","spawn_delay":1000}]}]
	var sim=Sim.new();sim.setup(config,stage,config.roster.map(func(h):return h.id),buffs)
	return sim
func put(sim,id,cell,dir=0):
	sim.dp=100
	var result=sim.deploy(id,cell,dir)
	check(result.ok,"deploy "+id+" "+str(cell))
	return sim._hero(result.get("uid",0))
func _initialize():
	config=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	var s=fresh()
	check(s.range_cells("D1",Vector2i(5,5),0).has(Vector2i(6,5)),"east range")
	check(s.range_cells("D1",Vector2i(5,5),1).has(Vector2i(5,6)),"south range")
	check(s.range_cells("A1",Vector2i(5,5),3).has(Vector2i(6,2)),"north R3")
	check(not s.valid_deploy_cells("D1").has(Vector2i(0,2)),"entrance excluded")
	check(not s.valid_deploy_cells("D1").has(Vector2i(14,8)),"core excluded")
	var a=put(s,"A1",Vector2i(11,7),3)
	var paid=s.dp
	check(not s.deploy("A1",Vector2i(9,7),3).ok and s.dp==paid,"duplicate rejected without charge")
	var e1=s._spawn("G1","A",10);var e2=s._spawn("G4","AIR",5)
	e1.pos=Vector2(11,5);e2.pos=Vector2(11,5);e1.remaining=8;e2.remaining=8
	check(s._targets(a)[0].uid==e2.uid,"air wins equal progress")
	e1.remaining=7.99
	check(s._targets(a)[0].uid==e1.uid,"nearest core target wins")
	var old_dp=s.dp;s.retreat(a.uid)
	check(s.dp==old_dp+5,"retreat floors half of paid DP")
	check(s.deploy_cost("A1")==17,"second deployment ceiling")
	check(not s.deploy("A1",Vector2i(11,7),0).ok,"redeploy cooldown enforced")
	s.redeploy.A1=0;a=put(s,"A1",Vector2i(11,7),0)
	s.retreat(a.uid);check(s.deploy_cost("A1")==22,"third deployment 2x")
	s=fresh();var d=put(s,"D1",Vector2i(4,2),2)
	s._shield(d,1000,5,"x");s._shield(d,500,10,"x")
	check(is_equal_approx(s.shield_total(d),1000),"same source shield max refresh")
	s._shield(d,2000,6,"y")
	check(is_equal_approx(s.shield_total(d),d.max_hp*.6),"shield cap 60 percent")
	s._damage(d,100,"真实")
	check(is_equal_approx(d.hp,d.max_hp) and is_equal_approx(s.shield_total(d),d.max_hp*.6-100),"shield absorbs before HP")
	d.shields=[];d.hp=100;s._heal(d,99999)
	check(d.hp==d.max_hp,"heal clamps")
	d.hp=0;s._heal(d,99999);check(d.hp==0,"heal cannot revive")
	s=fresh();d=put(s,"D1",Vector2i(4,2),2)
	var heavy=s._spawn("G7","A",3.66);var light=s._spawn("G1","A",3.66)
	s._move_and_block()
	check(heavy.blocked_by==d.uid,"D1 can block boss weight3")
	check(light.blocked_by==0,"full blocker lets light pass")
	d.skill_left=3;s._move_and_block()
	check(light.blocked_by==d.uid,"remaining capacity accepts light")
	var air=s._spawn("G4","AIR",0);air.pos=d.pos;s._move_and_block()
	check(air.blocked_by==0,"air unblocked")
	var boss=s._spawn("D7","A",0)
	s._status(boss,"freeze",1,2,"test")
	check(is_equal_approx(boss.statuses[0].until,.4),"D7 hard control 20 percent")
	s.time=.4;s._tick_status(boss);s._status(boss,"freeze",1,2,"again")
	check(s._power(boss,"freeze")==0,"same control immune after expiry")
	s._status(boss,"stun",1,2,"different")
	check(s._power(boss,"stun")>0,"different control remains legal")
	s=fresh();var dot=s._spawn("G1","A",0);var old_hp=dot.hp
	s._status(dot,"burn",50,4,"fire",true)
	for n in range(1,5):s.time=n;s._tick_status(dot)
	check(is_equal_approx(old_hp-dot.hp,200),"DoT ticks at final boundary")
	s=fresh();d=put(s,"D1",Vector2i(4,2),2);d.skill_cd=0;s.cast_skill(d.uid);var initial_cd=d.skill_cd
	s.start();s.step(.5)
	check(d.skill_cd<initial_cd-.4 and d.skill_left>0,"CD starts during active duration")
	s=fresh("forest");check(s.operate_device(Vector2i(12,4)).ok,"forest lamp operates")
	check(s.devices["12,4"].active,"lamp stays lit")
	s=fresh("grave");check(s.operate_device(Vector2i(9,6)).ok,"grave totem closes")
	s=fresh("rift");check(not s.operate_device(Vector2i(8,6)).ok,"rift only during warning")
	s.time=35;s._environment();check(s.operate_device(Vector2i(8,6)).ok,"rift warning seal")
	# Every hero can deploy and cast its actual skill without runtime errors.
	for def in config.roster:
		s=fresh();var cells=s.valid_deploy_cells(def.id);var h=put(s,def.id,cells[int(cells.size()/2)],0)
		h.skill_cd=0
		for enemy_id in ["G1","G3","G4"]:
			var e=s._spawn(enemy_id,"A",0);e.pos=h.pos+Vector2(1,0)
		check(s.cast_skill(h.uid).ok,"skill "+def.id)
		s.start();s.step(.8)
	# Every enemy active is invoked against deployed targets at a controlled position.
	for def in config.enemies:
		s=fresh();d=put(s,"D1",Vector2i(4,2),2);a=put(s,"A1",Vector2i(3,3),0)
		var e=s._spawn(def.id,"A",4);e.pos=Vector2(4,2);e.blocked_by=d.uid
		for key in e.skills:
			s._trigger_enemy_skill(e,key)
			s.time+=3;s._process_pending()
		check(e.hp>0,"enemy skill safety "+def.id)
	# Scheduled content and route invariants for all 25 stages.
	for stage in config.stages:
		s=Sim.new();s.setup(config,stage,["A1"])
		check(s.spawn_queue.size()==int(stage.scheduled_enemy_count),"schedule count "+stage.id)
		check(s.spawn_queue[0].at==10,"first wave time "+stage.id)
		for key in s.routes:
			check(s.routes[key][-1]==Vector2(s.core_for_route(key).cell),"route core "+stage.id+" "+key)
	# Boss leakage fails even with remaining core.
	s=fresh();var escaped=s._spawn("G7","A",999);s.start();s.step()
	check(s.state=="defeat" and s.core==99,"boss leak explicit failure")
	# Splits and spawn cap remain represented in the model.
	s=fresh();var slime=s._spawn("L5","A",2);slime.hp=0;s._cleanup()
	check(s.enemies.size()==2 and s.enemies[0].id=="L1","slime death splits")
	for i in range(118):s._spawn("G1","A")
	s._spawn("G2","A",0,1,true)
	check(s.enemies.size()==120 and s._has_pending_spawns(),"120 enemy cap preserves pending summon")
	var result={"checks":checks,"failures":failures}
	FileAccess.open("res://tests/sim_rules_results.json",FileAccess.WRITE).store_string(JSON.stringify(result,"\t"))
	print("RULE TESTS ",checks," checks; ",failures.size()," failures")
	quit(0 if failures.is_empty() else 1)
