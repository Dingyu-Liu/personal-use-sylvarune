extends SceneTree
var checks := 0
func check(value: bool, label: String) -> void:
	if not value:
		push_error("Audio check failed: " + label)
		quit(1)
	checks += 1
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var script = load("res://game/services/audio_manager.gd")
	check(script != null, "manager parses")
	if script == null: return
	var audio = script.new()
	root.add_child(audio)
	await process_frame
	for bus in ["Music", "Ambience", "SFX", "UI"]:
		check(AudioServer.get_bus_index(bus) >= 0, "bus " + bus)
	for key in ["camp", "battle", "boss", "endless"]:
		var stream = audio._stream("music", key, true)
		check(stream != null, "load music " + key)
		check(stream.get_length() >= 35 and stream.get_length() <= 70, "music duration " + key)
		check(stream is AudioStreamOggVorbis and stream.loop, "music loops " + key)
		audio.start_music(key)
		audio.select_score(true)
		var old = audio._stream("music", key, true)
		check(old is AudioStreamWAV and old.loop_mode == AudioStreamWAV.LOOP_FORWARD,"classic music "+key)
		audio.select_score(false)
	for key in ["cave", "marsh", "forest", "grave", "rift"]:
		var stream = audio._stream("ambience", key, true)
		check(stream != null and stream.get_length() >= 20, "environment " + key)
		audio.set_environment(key)
	for key in audio.SFX_NAMES:
		check(audio._stream("sfx", key) != null, "sfx " + key)
		audio.play_sfx(key)
	audio.set_volume("music", .4, false)
	check(is_equal_approx(audio.volumes.Music, .4), "music volume")
	audio.set_volume("music", .62, false)
	audio.set_paused(true)
	check(audio._paused, "pause flag")
	for player in audio._music_players + audio._environment_players:
		check(player.stream_paused, "paused stream")
	audio.set_paused(false)
	check(not audio._paused, "resume flag")
	audio.stop_all()
	await create_timer(0.3).timeout
	audio._cache.clear()
	audio.queue_free()
	await process_frame
	await process_frame
	print("AUDIO_SMOKE_PASS checks=" + str(checks))
	quit()
