class_name BattleSim
extends RefCounted

# Deterministic fixed-tick tower-defense simulation. Rendering never decides damage.
const TICK := 0.05
static var level_maps_cache: Dictionary = {}
var data: Dictionary = {}
var stage_data: Dictionary = {}
var map_data: Dictionary = {}
var heroes: Array = []
var enemies: Array = []
var effects: Array = []
var events: Array = []
var time: float = 0.0
var dp: float = 0.0
var core: int = 20
var max_core: int = 20
var core_states: Array = []
var ground_route_ids: Array = []
var air_route_ids: Array = []
var wave: int = 0
var wave_routes: Dictionary={}
var boss_ids: Dictionary={}
var kills: int = 0
var leaks: int = 0
var state: String = "ready"
var deploy_history: Dictionary = {}
var redeploy: Dictionary = {}
var squad: Array = []
var buffs: Dictionary = {}
var hero_defs: Dictionary = {}
var enemy_defs: Dictionary = {}
var routes: Dictionary = {}
var spawn_queue: Array = []
var devices: Dictionary = {}
var rng := RandomNumberGenerator.new()
var next_uid: int = 1
var spawn_cursor: int = 0
var spawn_clock: float = 0.0
var boss_leaked: bool = false
var statistics: Dictionary = {}
var pending: Array = []
var inputs: Array = []
var night_until: float = 0.0
var env_cycle: int = 0
var accumulator: float = 0.0

static func resolve_map(config: Dictionary, stage: Dictionary) -> Dictionary:
	if level_maps_cache.is_empty() and FileAccess.file_exists("res://data/level_maps.json"):
		var loaded=JSON.parse_string(FileAccess.get_file_as_string("res://data/level_maps.json"))
		if loaded is Dictionary:level_maps_cache=loaded
	var layout_id=str(stage.get("layout_id",stage.get("id","")))
	var chosen: Dictionary={}
	# Matching the theme also preserves deliberately rethemed simulation fixtures.
	if level_maps_cache.has(layout_id) and level_maps_cache[layout_id].id==stage.map_id:
		chosen=level_maps_cache[layout_id].duplicate(true)
	else:
		for m in config.maps:
			if m.id==stage.map_id:chosen=m.duplicate(true);break
	if not chosen.has("cores"):chosen.cores=[{"id":"I","cell":chosen.core.duplicate()}]
	if not chosen.has("air_routes"):chosen.air_routes={"AIR":chosen.air.duplicate(true)}
	if not chosen.has("route_cores"):
		chosen.route_cores={}
		for key in chosen.routes:chosen.route_cores[key]="I"
		for key in chosen.air_routes:chosen.route_cores[key]="I"
	return chosen

func setup(config: Dictionary, stage: Dictionary, selected: Array, modifiers: Dictionary = {}, seed_value: int = 12345, core_override: int = -1, story_assist: bool = false) -> void:
	data = config
	stage_data = stage.duplicate(true)
	squad = selected.duplicate()
	buffs = modifiers.duplicate()
	# Apply only to this encounter. The selected stage, progression and endless run are shared.
	if story_assist and not stage_data.get("endless",false):
		stage_data.story_assist = true
		stage_data.initial_dp = int(stage_data.get("initial_dp",22)) + 28
		stage_data.core_hp = int(stage_data.get("core_hp",20)) + 4
		stage_data.enemy_speed_multiplier = float(stage_data.get("enemy_speed_multiplier",1)) * 0.78
		stage_data.enemy_hp_multiplier = float(stage_data.get("enemy_hp_multiplier",1)) * 0.60
		stage_data.enemy_atk_multiplier = float(stage_data.get("enemy_atk_multiplier",1)) * 0.65
		stage_data.enemy_def_multiplier = float(stage_data.get("enemy_def_multiplier",1)) * 0.65
		buffs.B09 = 6 # 48% faster DP recovery
		buffs.B31 = 1 # extended night vision
	heroes.clear(); enemies.clear(); effects.clear(); events.clear(); pending.clear(); inputs.clear()
	hero_defs.clear(); enemy_defs.clear(); routes.clear(); devices.clear(); spawn_queue.clear()
	core_states.clear();ground_route_ids.clear();air_route_ids.clear()
	deploy_history.clear(); redeploy.clear()
	time = 0.0; wave = 0; kills = 0; leaks = 0; next_uid = 1; spawn_cursor = 0; env_cycle = 0
	spawn_clock = 0.0; accumulator = 0.0; night_until = 0.0; boss_leaked = false; state = "ready"
	rng.seed = seed_value
	for h in data.roster: hero_defs[h.id] = h
	wave_routes.clear();boss_ids.clear()
	for e in data.enemies:
		enemy_defs[e.id] = e
		if str(e.tier) in ["首领","Boss","BOSS"] or str(e.id).ends_with("7"):boss_ids[e.id]=true
	map_data=resolve_map(data,stage_data)
	for key in map_data.routes:
		routes[key]=expanded_route(map_data.routes[key]);ground_route_ids.append(key)
	for key in map_data.air_routes:
		routes[key]=expanded_route(map_data.air_routes[key]);air_route_ids.append(key)
	for kind in map_data.special:
		for xy in map_data.special[kind]:
			devices[_key(Vector2i(xy[0], xy[1]))] = {"kind":kind,"cell":Vector2i(xy[0],xy[1]),"active":false,"suppressed":false,"warning":false}
	max_core = int(stage_data.get("core_hp",20))
	core = max_core if core_override < 0 else core_override
	for heart in map_data.cores:
		core_states.append({"id":str(heart.id),"cell":Vector2i(heart.cell[0],heart.cell[1]),"hp":core,"max_hp":max_core})
	dp = minf(100.0, minf(70.0,float(stage_data.get("initial_dp",22)) + 3 * _b(10)))
	statistics = {"seed":seed_value,"damage":0.0,"healing":0.0,"damage_taken":0.0,"cleanses":0,"slow_seconds":0.0,"deployments":0,"skills":0,"enemy_deaths":{},"summoned":0,"scheduled":0}
	var start_time = 10.0
	var wave_gap = 30.0 if stage_data.get("endless",false) else 35.0
	var end_gap = 10.0 if stage_data.get("endless",false) else 12.0
	var ground_cursor=0
	var air_cursor=0
	for w in stage_data.waves:
		var last = start_time
		for g in w.groups:
			for n in range(int(g.count)):
				var route_id = str(g.route)
				if route_id == "ALT":
					route_id=str(ground_route_ids[ground_cursor%ground_route_ids.size()]);ground_cursor+=1
				if enemy_defs[g.enemy_id].get("air",false):
					route_id=str(air_route_ids[air_cursor%air_route_ids.size()]);air_cursor+=1
				elif not ground_route_ids.has(route_id):route_id=str(ground_route_ids[0])
				var at = start_time + float(g.get("spawn_delay",0)) + n * float(g.interval)
				if not wave_routes.has(int(w.index)):wave_routes[int(w.index)]=[]
				if route_id not in wave_routes[int(w.index)]:wave_routes[int(w.index)].append(route_id)
				spawn_queue.append({"at":at,"enemy_id":g.enemy_id,"route":route_id,"wave":int(w.index)})
				last = maxf(last,at)
		start_time = maxf(start_time + wave_gap,last + end_gap)
	spawn_queue.sort_custom(func(a,b): return a.at < b.at)
	statistics.scheduled = spawn_queue.size()

static func expanded_route(points: Array) -> Array:
	var out: Array = []
	for i in range(points.size()):
		var p = Vector2i(int(points[i][0]),int(points[i][1]))
		if i == 0: out.append(Vector2(p)); continue
		var prev = Vector2i(out[-1])
		while prev != p:
			prev += Vector2i(signi(p.x-prev.x),0) if prev.x != p.x else Vector2i(0,signi(p.y-prev.y))
			out.append(Vector2(prev))
	return out

func _b(n: int) -> int:
	return 0 if buffs.is_empty() else int(buffs.get("B%02d" % n,0))

func _key(cell: Vector2i) -> String:
	return "%d,%d" % [cell.x,cell.y]

func start() -> void:
	if state == "ready": state = "running"; inputs.append({"at":time,"action":"start"})

func drain_events() -> Array:
	var out = events
	for e in out:
		if e.has("text"):e["message"]=e.text
	events = []
	return out

func deploy_cost(id: String) -> int:
	if not hero_defs.has(id): return 999
	var base = maxi(5,int(hero_defs[id].deploy_cost)-_b(8))
	return int(ceil(base * [1.0,1.5,2.0][mini(2,int(deploy_history.get(id,0)))]))

func valid_deploy_cells(id: String) -> Array:
	var cells: Array = []
	if not hero_defs.has(id): return cells
	if hero_defs[id].role not in ["盾卫","战士"]:
		for c in map_data.high:
			var cell=Vector2i(c[0],c[1])
			if not is_core_cell(cell):cells.append(cell)
	else:
		for r in ground_route_ids:
			for i in range(1,routes[r].size()-1):
				var c = Vector2i(routes[r][i])
				var device=devices.get(_key(c),{})
				var occupied_device=device.get("kind","") in ["lamps","totems"]
				var entrance=false
				for lane in ground_route_ids:
					if Vector2i(routes[lane][0])==c:entrance=true;break
				if not cells.has(c) and not occupied_device and not entrance and not is_core_cell(c):cells.append(c)
	return cells

func available_cells(id: String) -> Array:
	var cells=valid_deploy_cells(id)
	for h in heroes:cells.erase(h.cell)
	return cells

func is_core_cell(cell: Vector2i) -> bool:
	for heart in core_states:
		if heart.cell==cell:return true
	return false

func core_for_route(route_id: String) -> Dictionary:
	var target=str(map_data.route_cores.get(route_id,"I"))
	for heart in core_states:
		if heart.id==target:return heart
	return core_states[0] if not core_states.is_empty() else {}

func deploy(id: String, cell: Vector2i, direction: int = 0) -> Dictionary:
	if state not in ["ready","running"]: return {"ok":false,"reason":"战斗已经结束"}
	if not squad.has(id): return {"ok":false,"reason":"角色未编入队伍"}
	if heroes.size() >= int(stage_data.get("deploy_limit",8)): return {"ok":false,"reason":"已达到部署上限"}
	if float(redeploy.get(id,0)) > 0: return {"ok":false,"reason":"角色再部署冷却中"}
	for h in heroes:
		if h.id == id: return {"ok":false,"reason":"此角色已在战场"}
		if h.cell == cell: return {"ok":false,"reason":"此格已有角色"}
	if not valid_deploy_cells(id).has(cell): return {"ok":false,"reason":"该职业不能部署在此格"}
	var cost = deploy_cost(id)
	if dp + 0.001 < cost: return {"ok":false,"reason":"部署点不足"}
	var def = hero_defs[id]
	var h = {"uid":next_uid,"id":id,"hero":true,"pos":Vector2(cell),"cell":cell,"dir":posmod(direction,4),"hp":0.0,"max_hp":0.0,"skill_cd":float(def.initial_cd),"skill_left":0.0,"skill_started":-100.0,"cd_floor":time+5.0,"auto_skill":false,"deployed":time,"paid":cost,"attack_cd":0.15,"statuses":[],"shields":[],"blocked":[],"pulse":0,"attacks":0,"last_kill_heal":-10.0,"dead":false}
	next_uid += 1
	h.max_hp = _hero_base_hp(h)
	h.hp = h.max_hp
	heroes.append(h)
	dp -= cost
	deploy_history[id] = int(deploy_history.get(id,0))+1
	statistics.deployments += 1
	if _b(14)>0: _shield(h,h.max_hp*minf(.4,.05*_b(14)),12,"deploy")
	inputs.append({"at":time,"action":"deploy","id":id,"cell":[cell.x,cell.y],"dir":h.dir})
	events.append({"type":"deploy","uid":h.uid,"id":id,"pos":h.pos})
	return {"ok":true,"reason":"部署成功","uid":h.uid}

func retreat(uid: int) -> Dictionary:
	var h = _hero(uid)
	if h.is_empty(): return {"ok":false,"reason":"角色已离场"}
	dp = minf(100,dp+floor(float(h.paid)*.5))
	inputs.append({"at":time,"action":"retreat","uid":uid})
	_remove_hero(h,false)
	return {"ok":true,"reason":"已撤退，返还一半部署点"}

func set_auto(uid: int, enabled: bool) -> void:
	var h = _hero(uid)
	if not h.is_empty(): h.auto_skill = enabled; inputs.append({"at":time,"action":"auto","uid":uid,"enabled":enabled})

func _hero(uid: int) -> Dictionary:
	if uid<=0:return {}
	for h in heroes:
		if h.uid == uid and h.hp>0: return h
	return {}

func _enemy(uid: int) -> Dictionary:
	for e in enemies:
		if e.uid == uid and e.hp>0: return e
	return {}

func range_cells(id: String, cell: Vector2i, direction: int = 0) -> Array:
	if not hero_defs.has(id): return []
	return _range_offsets(str(hero_defs[id].range),cell,direction)

func _range_offsets(kind: String, cell: Vector2i, direction: int) -> Array:
	var base: Array = []
	match kind:
		"M1": base=[Vector2i.ZERO,Vector2i(1,0)]
		"M2": base=[Vector2i.ZERO,Vector2i(1,-1),Vector2i(1,0),Vector2i(1,1),Vector2i(2,0)]
		"R3","R4":
			base.append(Vector2i.ZERO)
			for x in range(1,5 if kind=="R4" else 4):
				for y in range(-1,2): base.append(Vector2i(x,y))
		"H3":
			for x in range(-1,3):
				for y in range(-1,2): base.append(Vector2i(x,y))
		"C2":
			for x in range(-2,3):
				for y in range(-2,3):
					if absi(x)+absi(y)<=2: base.append(Vector2i(x,y))
	var result: Array = []
	for p in base:
		for _n in range(posmod(direction,4)): p=Vector2i(-p.y,p.x)
		result.append(cell+p)
	return result

func in_range(unit: Dictionary, target_pos: Vector2) -> bool:
	var kind = str(hero_defs[unit.id].range)
	if unit.id=="W3" and unit.skill_left>0: kind="R3"
	if unit.id=="W2" and unit.skill_left>0: return absf(target_pos.x-unit.pos.x)+absf(target_pos.y-unit.pos.y)<=1.5
	# Precompute the four orientations once, using exactly the same shapes as the UI.
	var key=kind+str(unit.dir)
	if not _range_masks.has(key):
		var mask={}
		for cell in _range_offsets(kind,Vector2i.ZERO,unit.dir):mask[cell]=true
		_range_masks[key]=mask
	return _range_masks[key].has(Vector2i(roundi(target_pos.x),roundi(target_pos.y))-unit.cell)

var _range_masks: Dictionary = {}

func operate_device(cell: Vector2i) -> Dictionary:
	if not devices.has(_key(cell)): return {"ok":false,"reason":"此格没有装置"}
	var d = devices[_key(cell)]
	var cost = 0
	match d.kind:
		"lamps": cost=5
		"totems": cost=6
		"fissures":
			cost=4
			if not d.warning: return {"ok":false,"reason":"等待裂隙预警时封印"}
		_: return {"ok":false,"reason":"此地形不能操作"}
	if d.active or d.suppressed: return {"ok":false,"reason":"装置已经生效"}
	if dp<cost: return {"ok":false,"reason":"部署点不足"}
	dp-=cost
	if d.kind=="fissures": d.suppressed=true
	else: d.active=true
	inputs.append({"at":time,"action":"device","cell":[cell.x,cell.y]})
	events.append({"type":"device","pos":Vector2(cell),"kind":d.kind})
	return {"ok":true,"reason":"装置已激活"}

func _hero_base_hp(h: Dictionary) -> float:
	var role = str(hero_defs[h.id].role)
	return float(hero_defs[h.id].hp)*(1+.08*_b(1)+.02*_b(36)+(.12*_b(17) if role=="盾卫" else 0)+(.08*_b(20) if role=="辅助" else 0))

func _status(unit: Dictionary, kind: String, power: float, duration: float, source: String = "", dot: bool = false) -> void:
	if unit.hp<=0: return
	var negative = kind in ["burn","poison","slow","freeze","stun","root","blind","silence","armor","vuln","phys_vuln","healdown","asdown"]
	if negative and unit.get("hero",false):
		duration*=1-minf(.5,.05*_b(13))
		if _power(unit,"ward")>0 and kind in ["burn","poison","slow","blind","silence"]: duration*=.5
	if kind in ["freeze","stun","root"] and not unit.get("hero",false):
		if kind in ["freeze","root"]: duration*=1+minf(.4,.08*_b(26))
		if _boss(unit):
			if time<float(unit.get("control_immune",{}).get(kind,0)): return
			duration*=.2 if unit.id=="D7" else .25
		elif enemy_defs[unit.id].tier=="精英": duration*=.5
	if kind=="root" and unit.get("air",false): return
	if kind in ["stun","freeze"] and not unit.get("hero",false):
		for p in pending:
			if p.kind=="enemy_cast" and p.source==unit.uid: p.cancelled=true
		effects=effects.filter(func(fx):return not (fx.kind=="warning" and fx.get("source",0)==unit.uid))
		unit.stop_until=time
	if kind=="slow" and not unit.get("hero",false): power+=minf(.1,.02*_b(24))
	for s in unit.statuses:
		if s.kind==kind and s.source==source:
			s.power=power; s.until=time+duration
			return
	unit.statuses.append({"kind":kind,"power":power,"until":time+duration,"source":source,"next":time+1.0,"dot":dot})

func _power(unit: Dictionary, kind: String) -> float:
	var best = 0.0
	for s in unit.statuses:
		if s.kind==kind and float(s.until)>time-.00001: best=maxf(best,float(s.power))
	return best

func _controlled(unit: Dictionary) -> bool:
	if unit.statuses.is_empty():return false
	return _power(unit,"stun")>0 or _power(unit,"freeze")>0

func _boss(e: Dictionary) -> bool:
	return boss_ids.has(e.id)

func _attack(unit: Dictionary) -> float:
	var bonus = _power(unit,"atk")
	if unit.get("hero",false):
		var def = hero_defs[unit.id]
		bonus+=.06*_b(2)+.02*_b(36)
		match str(def.role):
			"射手": bonus+=.1*_b(15)
			"法师": bonus+=.1*_b(16)
			"战士": bonus+=.08*_b(18)
			"医疗": bonus+=.1*_b(19)
			"辅助": bonus+=.08*_b(20)
		if time-unit.deployed<8: bonus+=minf(.5,.1*_b(30))
		if unit.id=="W3" and time-unit.deployed<5: bonus+=.2
		if unit.skill_left>0:
			bonus+={"A1":.2,"A2":.45,"F1":.35,"F3":.25,"W1":.35,"W3":.3,"H1":.35}.get(unit.id,0.0)
		for other in heroes:
			if other.id=="S3" and other.uid!=unit.uid and other.skill_left>0 and _manhattan(other.pos,unit.pos)<=2.01: bonus+=.2
		return float(def.attack)*(1+bonus)
	bonus+=float(unit.get("phase_atk",0))
	for other in enemies:
		if other.id=="D5" and other.hp>0 and other.uid!=unit.uid and not _boss(unit) and other.pos.distance_to(unit.pos)<=2: bonus+=.15; break
	var base_atk=700.0 if stage_data.get("endless",false) and _boss(unit) else float(enemy_defs[unit.id].attack)
	return base_atk*float(stage_data.get("enemy_atk_multiplier",1))*(1+bonus)

func _defense(unit: Dictionary) -> float:
	var bonus = _power(unit,"def")
	var base = 0.0
	if unit.get("hero",false):
		base=float(hero_defs[unit.id].defense)
		bonus+=.08*_b(3)+(.06*_b(17) if hero_defs[unit.id].role=="盾卫" else 0)
		if unit.id=="D1" and time-unit.deployed>=6: bonus+=.12
		if unit.skill_left>0: bonus+={"D1":.7,"D3":.4}.get(unit.id,0.0)
	else:
		base=float(enemy_defs[unit.id].defense)
		if stage_data.get("endless",false) and _boss(unit):base=minf(750,base)
		base*=float(stage_data.get("enemy_def_multiplier",1))
		for other in enemies:
			if other.id=="G6" and other.hp>0 and other.uid!=unit.uid and not _boss(unit) and other.pos.distance_to(unit.pos)<=2.5: bonus+=.15; break
	return base*(1+bonus)*(1-_power(unit,"armor"))

func _resistance(unit: Dictionary) -> float:
	var res = _power(unit,"res")
	if unit.get("hero",false):
		res+=float(hero_defs[unit.id].resistance)+minf(30,3*_b(4))
		if unit.skill_left>0: res+={"D1":15,"D2":25}.get(unit.id,0)
		for h in heroes:
			if h.id=="S3" and h.uid!=unit.uid and h.skill_left>0 and _manhattan(h.pos,unit.pos)<=2.01: res+=10; break
	else:
		var base_res=float(enemy_defs[unit.id].resistance)
		if stage_data.get("endless",false) and _boss(unit):base_res=minf(40,base_res)
		res+=base_res+float(stage_data.get("enemy_res_bonus",stage_data.get("enemy_res_add",0)))
		if unit.id=="Wf6":
			var wolves = 0
			for other in enemies:
				if other.uid!=unit.uid and str(other.id).begins_with("Wf") and other.pos.distance_to(unit.pos)<=2: wolves+=1
			if wolves>=2: res+=10
		for other in enemies:
			if other.id=="D6" and other.hp>0 and other.uid!=unit.uid and not _boss(unit) and other.pos.distance_to(unit.pos)<=2.5: res+=10; break
	return clampf(res,-30,80)

func _as(unit: Dictionary) -> float:
	var result = _power(unit,"as")-_power(unit,"asdown")
	if unit.get("hero",false):
		result+=minf(100,5*_b(5))+(4*_b(18) if hero_defs[unit.id].role=="战士" else 0)
		if unit.skill_left>0: result+={"A1":30,"W1":30,"H2":35}.get(unit.id,0)
		if map_data.id=="marsh" and _special_has("bog",unit.cell): result-=20*(1-minf(1,.2*_b(32)))
		for h in heroes:
			if h.id=="S1" and h.skill_left>0 and _manhattan(h.pos,unit.pos)<=2.01: result+=20; break
	else: result+=float(unit.get("phase_as",0))
	return result

func _interval(unit: Dictionary) -> float:
	var def = hero_defs[unit.id] if unit.get("hero",false) else enemy_defs[unit.id]
	return maxf(.2,float(def.attack_interval)/clampf(1+_as(unit)/100.0,.4,3))

func _cd_speed(h: Dictionary) -> float:
	var bonus = minf(.5,.05*_b(6))
	for other in heroes:
		if other.id=="S3" and other.uid!=h.uid and _manhattan(other.pos,h.pos)<=2.01:
			bonus+=.35 if other.skill_left>0 else .1
	return 1+minf(.8,bonus)

func _block(h: Dictionary) -> int:
	var result = int(hero_defs[h.id].block)
	if hero_defs[h.id].role in ["战士","盾卫"]: result+=mini(2,_b(29))
	if h.id in ["D1","D3"] and h.skill_left>0: result+=1
	return result

func _manhattan(a: Vector2,b: Vector2) -> float:
	return absf(a.x-b.x)+absf(a.y-b.y)

func _special_has(kind: String, cell: Vector2i) -> bool:
	for xy in map_data.special.get(kind,[]):
		if cell==Vector2i(xy[0],xy[1]): return true
	return false

func _shield(unit: Dictionary, amount: float, duration: float, source: String) -> void:
	for s in unit.shields:
		if s.source==source:
			s.amount=maxf(s.amount,amount);s.until=time+duration
			_cap_shields(unit);return
	unit.shields.append({"amount":amount,"until":time+duration,"source":source})
	_cap_shields(unit)

func _cap_shields(unit: Dictionary) -> void:
	var available = unit.max_hp*.6
	unit.shields.sort_custom(func(a,b): return a.until<b.until)
	for s in unit.shields:
		s.amount=minf(s.amount,available); available-=s.amount

func shield_total(unit: Dictionary) -> float:
	var result=0.0
	for s in unit.shields: result+=s.amount
	return result

func _heal(target: Dictionary, amount: float, source: Dictionary = {}) -> void:
	if target.hp<=0:return
	var reduction = _power(target,"healdown")
	if map_data.id=="grave":
		for d in devices.values():
			if d.kind=="totems" and not d.active and Vector2(d.cell).distance_to(target.pos)<=2: reduction=maxf(reduction,.2*(1-minf(1,.2*_b(32))))
	if not source.is_empty() and source.get("hero",false):
		amount*=1+.08*_b(12)+(.05*_b(19) if hero_defs[source.id].role=="医疗" else 0)
		if source.id=="H1" and target.hp/target.max_hp<.4: amount*=1.2
		if source.id=="H3": reduction*=.5
	if target.id=="D2": amount*=1.15
	amount*=1-reduction
	var actual = minf(target.max_hp-target.hp,amount)
	target.hp+=actual
	statistics.healing+=actual
	if not source.is_empty() and actual>0:
		_fx("heal",source.pos,target.pos,actual,{"actor":source.get("uid",-1)})
		if _b(28)>0 and hero_defs[source.id].role=="医疗": _shield(target,target.max_hp*minf(.05,.01*_b(28)),3,"blessing:%d"%source.uid)

func _damage(target: Dictionary, amount: float, damage_type: String, source: Dictionary = {}, ignore_def: float = 0, final_mult: float = 1) -> void:
	if target.hp<=0:return
	var resist = _resistance(target) if damage_type in ["法术","魔法"] else 0.0
	if not source.is_empty() and source.get("hero",false):
		ignore_def=minf(.6,ignore_def+minf(.3,.03*_b(22)))
		resist=clampf(resist-minf(20,2*_b(23)),-30,80)
		if target.get("air",false): final_mult*=1+minf(.8,.08*_b(21))+(.25 if source.id=="A1" else 0)
		if str(hero_defs[source.id].element).contains("雷"): final_mult*=1+.1*_b(27)
	match damage_type:
		"物理": amount=maxf(amount*.05,amount-_defense(target)*(1-ignore_def))
		"法术","魔法": amount*=1-resist/100.0
	amount*=final_mult*(1+minf(.3,_power(target,"vuln")))
	var reduction=_power(target,"reduction")
	if damage_type=="物理":
		amount*=1+_power(target,"phys_vuln")
		if target.get("hero",false) and target.id=="D3":reduction=maxf(reduction,.1)
		if not target.get("hero",false) and target.id in ["P1","P4"]:reduction=maxf(reduction,.15)
	if target.get("hero",false):
		for h in heroes:
			if h.id=="H3" and h.skill_left>0 and in_range(h,target.pos):reduction=maxf(reduction,.2);break
	amount*=1-minf(.6,reduction)
	target.shields.sort_custom(func(a,b):return a.until<b.until)
	for s in target.shields:
		var used=minf(amount,s.amount);s.amount-=used;amount-=used
		if amount<=0:break
	if target.get("hero",false):statistics.damage_taken+=minf(target.hp,amount)
	target.hp=maxf(0,target.hp-amount)
	if amount>0: events.append({"type":"hurt","uid":target.uid,"id":target.id,"hero":target.get("hero",false)})
	if not source.is_empty() and source.get("hero",false):statistics.damage+=amount
	if not target.get("hero",false):target.reveal_until=time+3
	if target.hp<=0 and not source.is_empty():
		target.killer=source.get("uid",0)
		if source.get("hero",false) and source.id=="W1" and time-source.last_kill_heal>=1:
			_heal(source,source.max_hp*.06,source);source.last_kill_heal=time

func _fx(kind: String, from: Vector2, to: Vector2, amount: float = 0, extra: Dictionary = {}) -> void:
	var fx={"kind":kind,"from":from,"to":to,"pos":to,"time":.3,"ttl":.3,"amount":amount}
	fx.merge(extra,true);fx.duration=fx.time;fx.ttl=fx.time;effects.append(fx)
	if kind in ["arrow","slash","fire","frost","lightning","heal","sniper","magic","enemy_attack","enemy_skill"]:
		var event_type="enemy_attack" if kind.begins_with("enemy_") or extra.get("hostile",false) else "attack"
		events.append({"type":event_type,"uid":extra.get("actor",-1),"effect":kind,"from":from,"to":to})
	if effects.size()>180: effects.pop_front()

func _spawn(id: String, route_id: String, progress: float = 0, hp_mult: float = 1, summoned: bool = false) -> Dictionary:
	if enemies.size()>=120:
		pending.append({"kind":"summon","at":time+.25,"id":id,"route":route_id,"progress":progress,"hp_mult":hp_mult})
		return {}
	var def=enemy_defs[id]
	var compatible_routes=air_route_ids if def.air else ground_route_ids
	if not compatible_routes.has(route_id):
		var target=str(map_data.route_cores.get(route_id,"I"))
		route_id=str(compatible_routes[0])
		for candidate in compatible_routes:
			if str(map_data.route_cores.get(candidate,"I"))==target:route_id=str(candidate);break
	var base_hp=40000.0 if stage_data.get("endless",false) and str(id).ends_with("7") else float(def.hp)
	var hp=base_hp*float(stage_data.get("enemy_hp_multiplier",1))*hp_mult
	var e={"uid":next_uid,"id":id,"hero":false,"hp":hp,"max_hp":hp,"air":bool(def.air),"route":route_id,"progress":progress,"remaining":float(routes[route_id].size()-1)-progress,"pos":Vector2.ZERO,"blocked_by":0,"statuses":[],"shields":[],"attack_cd":.5,"stop_until":0.0,"reveal_until":0.0,"control_immune":{},"skills":{},"casts":{},"phases":{},"phase_atk":0.0,"phase_as":0.0,"phase_speed":0.0,"cast_gap":0.0,"charged":false,"dead":false}
	next_uid+=1
	_update_position(e)
	_init_enemy_skills(e)
	enemies.append(e)
	if summoned:statistics.summoned+=1
	return e

func _update_position(e: Dictionary) -> void:
	var path=routes[e.route]
	var idx=mini(int(floor(e.progress)),path.size()-1)
	e.pos=path[idx] if idx>=path.size()-1 else Vector2(path[idx]).lerp(path[idx+1],float(e.progress)-idx)
	e.remaining=maxf(0,path.size()-1-float(e.progress))

func is_visible(e: Dictionary) -> bool:
	if e.hp<=0:return false
	if _boss(e) or e.blocked_by!=0 or time<float(e.reveal_until):return true
	if map_data.id!="forest":return true
	var vision=mini(2,_b(31))
	var night=1 if night_until>time else 0
	var lit=false
	for d in devices.values():
		if d.kind=="lamps" and d.active and Vector2(d.cell).distance_to(e.pos)<=3+vision:lit=true
	if e.id=="Wf5":return lit
	if lit:return true
	for heart in core_states:
		if Vector2(heart.cell).distance_to(e.pos)<=maxi(1,3-night)+vision:return true
	for h in heroes:
		if h.hp>0 and h.pos.distance_to(e.pos)<=maxi(1,2-night)+vision:return true
	return false

func _targets(h: Dictionary, ground_only: bool = false) -> Array:
	var result: Array=[]
	var melee=hero_defs[h.id].role in ["盾卫","战士"] and not (h.id=="W3" and h.skill_left>0)
	for e in enemies:
		if e.hp<=0 or (e.air and (melee or ground_only)):continue
		if (in_range(h,e.pos) or e.blocked_by==h.uid) and is_visible(e):result.append(e)
	result.sort_custom(func(a,b):
		if melee and (a.blocked_by==h.uid)!=(b.blocked_by==h.uid):return a.blocked_by==h.uid
		if absf(a.remaining-b.remaining)>.001:return a.remaining<b.remaining
		if a.air!=b.air:return a.air
		return a.uid<b.uid)
	return result

func _healing_targets(h: Dictionary) -> Array:
	var result: Array=[]
	for ally in heroes:
		if ally.hp>0 and ally.hp<ally.max_hp-.01 and in_range(h,ally.pos):result.append(ally)
	result.sort_custom(func(a,b):
		var ra=a.hp/a.max_hp;var rb=b.hp/b.max_hp
		if absf(ra-rb)>.0001:return ra<rb
		if absf((a.max_hp-a.hp)-(b.max_hp-b.hp))>.01:return (a.max_hp-a.hp)>(b.max_hp-b.hp)
		return a.uid<b.uid)
	return result

func step(dt: float = TICK) -> void:
	if state!="running":return
	accumulator+=dt
	while accumulator>=TICK-.000001 and state=="running":
		accumulator-=TICK
		_tick()

# A rally advances only the spawn schedule. It never advances cooldowns,
# hazards or simulated time, and the consumed gap cannot pay out twice.
func incoming_wave() -> Dictionary:
	if state!="running" or spawn_cursor>=spawn_queue.size() or enemies.size()>=120:return {}
	var item=spawn_queue[spawn_cursor]
	var gap=float(item.at)-spawn_clock
	if item.wave<=wave or gap<=0.001:return {}
	return {"wave":item.wave,"seconds":ceili(gap),"bonus":mini(5,floori(gap*0.5)),"route":item.route}

func rally_wave() -> bool:
	var incoming=incoming_wave()
	if incoming.is_empty():return false
	spawn_clock=spawn_queue[spawn_cursor].at
	dp=minf(100,dp+incoming.bonus)
	inputs.append({"at":time,"action":"rally","wave":incoming.wave})
	return true

func _tick() -> void:
	time+=TICK
	dp=minf(100,dp+TICK*(1+minf(.8,.08*_b(9))))
	for id in redeploy:redeploy[id]=maxf(0,float(redeploy[id])-TICK)
	for fx in effects:fx.time-=TICK;fx.ttl=fx.time
	effects=effects.filter(func(fx):return fx.time>0)
	if enemies.size()<120:
		spawn_clock+=TICK
		while spawn_cursor<spawn_queue.size() and spawn_queue[spawn_cursor].at<=spawn_clock+.000001 and enemies.size()<120:
			var s=spawn_queue[spawn_cursor]
			_spawn(s.enemy_id,s.route)
			if s.wave>wave:wave=s.wave;events.append({"type":"wave","wave":wave})
			spawn_cursor+=1
	_environment()
	for h in heroes.duplicate():_tick_status(h)
	for e in enemies.duplicate():_tick_status(e)
	for h in heroes.duplicate():
		if h.hp<=0:continue
		var old_left=float(h.skill_left)
		h.skill_left=maxf(0,h.skill_left-TICK)
		if old_left>0 and h.skill_left<=0 and h.id=="D3":h.max_hp=_hero_base_hp(h);h.hp=minf(h.hp,h.max_hp)
		var recharge=_cd_speed(h)
		h.skill_cd=maxf(maxf(0,h.skill_cd-TICK*recharge),maxf(0,float(h.get("cd_floor",0))-time)*recharge)
		if h.auto_skill and h.skill_cd<=0 and h.skill_left<=0:cast_skill(h.uid)
		if h.skill_left>0 and h.id in ["F2","S2"] and time-h.skill_started>=float(h.pulse)*2-.00001 and h.pulse<5:_pulse(h);h.pulse+=1
		if h.id=="D1" and h.skill_left>0:_heal(h,h.max_hp*.01*TICK,h)
		if _b(11)>0:_heal(h,h.max_hp*minf(.015,.0015*_b(11))*TICK)
	for e in enemies.duplicate():
		if e.hp>0:_enemy_skills(e)
	_process_pending()
	_move_and_block()
	for h in heroes.duplicate():
		if h.hp<=0:continue
		h.attack_cd-=TICK
		if h.attack_cd<=0 and not _controlled(h):
			if _hero_attack(h):h.attack_cd=_interval(h)
	for e in enemies.duplicate():
		if e.hp<=0:continue
		e.attack_cd-=TICK
		if e.attack_cd<=0 and (e.blocked_by!=0 or float(enemy_defs[e.id].range_tiles)>0) and not _controlled(e) and not _enemy_casting(e):
			_enemy_attack(e)
	_cleanup()
	if core<=0 or boss_leaked:
		state="defeat";events.append({"type":"defeat","reason":"首领突破防线" if boss_leaked else "核心失守"})
	elif spawn_cursor>=spawn_queue.size() and enemies.is_empty() and not _has_pending_spawns():
		state="victory";events.append({"type":"victory","core":core,"max_core":max_core,"kills":kills})

func _has_pending_spawns() -> bool:
	for p in pending:
		if p.kind=="summon":return true
	return false

func _tick_status(unit: Dictionary) -> void:
	if unit.statuses.is_empty() and unit.shields.is_empty():return
	if not unit.get("hero",false) and _power(unit,"slow")>0:statistics.slow_seconds+=TICK
	var dots={}
	for s in unit.statuses:
		if s.dot and time+.00001>=float(s.next) and float(s.next)<=float(s.until)+.00001:
			if not dots.has(s.kind):dots[s.kind]=[]
			dots[s.kind].append(s)
	for kind in dots:
		dots[kind].sort_custom(func(a,b):return a.power>b.power)
		for i in range(dots[kind].size()):
			var s=dots[kind][i]
			if i<3:
				if kind=="regen":_heal(unit,s.power)
				else:_damage(unit,s.power*(1+.12*_b(25) if kind=="burn" and not unit.get("hero",false) else 1),"法术")
			s.next+=1.0
	for s in unit.statuses:
		if s.until<=time+.000001 and s.kind in ["freeze","stun","root"] and not unit.get("hero",false) and _boss(unit):unit.control_immune[s.kind]=time+2
	unit.statuses=unit.statuses.filter(func(s):return s.until>time+.000001)
	unit.shields=unit.shields.filter(func(s):return s.until>time and s.amount>.001)

func _move_and_block() -> void:
	var blockers: Array=[]
	var capacity: Dictionary={}
	for h in heroes:
		h.blocked.clear()
		var weight=_block(h)
		if h.hp>0 and weight>0:
			blockers.append(h)
			capacity[h.uid]=weight
	for e in enemies:
		if e.hp<=0:continue
		if e.blocked_by!=0:
			var blocker=_hero(e.blocked_by)
			if blocker.is_empty():e.blocked_by=0
			else:
				blocker.blocked.append(e.uid)
				if capacity.has(blocker.uid):capacity[blocker.uid]-=int(enemy_defs[e.id].block_weight)
	for e in enemies:
		if e.hp<=0 or e.blocked_by!=0 or _controlled(e) or _power(e,"root")>0 or e.stop_until>time:continue
		var slow=_power(e,"slow")
		var speed=float(enemy_defs[e.id].speed_tiles_per_second)*float(stage_data.get("enemy_speed_multiplier",1))*(1+float(e.phase_speed)+_power(e,"speed"))
		speed*=maxf(.7 if _boss(e) else .3,1-slow)
		if map_data.id=="marsh" and not e.air and not str(e.id).begins_with("L") and _special_has("bog",Vector2i(roundi(e.pos.x),roundi(e.pos.y))):speed*=.85
		var old_progress=float(e.progress)
		e.progress+=speed*TICK
		_update_position(e)
		if not e.air:
			for h in blockers:
				if h.hp<=0 or h.pos.distance_to(e.pos)>.35+speed*TICK:continue
				var weight=int(enemy_defs[e.id].block_weight)
				if capacity[h.uid]<weight:continue
				capacity[h.uid]-=weight
				e.blocked_by=h.uid;h.blocked.append(e.uid)
				e.progress=old_progress;_update_position(e)
				if e.id=="Wf3" and not e.charged:
					e.charged=true;_damage(h,_attack(e)*1.8,"物理",e);_fx("hit",e.pos,h.pos)
				break

func _remove_hero(h: Dictionary, died: bool) -> void:
	redeploy[h.id]=maxf(15,float(hero_defs[h.id].redeploy_seconds)*(1-minf(.45,.03*_b(7))))
	for e in enemies:
		if e.blocked_by==h.uid:e.blocked_by=0
	heroes.erase(h)
	events.append({"type":"hero_death" if died else "retreat","uid":h.uid,"id":h.id,"pos":h.pos,"dir":h.dir})

func _cleanup() -> void:
	for h in heroes.duplicate():
		if h.hp<=0:_remove_hero(h,true)
	for e in enemies.duplicate():
		if e.hp<=0:
			kills+=1
			statistics.enemy_deaths[e.id]=int(statistics.enemy_deaths.get(e.id,0))+1
			enemies.erase(e)
			events.append({"type":"death","uid":e.uid,"id":e.id,"pos":e.pos})
			_fx("death",e.pos,e.pos,0,{"time":.45})
			if e.id=="L5":
				_spawn("L1",e.route,e.progress,.5,true);_spawn("L1",e.route,e.progress,.5,true)
		elif e.remaining<=.001:
			leaks+=1
			var heart=core_for_route(str(e.route))
			heart.hp=maxi(0,int(heart.hp)-1)
			core=max_core
			for other in core_states:core=mini(core,int(other.hp))
			if _boss(e):boss_leaked=true
			enemies.erase(e)
			events.append({"type":"leak","uid":e.uid,"id":e.id,"pos":e.pos,"core":core,"core_id":heart.id,"core_hp":heart.hp})

func cast_skill(uid: int) -> Dictionary:
	var h=_hero(uid)
	if h.is_empty():return {"ok":false,"reason":"角色已离场"}
	if h.skill_cd>.001 or h.skill_left>0:return {"ok":false,"reason":"技能尚未就绪"}
	if _controlled(h) or _power(h,"silence")>0:return {"ok":false,"reason":"角色受到控制"}
	if state not in ["ready","running"]:return {"ok":false,"reason":"战斗已经结束"}
	var def=hero_defs[h.id]
	h.skill_cd=maxf(5,float(def.skill_cd))
	h.skill_left=float(def.skill_duration)
	h.skill_started=time;h.pulse=0;h.cd_floor=time+5.0
	statistics.skills+=1
	inputs.append({"at":time,"action":"skill","uid":uid})
	events.append({"type":"skill","id":h.id,"uid":uid,"pos":h.pos})
	_fx("skill",h.pos,h.pos,0,{"time":.7})
	match h.id:
		"A3":
			pending.append({"kind":"sniper","at":time+.6,"source":uid,"shots":3,"target":(_targets(h)[0].uid if not _targets(h).is_empty() else 0)})
		"D2":
			for ally in heroes:
				if _manhattan(h.pos,ally.pos)<=2.01:_shield(ally,ally.max_hp*.2,12,"D2:%d"%uid)
		"D3":
			var extra=float(def.hp)*.35
			h.max_hp+=extra;h.hp+=extra
		"H2":
			for ally in heroes:
				if in_range(h,ally.pos):
					var before_count=ally.statuses.size()
					ally.statuses=ally.statuses.filter(func(s):return s.kind not in ["burn","poison","slow","blind","silence"])
					statistics.cleanses+=before_count-ally.statuses.size()
		"H3":
			for ally in heroes:
				if in_range(h,ally.pos):_heal(ally,_attack(h)*2,h)
		"S1":dp=minf(100,dp+6)
	return {"ok":true,"reason":"技能发动"}

func _pulse(h: Dictionary) -> void:
	var targets=_targets(h,h.id=="S2")
	if targets.is_empty():return
	if h.id=="F2":
		var center=targets[0].pos
		for e in enemies:
			if e.hp>0 and is_visible(e) and e.pos.distance_to(center)<=1.2:
				_damage(e,_attack(h)*1.4,"法术",h)
				_status(e,"slow",.4,2,str(h.uid))
				var marker="frozen_%d"%h.uid
				if float(e.get(marker,-1))<h.skill_started:
					_status(e,"freeze",1,1.5,str(h.uid));e[marker]=time
		_fx("frost",h.pos,center,0,{"radius":1.2,"time":.45})
	else:
		for e in targets.slice(0,3):
			_damage(e,_attack(h)*1.2,"法术",h);_status(e,"root",1,1.5,str(h.uid));_status(e,"vuln",.2,2,str(h.uid))
			_fx("root",h.pos,e.pos,0,{"time":.5})

func _hero_attack(h: Dictionary) -> bool:
	var def=hero_defs[h.id]
	if def.role=="医疗":
		var targets=_healing_targets(h)
		if targets.is_empty():return false
		var count=3 if h.id=="H2" else (2 if h.id=="H3" and h.skill_left>0 else 1)
		for ally in targets.slice(0,count):
			_heal(ally,_attack(h),h)
			if h.id=="H1" and h.skill_left>0:_status(ally,"regen",40,3,str(h.uid),true)
			if h.id=="H2" and h.skill_left>0:_status(ally,"ward",1,3,str(h.uid))
		return true
	var targets=_targets(h)
	if targets.is_empty():return false
	var main=targets[0]
	var atk=_attack(h)
	var empowered=h.skill_left>0
	h.attacks+=1
	match h.id:
		"F1":
			var radius=1.1 if empowered else .65
			for e in enemies:
				if e.hp>0 and e.air==main.air and e.pos.distance_to(main.pos)<=radius:
					_damage(e,atk,"法术",h)
					if empowered:_status(e,"burn",60,3,str(h.uid),true)
			_fx("fire",h.pos,main.pos,atk,{"actor":h.uid,"radius":radius,"time":.4})
		"F3":
			var chain=[main]
			var multipliers=[1.0,.85,.7,.55,.4] if empowered else [1.0,.7,.5]
			while chain.size()<multipliers.size():
				var next: Dictionary={};var distance=1.50001
				for e in enemies:
					if e.hp<=0 or chain.has(e) or not is_visible(e):continue
					var d=chain[-1].pos.distance_to(e.pos)
					if d<distance:distance=d;next=e
				if next.is_empty():break
				chain.append(next)
			for i in range(chain.size()):
				_damage(chain[i],atk*multipliers[i],"法术",h)
				_fx("lightning",h.pos if i==0 else chain[i-1].pos,chain[i].pos,atk,{"actor":h.uid})
			if empowered and h.attacks%3==0:_status(main,"stun",1,1,str(h.uid))
		"W2":
			for e in targets.slice(0,3 if empowered else 1):
				_damage(e,atk*(1.4 if empowered else 1),"物理",h);_status(e,"armor",.1,5,str(h.uid))
				if empowered:_status(e,"burn",75,4,str(h.uid),true)
				_fx("slash",h.pos,e.pos,atk,{"actor":h.uid})
		_:
			var count=2 if h.id=="A1" and empowered else 1
			if h.id=="W1" and empowered:
				var blocked=targets.filter(func(e):return e.blocked_by==h.uid)
				if not blocked.is_empty():targets=blocked;count=2
			for e in targets.slice(0,count):
				var final_mult=1.0
				if h.id=="A3":
					var delta=e.pos-h.pos
					for _n in range(posmod(4-h.dir,4)):delta=Vector2(-delta.y,delta.x)
					if roundi(delta.x)==4:final_mult=1.2
				_damage(e,atk,str(def.damage_type),h,.35 if h.id=="A2" and empowered else 0,final_mult)
				_fx("arrow" if def.role=="射手" else ("slash" if def.role in ["战士","盾卫"] else "magic"),h.pos,e.pos,atk,{"actor":h.uid})
				match h.id:
					"A2":_status(e,"burn",90 if empowered else 50,4,str(h.uid),true)
					"F2":_status(e,"slow",.2,2,str(h.uid))
					"S1":_status(e,"slow",.25,1,str(h.uid))
					"S2":_status(e,"vuln",.12,3,str(h.uid))
			if h.id=="W3" and empowered:
				var vector=(main.pos-h.pos).normalized()
				var pierced=0
				for e in targets:
					if e.uid==main.uid:continue
					var delta=e.pos-main.pos
					if delta.dot(vector)>0 and absf(delta.cross(vector))<=.5:
						_damage(e,atk*.7,"物理",h);_fx("arrow",main.pos,e.pos,0,{"actor":h.uid});pierced+=1
						if pierced>=2:break
	return true

func _nearest_hero(e: Dictionary, max_distance: float = INF) -> Dictionary:
	var selected: Dictionary={};var nearest=max_distance
	for h in heroes:
		if h.hp<=0:continue
		var d=h.pos.distance_to(e.pos)
		if d<nearest-.0001 or (absf(d-nearest)<=.0001 and (selected.is_empty() or h.uid>selected.uid)):
			selected=h;nearest=d
	return selected

func _enemy_casting(e: Dictionary) -> bool:
	for p in pending:
		if p.kind=="enemy_cast" and p.source==e.uid and not p.cancelled:return true
	return false

func _enemy_attack(e: Dictionary) -> void:
	var def=enemy_defs[e.id]
	var target=_hero(e.blocked_by)
	if target.is_empty() and float(def.range_tiles)>0:target=_nearest_hero(e,float(def.range_tiles)+.001)
	if target.is_empty():return
	e.attack_cd=_interval(e)
	if e.blocked_by==0:e.stop_until=time+.6
	var mult=1.0;var dtype=str(def.damage_type)
	if _power(e,"soulblade")>0:mult=1.6;dtype="法术";e.statuses=e.statuses.filter(func(s):return s.kind!="soulblade")
	if e.id=="G2":
		pending.append({"kind":"projectile","at":time+.35,"source":e.uid,"target":target.uid,"damage":_attack(e)*mult,"damage_type":dtype})
	else:
		_damage(target,_attack(e)*mult,dtype,e)
		if _power(e,"acid")>0:_status(target,"poison",35,5,str(e.uid),true);e.statuses=e.statuses.filter(func(s):return s.kind!="acid")
	_fx("enemy_attack",e.pos,target.pos,0,{"actor":e.uid})

func _environment() -> void:
	var interval=45 if map_data.id=="cave" else (35 if map_data.id=="rift" else 0)
	if interval<=0:return
	var cycle=int(floor(time/float(interval)))
	if cycle>env_cycle:
		env_cycle=cycle
		for d in devices.values():
			if d.kind in ["veins","fissures"]:
				d.warning=true;d.suppressed=false
				pending.append({"kind":"environment","at":time+3,"device":_key(d.cell)})
				_fx("warning",Vector2(d.cell),Vector2(d.cell),0,{"time":3.0,"radius":.48})
		events.append({"type":"warning","text":"矿尘即将落下" if map_data.id=="cave" else "裂隙即将爆发"})

func _process_pending() -> void:
	var due=pending.filter(func(p):return p.at<=time+.000001)
	pending=pending.filter(func(p):return p.at>time+.000001)
	for p in due:
		match p.kind:
			"summon":_spawn(p.id,p.route,p.progress,p.get("hp_mult",1),true)
			"sniper":
				var h=_hero(p.source)
				if h.is_empty() or _controlled(h):continue
				var targets=_targets(h)
				if not targets.is_empty():
					var e=_enemy(int(p.get("target",0)))
					if e.is_empty():e=targets[0]
					p.target=e.uid
					_damage(e,_attack(h)*2.2,"物理",h,.4)
					_status(e,"freeze",1,2,str(h.uid));_status(e,"armor",.2,8,str(h.uid));_fx("sniper",h.pos,e.pos,0,{"time":.35})
				if p.shots>1:pending.append({"kind":"sniper","at":time+.2,"source":h.uid,"shots":p.shots-1,"target":p.get("target",0)})
			"projectile":
				var h=_hero(p.target)
				if not h.is_empty():_damage(h,p.damage,p.damage_type,_enemy(p.source))
			"enemy_cast":
				var e=_enemy(p.source)
				if not e.is_empty() and not _controlled(e) and not p.get("cancelled",false):_resolve_enemy_cast(e,p)
			"environment":
				var d=devices[p.device];d.warning=false
				if d.kind=="veins":
					for h in heroes:
						if h.cell==d.cell:_status(h,"asdown",20*(1-minf(1,.2*_b(32))),8,"map")
				elif not d.suppressed:
					for n in range(1,6):pending.append({"kind":"rift_tick","at":time+n,"cell":d.cell})
			"rift_tick":
				for h in heroes:
					if h.cell==p.cell:_damage(h,70*(1-minf(.5,.1*_b(33))),"法术");_fx("rift",h.pos,h.pos)

func _init_enemy_skills(e: Dictionary) -> void:
	var initial={
		"G3":{"bash":6},"G5":{"bomb":8},"G6":{"rally":9},"G7":{"quake":10,"summon_g":16},
		"L2":{"acid":7},"L3":{"harden":10},"L5":{"tide":8},"L6":{"bubble":10},"L7":{"mudrain":10,"summon_l":18},
		"Wf2":{"mark":7},"Wf4":{"screech":9},"Wf5":{"shadow":10},"Wf6":{"howl":10},"Wf7":{"mooncut":10,"night":16},
		"P2":{"darklamp":8},"P3":{"soulblade":8},"P5":{"silence":10},"P6":{"slash":9},"P7":{"candle":11,"summon_p":20},
		"D2":{"ember":8},"D3":{"wall":10},"D4":{"dive":9},"D5":{"flame":9},"D6":{"shell":11},"D7":{"sever":10,"rain":14,"command":20}}
	e.skills=initial.get(e.id,{}).duplicate(true)
	for key in e.skills:e.skills[key]=time+float(e.skills[key])

func _enemy_skills(e: Dictionary) -> void:
	if e.skills.is_empty() and e.id!="P6" and not _boss(e):return
	var ratio=e.hp/e.max_hp
	if e.id=="P6" and ratio<.3 and not e.phases.has("shield"):
		e.phases.shield=true;_shield(e,e.max_hp*.15,8,"phase")
	if _boss(e):
		if e.id in ["G7","L7","P7"] and ratio<=.5 and not e.phases.has("half"):
			e.phases.half=true
			match e.id:
				"G7":e.phase_atk=.25;e.phase_as=20
				"L7":_summon_group(e,["L3","L3"],false)
				"P7":_status(e,"reduction",.35,12,"phase")
			events.append({"type":"boss_phase","id":e.id,"text":"首领进入第二阶段"})
		if e.id=="Wf7" and ratio<=.4 and not e.phases.has("rage"):
			e.phases.rage=true;e.phase_as=35;e.phase_speed=.2;events.append({"type":"boss_phase","id":e.id,"text":"月狼进入狂猎"})
		if e.id=="D7":
			if ratio<=.65 and not e.phases.has("65"):
				e.phases["65"]=true;e.phase_atk=.15;_summon_group(e,["D2","D2"],true)
				events.append({"type":"boss_phase","id":e.id,"text":"黯根王座：统御之怒"})
			if ratio<=.3 and not e.phases.has("30"):
				e.phases["30"]=true;e.phase_as=25;_shield(e,e.max_hp*.2,15,"phase")
				events.append({"type":"boss_phase","id":e.id,"text":"黯根王座：最终护盾"})
	if _boss(e) and e.cast_gap>time:return
	for key in e.skills:
		if float(e.skills[key])>time:continue
		if _controlled(e) or _power(e,"silence")>0 or _enemy_casting(e):return
		if _trigger_enemy_skill(e,key):
			var periods={"bash":12,"bomb":14,"rally":18,"quake":18,"summon_g":26,"acid":12,"harden":18,"tide":16,"bubble":20,"mudrain":20,"summon_l":28,"mark":14,"screech":16,"shadow":18,"howl":20,"mooncut":18,"night":26,"darklamp":14,"soulblade":16,"silence":20,"slash":18,"candle":20,"summon_p":30,"ember":15,"wall":20,"dive":18,"flame":18,"shell":20,"sever":18,"rain":24,"command":30}
			e.skills[key]=time+float(periods.get(key,20))*(.9 if e.id=="D7" and e.phases.has("65") else 1)
			if _boss(e):e.cast_gap=time+4;break

func _summon_group(e: Dictionary, ids: Array, at_start: bool) -> void:
	for i in range(ids.size()):
		var r=e.route
		if at_start:r=str(ground_route_ids[i%ground_route_ids.size()])
		_spawn(str(ids[i]),r,0 if at_start else e.progress,1,true)
	_fx("summon",e.pos,e.pos,0,{"time":.6})

func _enemy_friends(e: Dictionary, radius: float, exclude_self: bool = false) -> Array:
	var result: Array=[]
	for other in enemies:
		if other.hp>0 and not _boss(other) and (not exclude_self or other.uid!=e.uid) and other.pos.distance_to(e.pos)<=radius:result.append(other)
	return result

func _trigger_enemy_skill(e: Dictionary,key: String) -> bool:
	var target=_nearest_hero(e)
	var blocker=_hero(e.blocked_by)
	match key:
		"summon_g","summon_l","summon_p","command","night":
			var limit=4 if key=="command" else 3
			if int(e.casts.get(key,0))>=limit:return false
			e.casts[key]=int(e.casts.get(key,0))+1
			match key:
				"summon_g":_summon_group(e,["G1","G1","G2"],false)
				"summon_l":_summon_group(e,["L4","L4"],true)
				"summon_p":_summon_group(e,["P1","P1","P2"],false)
				"command":_summon_group(e,["D1","D1"],true)
				"night":night_until=time+8;_summon_group(e,["Wf1","Wf1"],true);events.append({"type":"warning","text":"猎夜：视野暂时缩小"})
		"harden":_status(e,"def",.35,6,"harden")
		"wall":_status(e,"def",.3,6,"wall");_status(e,"res",10,6,"wall")
		"acid":_status(e,"acid",1,99,"acid")
		"soulblade":_status(e,"soulblade",1,99,"soulblade")
		"rally","howl":
			for ally in _enemy_friends(e,2.5 if key=="rally" else 3):
				if key=="rally":_status(ally,"atk",.2,8,str(e.uid));_status(ally,"speed",.15,8,str(e.uid))
				else:_status(ally,"as",25,7,str(e.uid))
			_fx("rally",e.pos,e.pos,0,{"radius":2.5,"time":.7})
		"bubble","shell":
			var friends=_enemy_friends(e,2 if key=="bubble" else INF,true)
			friends.sort_custom(func(a,b):return a.remaining<b.remaining)
			for ally in friends.slice(0,3 if key=="bubble" else 1):_shield(ally,ally.max_hp*(.15 if key=="bubble" else .25),8 if key=="bubble" else 10,str(e.uid))
		"tide":
			for h in heroes:
				if h.pos.distance_to(e.pos)<=2:_status(h,"poison",55,5,str(e.uid),true)
			_fx("poison",e.pos,e.pos,0,{"radius":2,"time":.6})
		"bash":
			if blocker.is_empty():return false
			_damage(blocker,_attack(e)*1.4,"物理",e);_status(blocker,"stun",1,.8,str(e.uid));_fx("hit",e.pos,blocker.pos)
		"mark","screech","darklamp","ember","dive":
			if target.is_empty():return false
			match key:
				"mark":_status(target,"phys_vuln",.15,5,str(e.uid))
				"screech":_status(target,"asdown",15,4,str(e.uid))
				"darklamp":_status(target,"healdown",.25,6,str(e.uid))
				"ember":_damage(target,_attack(e)*1.2,"法术",e);_status(target,"burn",45,4,str(e.uid),true)
				"dive":_damage(target,_attack(e)*1.4,"法术",e);e.stop_until=time+1
			_fx("enemy_skill",e.pos,target.pos,0,{"actor":e.uid})
		"slash":
			var near: Array=[]
			for h in heroes:
				if h.hp>0 and h.pos.distance_to(e.pos)<=1.2:near.append(h)
			near.sort_custom(func(a,b):return a.pos.distance_to(e.pos)<b.pos.distance_to(e.pos))
			if near.is_empty():return false
			for h in near.slice(0,2):_damage(h,_attack(e)*1.5,"物理",e);_fx("slash",e.pos,h.pos,0,{"actor":e.uid,"hostile":true})
		"bomb","quake","mudrain","shadow","mooncut","silence","candle","flame","sever","rain":
			if target.is_empty():return false
			var positions: Array=[]
			var uids: Array=[]
			var warn={"bomb":1.5,"quake":1.8,"mudrain":1.8,"shadow":1.2,"mooncut":1.3,"silence":1.5,"candle":2.0,"flame":1.5,"sever":1.8,"rain":2.0}[key]
			match key:
				"shadow","sever":
					if blocker.is_empty():return false
					positions.append(blocker.pos);uids.append(blocker.uid)
				"quake":positions.append(e.pos)
				"mudrain","rain","candle":
					var ordered=heroes.filter(func(h):return h.hp>0)
					if key=="candle":ordered.sort_custom(func(a,b):return a.uid<b.uid)
					else:ordered.sort_custom(func(a,b):return _attack(a)>_attack(b))
					for h in ordered.slice(0,2):positions.append(h.pos);uids.append(h.uid)
				"mooncut":
					var path=routes[e.route]
					for n in [1,2]:positions.append(path[mini(path.size()-1,int(e.progress)+n)])
				_:positions.append(target.pos);uids.append(target.uid)
			var radius={"bomb":1.0,"quake":2.0,"mudrain":1.0,"shadow":.5,"mooncut":.5,"silence":.5,"candle":.5,"flame":1.5,"sever":.5,"rain":1.0}[key]
			pending.append({"kind":"enemy_cast","at":time+warn,"source":e.uid,"skill":key,"positions":positions,"targets":uids,"radius":radius,"damage":_attack(e),"cancelled":false})
			for pos in positions:_fx("warning",e.pos,pos,0,{"radius":radius,"time":warn,"source":e.uid})
			e.stop_until=time+warn
			if _boss(e):events.append({"type":"warning","text":"首领施法：注意红色预警区域"})
		_:return false
	return true

func _resolve_enemy_cast(e: Dictionary, p: Dictionary) -> void:
	var affected: Array=[]
	if p.skill in ["shadow","silence"]:
		for uid in p.targets:
			var h=_hero(uid)
			if not h.is_empty():affected.append(h)
	else:
		for h in heroes:
			if h.hp<=0:continue
			for pos in p.positions:
				if h.pos.distance_to(pos)<=float(p.radius):affected.append(h);break
	var multipliers={"bomb":1.8,"quake":1.6,"mudrain":1.3,"shadow":2.0,"mooncut":1.7,"silence":0.0,"candle":1.6,"flame":1.3,"sever":1.8,"rain":1.4}
	var dtype="法术" if p.skill in ["mudrain","candle","flame","rain"] else "物理"
	for h in affected:
		if p.skill!="silence":_damage(h,float(p.damage)*float(multipliers[p.skill]),dtype,e)
		match p.skill:
			"quake":_status(h,"stun",1,1,str(e.uid))
			"mudrain":_status(h,"asdown",25,6,str(e.uid))
			"silence":_status(h,"silence",1,5,str(e.uid))
			"candle","sever":_status(h,"healdown",.3,6,str(e.uid))
			"flame":_status(h,"burn",60,4,str(e.uid),true)
	for pos in p.positions:_fx("explosion",e.pos,pos,0,{"radius":p.radius,"time":.45})
