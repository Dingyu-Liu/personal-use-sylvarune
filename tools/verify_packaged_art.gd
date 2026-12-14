extends SceneTree
# Run against the exported pack, without writing the player's progress.
var game
var failures: Array=[]
var checks=0
var clips=0

func _initialize():call_deferred("run")

func check(ok: bool,label: String):
	checks+=1
	if not ok:failures.append(label);push_error(label)

func run():
	game=load("res://main.tscn").instantiate()
	root.add_child(game)
	game.store=load("res://game/services/progress_store.gd").new(game.content,"user://unused_packaged_art_smoke.json")
	game.transition_enabled=false
	check(game.screen=="camp","Exported camp starts")
	for name in ["camp","cave","marsh","forest","grave","rift"]:
		check(load("res://assets/dawn/"+name+".webp") is Texture2D,"Exported scene "+name)
	for id in game.content.stage_maps:
		check(load("res://assets/dawn/"+id+".webp") is Texture2D,"Exported terrain "+id)
	for key in ["camp","battle","boss","endless"]:
		var stream=game.audio._stream("music",key,true)
		check(stream!=null and stream.get_length()>35,"Exported music "+key)
	for group in ["characters","enemies"]:
		var friendly=group=="characters"
		var units=game.art_manifest.get(group,{})
		check(units.size()==(18 if friendly else 35),"Exported "+group+" count")
		for id in units:
			for fullbody in [false,true]:
				var path=game.portrait_image_path(id,not friendly,fullbody)
				check(path.begins_with("res://assets/delivered/") and game.portrait_texture(path)!=null,"Exported portrait "+group+" "+id)
			var meta=game.view.animation_meta(id,friendly)
			check(not meta.is_empty(),"Exported metadata "+group+" "+id)
			for state in meta.get("states",{}):
				var clip=game.view.animation_clip(id,friendly,state)
				clips+=1
				check(not clip.is_empty() and clip.path.begins_with("res://assets/delivered/") and clip.sheet!=null,"Exported animation "+group+" "+id+" "+state)
			game.clear_portrait_cache()
			game.view.animation_clips.clear()
			game.view.animation_metadata.clear()
			game.view.textures.clear()
	check(clips==283,"All exported animation sheets resolve")
	for language in ["zh","en"]:
		var lore=game.archives.books[language]
		check(lore.characters.size()==18 and lore.chapters.size()==5 and lore.stages.size()==25,"Exported complete lore "+language)
		for id in lore.characters:
			var character=lore.characters[id]
			check(character.story.length()>500 and character.history.length()>100,"Exported full dossier "+language+id)
			check(game.portrait_texture(character.gallery)!=null,"Exported gallery "+language+id)
			game.clear_portrait_cache()
		for stage in lore.stages:
			check(lore.stages[stage].body.length()>100 and lore.stages[stage].dialogue.count("**")>=6,"Exported full stage story "+language+stage)
	check(not FileAccess.file_exists("res://narrative_source/source-audit.json"),"Source manuscripts and translation cache excluded from runtime")
	game.enter_stage(0,false)
	game.launch_prepared()
	await process_frame
	check(game.screen=="battle" and game.sim!=null,"Exported battle starts")
	game.open_stage_story()
	check(game.story_open and game.battle_has_modal() and game.archives.stage_text(game).body.length()>200,"Exported battle story resolves")
	game.archives.close_stage_story()
	check(not game.story_open,"Exported battle story closes")
	check(game.view.animation_sample("A1",true,"skill",0,.2).path.begins_with("res://assets/delivered/characters/"),"Exported hero skill")
	check(game.view.animation_sample("G1",false,"walk",1,.2,true).path.begins_with("res://assets/delivered/enemies/"),"Exported enemy walk")
	print(JSON.stringify({"checks":checks,"clips":clips,"failures":failures,"method":"Exported pack via bundled runtime; isolated progress; no physical phone claim"}))
	game.buttons.clear()
	if game.audio:
		game.audio.stop_all()
		# Allow the mixer to drain the last bus buffers before freeing players.
		await create_timer(0.5).timeout
	game.queue_free()
	game=null
	# Release this coroutine's local texture references before engine shutdown.
	call_deferred("finish")

func finish():
	await create_timer(.65).timeout
	quit(0 if failures.is_empty() else 1)
