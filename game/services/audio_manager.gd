extends Node
class_name ForestAudio
## Offline original music, ambience and combat cues. No network or SDK dependency.
## Equal-power transitions between tracks. Long recordings stream from Ogg.
## Original WAV tracks remain selectable, and alerts take priority over attacks.

const ROOT := "res://assets/audio/"
const MUSIC := {"camp": "camp", "battle": "battle", "boss": "boss", "endless": "endless", "final": "endless", "final_boss": "endless"}
const ENVIRONMENTS := {"cave": "cave", "marsh": "marsh", "forest": "forest", "grave": "grave", "rift": "rift"}
const ALIASES := {
	"tap": "ui_confirm", "confirm": "ui_confirm", "cancel": "ui_cancel", "page": "ui_page",
	"deploy": "deploy", "insufficient": "insufficient", "retreat": "retreat", "death": "down",
	"arrow": "bow", "crossbow": "crossbow", "melee": "blade", "sword": "blade", "axe": "blade",
	"shield": "shield", "fire": "fireball", "ice": "ice", "lightning": "lightning", "wind": "wind_blade",
	"heal": "heal", "buff": "buff", "spawn": "enemy_spawn", "elite": "elite_warning",
	"boss_cast": "boss_cast", "core": "core_damage", "core_hit": "core_damage", "win": "victory",
	"lose": "defeat", "unlock": "unlock", "ui_click": "ui_confirm", "hit": "blade"
}
const SFX_NAMES := ["ui_hover", "ui_scroll", "ui_pick", "ui_slot", "ui_remove", "ui_save", "ui_transition", "ui_error", "ui_direction", "ui_confirm", "ui_cancel", "ui_page", "deploy", "insufficient", "retreat", "down", "bow", "crossbow", "blade", "shield", "fireball", "ice", "lightning", "wind_blade", "heal", "buff", "enemy_spawn", "elite_warning", "boss_cast", "core_damage", "victory", "defeat", "unlock"]
const CRITICAL := ["elite_warning", "boss_cast", "core_damage", "victory", "defeat"]
const MAX_VOICES := 12

var volumes := {"Music": 0.62, "Ambience": 0.38, "SFX": 0.72, "UI": 0.68}
var _cache: Dictionary = {}
var classic_score := false
var _pitch_rng := RandomNumberGenerator.new()
var _alert_tween: Tween
var _music_players: Array[AudioStreamPlayer] = []
var _environment_players: Array[AudioStreamPlayer] = []
var _voices: Array[AudioStreamPlayer] = []
var _music_slot := 0
var _environment_slot := 0
var _current_music := ""
var _current_environment := ""
var _paused := false
var _last_sfx: Dictionary = {}
var _music_tween: Tween
var _environment_tween: Tween

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_load_settings()
	for bus in volumes:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
		_apply_volume(bus)
	for i in range(2):
		_music_players.append(_player("Music"))
		_environment_players.append(_player("Ambience"))
	for i in range(MAX_VOICES):
		_voices.append(_player("SFX"))

func _player(bus: String) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.bus = bus
	player.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(player)
	return player

func _stream(category: String, key: String, looping: bool = false) -> AudioStream:
	var path := ROOT + category + "/" + key + ".wav"
	if category=="music" and not classic_score:
		path=ROOT+"dawn/"+key+".ogg"
	if _cache.has(path):
		return _cache[path]
	if not ResourceLoader.exists(path):
		push_warning("Audio asset missing: " + path)
		return null
	var stream := load(path) as AudioStream
	if stream is AudioStreamWAV:
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD if looping else AudioStreamWAV.LOOP_DISABLED
		if looping:
			stream.loop_begin = 0
			stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
	elif stream is AudioStreamOggVorbis:
		stream.loop=looping
	if not looping:_cache[path] = stream
	return stream

func select_score(classic: bool) -> void:
	if classic_score==classic:return
	classic_score=classic
	var track=_current_music
	_current_music=""
	if not track.is_empty():start_music(track)

func _crossfade(old: AudioStreamPlayer, next: AudioStreamPlayer) -> Tween:
	var initial := old.volume_linear
	var fade := create_tween()
	fade.tween_method(func(t: float):
		next.volume_linear=sin(t*PI*0.5)
		old.volume_linear=initial*cos(t*PI*0.5)
	,0.0,1.0,0.85)
	fade.tween_callback(func():
		old.stop()
		old.stream=null
	)
	return fade

func start_music(track: String = "camp") -> void:
	var key: String = MUSIC.get(track, "battle")
	if key == _current_music:
		return
	var stream := _stream("music", key, true)
	if stream == null or _music_players.size() < 2:
		return
	_current_music = key
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	var old := _music_players[_music_slot]
	_music_slot = 1 - _music_slot
	var next := _music_players[_music_slot]
	next.stop()
	next.stream = stream
	next.volume_db = -60.0
	next.play()
	next.stream_paused = _paused
	_music_tween=_crossfade(old,next)

func set_environment(mapid: String) -> void:
	var key: String = ENVIRONMENTS.get(mapid, "forest")
	if key == _current_environment:
		return
	var stream := _stream("ambience", key, true)
	if stream == null or _environment_players.size() < 2:
		return
	_current_environment = key
	if _environment_tween and _environment_tween.is_valid():
		_environment_tween.kill()
	var old := _environment_players[_environment_slot]
	_environment_slot = 1 - _environment_slot
	var next := _environment_players[_environment_slot]
	next.stop()
	next.stream = stream
	next.volume_db = -60.0
	next.play()
	next.stream_paused = _paused
	_environment_tween=_crossfade(old,next)

func play_sfx(name: String) -> void:
	var key: String = ALIASES.get(name, name)
	if key not in SFX_NAMES:
		return
	var is_ui := key.begins_with("ui_") or key == "insufficient" or key == "unlock"
	if _paused and not is_ui:
		return
	var now := Time.get_ticks_msec()
	var critical := key in CRITICAL
	var gap := 120 if key in ["ui_hover","ui_scroll"] else 220 if critical else (45 if is_ui else 85)
	if now - int(_last_sfx.get(key, -10000)) < gap:
		return
	var voice: AudioStreamPlayer = null
	for candidate in _voices:
		if not candidate.playing:
			voice = candidate
			break
	if voice == null and critical:
		for candidate in _voices:
			if not bool(candidate.get_meta("critical", false)):
				voice = candidate
				break
	if voice == null:
		return
	var stream := _stream("sfx", key)
	if stream == null:
		return
	_last_sfx[key] = now
	voice.stop()
	voice.bus = "UI" if is_ui else "SFX"
	voice.set_meta("critical", critical)
	voice.stream = stream
	voice.volume_db = 0.0 if critical or is_ui else -3.0
	voice.pitch_scale = 1.0 if is_ui or critical else _pitch_rng.randf_range(0.95,1.045)
	if critical:
		if _alert_tween and _alert_tween.is_valid():_alert_tween.kill()
		_alert_tween=create_tween()
		_alert_tween.tween_method(_duck,1.0,0.52,0.09)
		_alert_tween.tween_interval(0.32)
		_alert_tween.tween_method(_duck,0.52,1.0,0.56)
	voice.play()

func _duck(scale: float):
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"),linear_to_db(maxf(0.0001,float(volumes.Music)*scale)))

func set_volume(bus: String, value: float, persist: bool=true) -> void:
	var normalized: String = {"music": "Music", "ambience": "Ambience", "sfx": "SFX", "ui": "UI"}.get(bus.to_lower(), bus)
	if not volumes.has(normalized):
		return
	volumes[normalized] = clampf(value, 0.0, 1.0)
	_apply_volume(normalized)
	if persist:_save_settings()

func _apply_volume(bus: String) -> void:
	var index := AudioServer.get_bus_index(bus)
	if index < 0:
		return
	var value := float(volumes[bus])
	AudioServer.set_bus_mute(index, value <= 0.001)
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(value, 0.0001)))

func set_paused(value: bool) -> void:
	_paused = value
	for player in _music_players + _environment_players:
		player.stream_paused = value
	if value:
		for player in _voices:
			player.stop()

func stop_all() -> void:
	if _alert_tween and _alert_tween.is_valid():_alert_tween.kill()
	_apply_volume("Music")
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	if _environment_tween and _environment_tween.is_valid():
		_environment_tween.kill()
	for player in _music_players + _environment_players + _voices:
		player.stop()
		player.stream=null
	_current_music = ""
	_current_environment = ""
	_cache.clear()

func _load_settings() -> void:
	var config := ConfigFile.new()
	if config.load("user://audio_settings.cfg") == OK:
		for bus in volumes:
			volumes[bus] = clampf(float(config.get_value("volume", bus, volumes[bus])), 0.0, 1.0)

func _save_settings() -> void:
	var config := ConfigFile.new()
	for bus in volumes:
		config.set_value("volume", bus, volumes[bus])
	config.save("user://audio_settings.cfg")

func play_ui(kind: String) -> void:
	var key: String={"click":"ui_confirm","cancel":"ui_cancel"}.get(kind,"ui_"+kind)
	play_sfx(key)
