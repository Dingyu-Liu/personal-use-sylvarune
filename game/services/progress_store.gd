class_name ProgressStore
extends RefCounted
const SAVE_PATH = "user://forest_defense_v1.json"
const INITIAL = ["A1","F1","D1","W1","H1","S1"]
var save_path: String = SAVE_PATH
var data: Dictionary
var profile: Dictionary = {}
var unlock_stages = {"A2":"1-3","W2":"1-5","F2":"2-2","D2":"2-4","H2":"2-5","A3":"3-2","D3":"3-4","S2":"3-4","W3":"3-5","F3":"4-2","H3":"4-4","S3":"5-3"}
func _init(content: Dictionary, storage_path: String=SAVE_PATH):
	save_path=storage_path
	data = content
	profile = {"version":1,"language":"en","stars":{},"unlocked":INITIAL.duplicate(),"squad":INITIAL.duplicate(),"qp":0,"clears":0,"stats":{},"endless":{},"best_endless":0,"settings":{"Music":0.45,"Ambience":0.45,"SFX":0.6,"UI":0.5},"daily":{},"tutorial":false}
	if FileAccess.file_exists(save_path):
		var saved = JSON.parse_string(FileAccess.get_file_as_string(save_path))
		if saved is Dictionary:
			profile.merge(saved,true)
	refresh_unlocks()
func save() -> bool:
	var tmp = FileAccess.open(save_path+".tmp",FileAccess.WRITE)
	if tmp == null: return false
	tmp.store_string(JSON.stringify(profile,"\t"))
	tmp.flush()
	tmp.close()
	return DirAccess.rename_absolute(save_path+".tmp",save_path) == OK
func refresh_unlocks():
	for id in unlock_stages:
		if int(profile.stars.get(unlock_stages[id],0)) > 0 and not id in profile.unlocked:
			profile.unlocked.append(id)
	var stats: Dictionary = profile.stats
	for rule in [["D2","2-1","damage_taken",30000],["H3","4-1","cleanses",40],["S2","3-1","slow_seconds",300]]:
		if int(profile.stars.get(rule[1],0)) > 0 and float(stats.get(rule[2],0)) >= rule[3] and not rule[0] in profile.unlocked:
			profile.unlocked.append(rule[0])
func stage_open(index: int) -> bool:
	return index == 0 or int(profile.stars.get(data.stages[index-1].id,0)) > 0
func complete(stage: Dictionary, stars: int, stats: Dictionary) -> Dictionary:
	var old = int(profile.stars.get(stage.id,0))
	var eligibility={"damage_taken":int(profile.stars.get("2-1",0))>0,"cleanses":int(profile.stars.get("4-1",0))>0,"slow_seconds":int(profile.stars.get("3-1",0))>0}
	var gained = 0
	if old == 0: gained += 30
	if stars == 3 and old < 3: gained += 20
	if old > 0:
		var date = Time.get_date_string_from_system()
		if int(profile.daily.get(date,0)) < 3:
			gained += 10
			profile.daily[date] = int(profile.daily.get(date,0))+1
	profile.stars[stage.id] = maxi(old,stars)
	profile.qp += gained
	profile.clears += 1
	for k in stats:
		if eligibility.has(k) and not eligibility[k]: continue
		if stats[k] is float or stats[k] is int:
			profile.stats[k] = float(profile.stats.get(k,0))+float(stats[k])
	var before: Array = profile.unlocked.duplicate()
	refresh_unlocks()
	var new_ids = profile.unlocked.filter(func(id): return not id in before)
	save()
	return {"qp":gained,"unlocked":new_ids}
func start_endless(squad: Array):
	profile.endless = {"active":true,"seed":int(Time.get_unix_time_from_system()),"stage":1,"core":20,"max_core":20,"buffs":{},"squad":squad.duplicate(),"offers":[],"chosen":[],"pending":false,"last_boss":"","bonus_dp":0}
	save()
func make_endless(n: int, seed_value: int, run: Dictionary) -> Dictionary:
	var rng = RandomNumberGenerator.new()
	rng.seed = seed_value + n*7919
	var total = 24 + int(floor(3*n+4*sqrt(n)))
	var boss_count = 1 if n % 5 == 0 else 0
	var elite_count = int(floor(total*minf(0.04+0.006*(n-1),0.40)))
	var rem = total-elite_count-boss_count
	var air = int(floor(rem*0.2))
	var adv = int(floor(rem*0.25))
	var normal = rem-air-adv
	var buckets: Array = [[],[],[],[]]
	var prefix = ["G","L","Wf","P","D"]
	var ids: Array = []
	for j in normal: ids.append(prefix[rng.randi_range(0,4)]+str(rng.randi_range(1,2)))
	for j in adv: ids.append(prefix[rng.randi_range(0,4)]+"3")
	for j in air: ids.append(prefix[rng.randi_range(0,4)]+"4")
	for j in elite_count: ids.append(prefix[rng.randi_range(0,4)]+str(rng.randi_range(5,6)))
	# Seeded Fisher-Yates keeps generation reproducible independently of global RNG.
	for j in range(ids.size()-1,0,-1):
		var k = rng.randi_range(0,j)
		var v = ids[j]; ids[j] = ids[k]; ids[k] = v
	for j in ids.size(): buckets[j%4].append(ids[j])
	var boss = ""
	if boss_count:
		var pool = prefix.filter(func(p): return p+"7" != run.get("last_boss",""))
		boss = pool[rng.randi_range(0,pool.size()-1)]+"7"
		buckets[3].append(boss)
	var waves: Array = []
	for wi in 4:
		var counts: Dictionary = {}
		for id in buckets[wi]: counts[id] = counts.get(id,0)+1
		var groups: Array = []
		for id in counts:
			var last = id.right(1)
			groups.append({"enemy_id":id,"count":counts[id],"interval":7.0 if last in ["5","6","7"] else 3.2 if last in ["3","4"] else 2.2,"route":"AIR" if last=="4" else "A" if last=="7" else "ALT","spawn_delay":18 if last=="7" else 0})
		waves.append({"index":wi+1,"groups":groups})
	var stacks = run.get("buffs",{})
	return {"id":"E-%d"%n,"name":"无尽守望 · 第 %d 关"%n,"chapter":0,"map_id":data.maps[int((n-1)/5)%5].id,"layout_id":"%d-%d"%[int((n-1)/5)%5+1,(n-1)%5+1],"endless":true,"core_hp":int(run.get("max_core",20)),"initial_dp":25+int(run.get("bonus_dp",0)),"deploy_limit":8,"enemy_hp_multiplier":(1+0.055*(n-1))*pow(1.018,n-1),"enemy_atk_multiplier":(1+0.035*(n-1))*pow(1.012,n-1),"enemy_def_multiplier":minf(2.2,1+0.012*(n-1)),"enemy_res_add":minf(15,0.18*(n-1)),"enemy_speed_multiplier":minf(1.35,1+0.004*(n-1)),"waves":waves,"scheduled_enemy_count":total,"boss":boss}
func endless_won(core: int, boss: String):
	var run = profile.endless
	run.core = core
	run.bonus_dp = 0
	run.last_boss = boss if boss != "" else run.last_boss
	run.pending = true
	run.chosen = []
	run.offers = make_offers(run)
	profile.best_endless = maxi(int(profile.best_endless),int(run.stage))
	save()
func make_offers(run: Dictionary) -> Array:
	var rng = RandomNumberGenerator.new()
	rng.seed = int(run.seed) + int(run.stage)*13577
	var roles: Array = []
	for h in data.roster:
		if h.id in run.squad: roles.append(h.role)
	var class_buffs = {"B15":"射手","B16":"法师","B17":"盾卫","B18":"战士","B19":"医疗","B20":"辅助","B28":"医疗"}
	var pool: Array = []
	for b in data.endless_buffs:
		if b.max_stacks != null and int(run.buffs.get(b.id,0)) >= int(b.max_stacks): continue
		if class_buffs.has(b.id) and not class_buffs[b.id] in roles: continue
		if b.id == "B25" and not _has_any(run.squad,["A2","F1","W2"]): continue
		if b.id == "B27" and not _has_any(run.squad,["F3","W3"]): continue
		if b.id == "B26" and not _has_any(run.squad,["A3","F2","S2"]): continue
		pool.append(b.id)
	var offers: Array = []
	while offers.size() < 5 and pool.size() > 0:
		var idx = rng.randi_range(0,pool.size()-1)
		offers.append(pool.pop_at(idx))
	return offers
func choose_buff(id: String) -> bool:
	var run = profile.endless
	if not run.get("pending",false) or not id in run.offers or id in run.chosen or run.chosen.size() >= 2: return false
	run.chosen.append(id)
	run.buffs[id] = int(run.buffs.get(id,0))+1
	if id=="B34": run.max_core+=1; run.core+=1
	if id=="B35":
		if run.core >= run.max_core: run.bonus_dp += 2
		else: run.core = mini(run.max_core,run.core+2)
	if run.chosen.size() == 2:
		run.pending = false
		run.stage += 1
	return save()
func _has_any(a: Array, b: Array) -> bool:
	for item in b:
		if item in a: return true
	return false
