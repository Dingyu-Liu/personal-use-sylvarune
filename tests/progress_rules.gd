extends SceneTree
const Store=preload("res://game/services/progress_store.gd")
var checks=0
var failures: Array=[]
func check(ok: bool,label: String):
	checks+=1
	if not ok: failures.append(label);push_error(label)
func _initialize():
	var data=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	var path="user://temporary_progress_verification.json"
	if FileAccess.file_exists(path): DirAccess.remove_absolute(path)
	var s=Store.new(data,path)
	check(s.profile.unlocked.size()==6,"six starters")
	check(s.stage_open(0) and not s.stage_open(1),"sequential gate")
	var reward=s.complete(data.stages[0],3,{"damage_taken":99999,"damage":100})
	check(reward.qp==50 and s.profile.qp==50,"first clear and first perfect rewards")
	check(s.stage_open(1),"unlock next")
	check(float(s.profile.stats.get("damage_taken",0))==0,"achievement counters start after chapter gate")
	var loaded=Store.new(data,path)
	check(loaded.profile.stars["1-1"]==3 and loaded.profile.qp==50,"atomic save round trip")
	loaded.complete(data.stages[0],2,{})
	check(loaded.profile.stars["1-1"]==3 and loaded.profile.qp==60,"best stars retained and repeat reward")
	loaded.complete(data.stages[2],1,{})
	check("A2" in loaded.profile.unlocked,"story hero unlock")
	loaded.start_endless(Store.INITIAL)
	var run=loaded.profile.endless
	var last=""
	for n in range(1,1001):
		run.last_boss=last
		var stage=loaded.make_endless(n,654321,run)
		var same=loaded.make_endless(n,654321,run)
		check(stage==same,"seed reproducible %d"%n)
		var count=0;var boss=0
		for wave in stage.waves:
			for group in wave.groups:
				count+=group.count
				if str(group.enemy_id).ends_with("7"): boss+=group.count
		check(count==24+int(floor(3*n+4*sqrt(n))),"count %d"%n)
		check(boss==(1 if n%5==0 else 0),"boss cadence %d"%n)
		check(is_finite(stage.enemy_hp_multiplier) and stage.enemy_speed_multiplier<=1.35,"finite scaling %d"%n)
		if n%5==0:
			check(stage.boss!=last,"boss repetition %d"%n)
			last=stage.boss
		run.stage=n
		var offers=loaded.make_offers(run)
		var unique={}
		for id in offers:unique[id]=true
		check(offers.size()==5 and unique.size()==5,"five unique offers %d"%n)
	run.stage=1
	loaded.endless_won(17,"")
	var original=run.offers.duplicate()
	check(loaded.choose_buff(original[0]),"first buff accepted")
	var reload=Store.new(data,path)
	check(reload.profile.endless.offers==original and reload.profile.endless.chosen.size()==1,"mid choice persisted")
	check(not reload.choose_buff(original[0]),"duplicate pick rejected")
	check(reload.choose_buff(original[1]),"second pick accepted")
	check(reload.profile.endless.stage==2 and not reload.profile.endless.pending,"exactly two advance")
	check(not reload.choose_buff(original[2]),"third pick rejected")
	check(reload.profile.endless.core==17,"core carried across stages")
	var output={"checks":checks,"failures":failures,"generated_stages":1000,"save_round_trip":true}
	FileAccess.open("res://tests/progress_rules_results.json",FileAccess.WRITE).store_string(JSON.stringify(output,"\t"))
	DirAccess.remove_absolute(path)
	print(JSON.stringify(output))
	quit(0 if failures.is_empty() else 1)
