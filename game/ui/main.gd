extends Node2D
const Sim = preload("res://game/simulation/battle_sim.gd")
const Progress = preload("res://game/services/progress_store.gd")
const View = preload("res://game/presentation/battle_view.gd")
const Archive = preload("res://game/ui/archive_view.gd")
const Camp = preload("res://game/ui/camp_view.gd")
const BIOMES=["cave","marsh","forest","grave","rift"]
const BG = Color("081b20")
var camp=Camp.new()
var panel_styles: Dictionary={}
var localized: Dictionary={}
var last_size=Vector2.ZERO
var last_screen=""
var indicator_cache={}
var next_wave_flash=0.0
const PANEL = Color("102b28")
const LINE = Color("36564a")
const WHITE = Color("f2f1df")
const MUTED = Color("adbfba")
const GOLD = Color("efce8b")
const MINT = Color("9bd2ad")
var content: Dictionary
var store
var sim
var view
var audio
var archives
var font: Font
var title_font: Font
var screen = "camp"
var buttons: Array = []
var mouse = Vector2.ZERO
var clock_time = 0.0
var quitting=false
var accumulator = 0.0
var speed = 1
var paused = true
var practice = false
var roster_practice = false
var chapter_tab = 0
var selected_roster = "A1"
var selected_enemy = "G1"
var picked = ""
var pending_cell = Vector2i(-1,-1)
var direction = 0
var selected_uid = -1
var inspected_enemy = -1
var stage_index = 0
var battle_stage: Dictionary = {}
var result: Dictionary = {}
var notification = ""
var notification_left = 0.0
var previous_pause = false
var locale = "en"
var translations: Dictionary = {}
var preparation = false
var preparation_endless = false
var preview_layout := ""
var preview_terrain: Texture2D
var prepare_return = "campaign"
var drag_phase = ""
var drag_origin = Vector2.ZERO
var drag_moved = false
var facing_drag = false
var facing_distance = 0.0
var detail_scroll = 0
var touch_controls = OS.has_feature("android") or OS.has_feature("ios")
var touch_scroll_id = -1
var touch_scroll_distance = 0.0
var text_scroll_rects: Array = []
var draft_squad: Array = []
var saved_squad: Array = []
var squad_dirty = false
var squad_mode = ""
var flying_cards: Array = []
var slot_pulses: Dictionary = {}
var backdrop_layer: Node2D
var briefing_open = false
var story_open = false
var feedback_layer: Node2D
var click_rings: Array = []
var hover_key = ""
var transition_time = -1.0
var transition_callback: Callable
var transition_title = ""
var transition_switched = false
var transition_enabled = true
var last_tick_sound = 0.0
var textures: Dictionary = {}
var art_manifest: Dictionary = {}
var portrait_textures: Dictionary = {}
var hero_defs: Dictionary = {}
var enemy_defs: Dictionary = {}
var chapter_names = ["哥布林洞穴","史莱姆沼泽","黑暗森林","幽灵墓场","黯根王座"]
var chapter_subtitles = ["矿尘深处，守住第一道防线","穿过泥雨，寻找失落的雨祭司","点亮灵灯，照见月下的猎影","为无名亡者，留下一盏归灯","旧誓未灭，直面黯根魔王"]
var stories = ["矿道里的魔晶正在侵蚀树根。Lumi带来了第一封求援信：掘王的先遣队已沿林径逼近。先让战士守住弯道，再把射手与医疗安置在侧翼。","雨停了，沼泽却仍在呼吸。千滴之母的酸液正在淹没古老结界。选择干燥的阻挡点，让符火与雨术共同清出一条路。","狼群不再回应古树。点亮灯柱，才能看见追逐月色的影子；不要把所有战力压在一条道路上。","曾经的守林者被契约困在墓场。关闭哀歌石碑，保护治疗阵地，带他们走完最后的归途。","裂隙背后，维萨隆正以森林的生命铸成王座。预警出现时保留部署点，封住裂隙，并准备好轮换承伤者。"]
func _ready():
	# Fractional phone scaling needs filtered glyphs; the battle keeps crisp pixels.
	if touch_controls:texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
	content=JSON.parse_string(FileAccess.get_file_as_string("res://data/design.json"))
	if FileAccess.file_exists("res://assets/delivered/manifest.json"):
		art_manifest=JSON.parse_string(FileAccess.get_file_as_string("res://assets/delivered/manifest.json"))
	if FileAccess.file_exists("res://data/level_maps.json"):
		content.stage_maps=JSON.parse_string(FileAccess.get_file_as_string("res://data/level_maps.json"))
	for h in content.roster: hero_defs[h.id]=h
	for e in content.enemies: enemy_defs[e.id]=e
	store=Progress.new(content)
	locale=str(store.profile.get("language","en"))
	for path in ["res://data/localization_en.json","res://data/ui_en.json","res://data/ui_v12_en.json"]:
		if FileAccess.file_exists(path): translations.merge(JSON.parse_string(FileAccess.get_file_as_string(path)),true)
	translation_keys=translations.keys()
	translation_keys.sort_custom(func(a,b): return a.length()>b.length())
	if not store.profile.has("practice_squad"): store.profile.practice_squad=["A1","F1","D1","W1","H1","S1","F2","D2","A2","H2"]
	font=FontVariation.new(); font.base_font=load("res://assets/fonts/NotoSansSC.ttf"); font.variation_opentype={TextServerManager.get_primary_interface().name_to_tag("wght"):430}
	title_font=FontVariation.new(); title_font.base_font=font.base_font; title_font.variation_opentype={TextServerManager.get_primary_interface().name_to_tag("wght"):600}
	archives=Archive.new();add_child(archives);archives.setup(self)
	backdrop_layer=Node2D.new();backdrop_layer.z_index=-2;add_child(backdrop_layer)
	backdrop_layer.draw.connect(draw_backdrop)
	view=View.new(); view.font=font;view.texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST;view.z_index=-1; add_child(view)
	get_viewport().size_changed.connect(update_layout)
	update_layout()
	if ResourceLoader.exists("res://game/services/audio_manager.gd"):
		audio=load("res://game/services/audio_manager.gd").new(); add_child(audio)
		for bus in store.profile.settings: audio.set_volume(bus,float(store.profile.settings[bus]),false)
		audio.select_score(store.profile.get("classic_score",false))
		audio.start_music("camp")
		audio.set_environment("forest")
	feedback_layer=Node2D.new();feedback_layer.z_index=100;add_child(feedback_layer)
	feedback_layer.draw.connect(draw_feedback)
	DisplayServer.window_set_title("SylvaRune · Oath of the Forest")
	get_tree().auto_accept_quit=false
	get_tree().quit_on_go_back=false
	if "--smoke-battle" in OS.get_cmdline_user_args(): transition_enabled=false; enter_stage(0,true); launch_prepared()
func _notification(what):
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT:
		if sim and sim.state=="running": paused=true
		touch_scroll_id=-1;touch_scroll_distance=0.0
		if drag_phase!="":clear_selection()
		if audio: audio.set_paused(true)
	elif what==NOTIFICATION_APPLICATION_FOCUS_IN:
		if audio: audio.set_paused(false)
	elif what==NOTIFICATION_WM_CLOSE_REQUEST:
		quit_safely()
	elif what==NOTIFICATION_WM_GO_BACK_REQUEST:
		mobile_back()
func mobile_back():
	if transition_time>=0:return
	ui_sound("cancel")
	if archives.navigate_back(self):return
	if screen=="battle":
		if briefing_open:close_briefing()
		elif picked!="" or selected_uid>=0 or inspected_enemy>=0:clear_selection()
		else:paused=true
	elif screen=="camp":quit_safely()
	else:go("camp")
func _process(delta):
	if "--smoke-exit" in OS.get_cmdline_user_args() and Engine.get_process_frames()>15 and not quitting: quit_safely()
	clock_time+=delta
	next_wave_flash=maxf(0.0,next_wave_flash-delta)
	update_presentation(delta)
	update_layout()
	archives.sync_visibility(self)
	notification_left=maxf(0,notification_left-delta)
	if screen=="battle" and sim and not paused and not briefing_open and not story_open and picked=="" and selected_uid<0 and inspected_enemy<0 and sim.state=="running":
		accumulator+=minf(delta,0.2)*speed
		while accumulator>=0.05:
			sim.step(0.05); accumulator-=0.05
			for event in sim.drain_events(): handle_event(event)
			if sim.state in ["victory","defeat"]:
				finish_battle(); break
	if view:
		view.active=screen=="battle"; view.visible=view.active
		view.deployment_id=picked; view.chosen_cell=pending_cell; view.facing=direction; view.selected_uid=selected_uid
		view.pointer=mouse; view.dragging=drag_phase=="card"; view.choosing_facing=drag_phase=="facing"
		view.locale=locale;view.animation_playback_rate=float(speed)
		view.animation_paused=paused or briefing_open or story_open or picked!="" or selected_uid>=0 or inspected_enemy>=0
	queue_redraw()
func handle_event(event: Dictionary):
	var kind=str(event.get("type",event.get("kind","")))
	if view and view.has_method("receive_event"): view.receive_event(event)
	if kind=="wave":
		next_wave_flash=1.35
		if audio:audio.play_sfx("spawn")
	if kind=="warning": toast(str(event.get("message",event.get("text",tr_text("危险预警：留意战场标记")))))
	if kind=="boss_phase": toast(str(event.get("text",tr_text("首领进入下一阶段"))))
	if audio and kind=="enemy_attack":audio.play_sfx("shield")
	if audio and kind in ["warning","boss_phase"]:audio.play_sfx("boss_cast")
	if audio and kind=="attack": audio.play_sfx({"slash":"melee","frost":"ice","sniper":"crossbow","magic":"wind"}.get(event.effect,event.effect))
	if audio and kind in ["deploy","skill","leak","hero_death","retreat","device"]: audio.play_sfx({"skill":"buff","leak":"core_hit","device":"buff","hero_death":"death"}.get(kind,kind))
func _unhandled_input(event):
	if transition_time>=0:return
	if event is InputEventScreenTouch:
		if event.canceled:
			touch_scroll_id=-1;touch_scroll_distance=0.0;clear_selection();return
		if event.pressed and touch_scroll_id<0:
			for rect in text_scroll_rects:
				if rect.has_point(to_local(event.position)):
					touch_scroll_id=event.index;touch_scroll_distance=0.0;break
		elif not event.pressed and event.index==touch_scroll_id:
			touch_scroll_id=-1;touch_scroll_distance=0.0
	if event is InputEventScreenDrag and event.index==touch_scroll_id:
		touch_scroll_distance-=event.relative.y
		var lines=int(touch_scroll_distance/24.0)
		if lines!=0:
			detail_scroll=maxi(0,detail_scroll+lines);touch_scroll_distance-=lines*24.0
			mouse_feedback(to_local(event.position),"scroll")
	if event is InputEventMouseMotion:
		mouse=to_local(event.position)
		if view: view.hovered=view.screen_to_cell(mouse)
		if drag_phase=="card" and mouse.distance_to(drag_origin)>7: drag_moved=true
		if drag_phase=="facing": update_drag_direction(mouse)
		update_hover_feedback()
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode==KEY_ESCAPE and archives.navigate_back(self):
			ui_sound("cancel");return
		if story_open or (screen=="characters" and archives.selected_character!=""):return
		if briefing_open:
			if event.keycode==KEY_ESCAPE:close_briefing()
			return
		if event.keycode==KEY_ESCAPE:
			if screen=="battle":
				if picked!="" or selected_uid>=0 or inspected_enemy>=0: clear_selection()
				else: paused=not paused
			else: go("camp")
		if screen=="battle":
			if event.keycode==KEY_SPACE and sim.state=="running": paused=not paused
			if event.keycode==KEY_R and picked!="": direction=(direction+1)%4
			if event.keycode==KEY_ENTER and pending_cell.x>=0: confirm_deploy()
			if event.keycode==KEY_TAB: speed=3-speed
			if event.keycode==KEY_N:call_wave()
			if event.keycode==KEY_Q and selected_uid>=0: use_skill()
			if event.keycode>=KEY_0 and event.keycode<=KEY_9:
				var i=9 if event.keycode==KEY_0 else event.keycode-KEY_1
				var waiting=deployment_queue()
				if i<waiting.size(): pick_hero(str(waiting[i]))
	if event is InputEventMouseButton and not event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
		mouse=to_local(event.position)
		if drag_phase=="card" and drag_moved:
			finish_card_drag(mouse); return
		if drag_phase=="facing" and facing_drag:
			update_drag_direction(mouse)
			facing_drag=false
			if facing_distance>=16: confirm_deploy()
			return
	if event is InputEventMouseButton and event.pressed:
		mouse=to_local(event.position)
		mouse_feedback(mouse,"scroll" if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] else "cancel" if event.button_index==MOUSE_BUTTON_RIGHT else "click")
		if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and (mouse.x>1010 if screen!="battle" else battle_has_modal()):
			detail_scroll=maxi(0,detail_scroll+(2 if event.button_index==MOUSE_BUTTON_WHEEL_DOWN else -2));return
		if event.button_index==MOUSE_BUTTON_RIGHT:
			if archives.navigate_back(self):return
			if briefing_open:close_briefing()
			else:clear_selection()
			return
		if event.button_index!=MOUSE_BUTTON_LEFT: return
		if screen=="battle" and drag_phase=="facing" and view.contains_screen_point(mouse):
			facing_drag=true; update_drag_direction(mouse); return
		for i in range(buttons.size()-1,-1,-1):
			var b=buttons[i]
			if b.rect.has_point(mouse):
				if b.enabled:
					b.action.call()
				else:
					ui_sound("error")
				return
		if screen=="battle": click_battle()
func go(destination: String):
	briefing_open=false;story_open=false;archives.hide_reader()
	archives.selected_character="";archives.article="";archives.reset_reader()
	if destination!="roster": preparation=false
	if destination=="roster":begin_squad_edit()
	transition_to(func():
		clear_portrait_cache();screen=destination
		if destination!="battle" and view:view.active=false;view.visible=false
		if audio and destination!="battle":audio.start_music("camp");audio.set_environment("")
	, tr_text("林间营地") if destination=="camp" else tr_text("整备防线") if destination=="roster" else "SYLVARUNE")
func toast(message: String):
	notification=message; notification_left=4.5
func tex(path: String):
	if not textures.has(path): textures[path]=load(path) if ResourceLoader.exists(path) else null
	return textures[path]
func text_at(value: String,p: Vector2,size: int=18,color: Color=WHITE,title: bool=false):
	value=tr_text(value)
	var limit=(battle_size().x-24 if screen=="battle" else 1400.0)-p.x
	while (title_font if title else font).get_string_size(value,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x>limit and size>11: size-=1
	draw_string(title_font if title else font,p,value,HORIZONTAL_ALIGNMENT_LEFT,-1,size,color)
func paragraph(value: String,p: Vector2,width: float,size: int=16,color: Color=MUTED,line_height: float=25) -> float:
	value=tr_text(value)
	var line=""; var y=p.y
	var units: Array=[]
	if locale=="en":
		for word in value.replace("\n"," \n ").split(" ",false): units.append(word if word=="\n" else word+" ")
	else:
		for ch in value: units.append(ch)
	for ch in units:
		if ch=="\n" or font.get_string_size(line+ch,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x>width:
			text_at(line,Vector2(p.x,y),size,color); y+=line_height; line="" if ch=="\n" else ch
		else: line+=ch
	if line!="": text_at(line,Vector2(p.x,y),size,color); y+=line_height
	return y
func panel(rect: Rect2,color: Color=PANEL,border: Color=LINE):
	var key=Vector2i(color.to_rgba32(),border.to_rgba32())
	if not panel_styles.has(key):
		if panel_styles.size()>=128:panel_styles.clear()
		var sb=StyleBoxFlat.new()
		sb.bg_color=color;sb.border_color=border
		sb.set_border_width_all(1);sb.set_corner_radius_all(4)
		panel_styles[key]=sb
	draw_style_box(panel_styles[key],rect)
func button(label: String,rect: Rect2,action: Callable,primary: bool=false,enabled: bool=true,small: bool=false):
	label=tr_text(label)
	var hovered=rect.has_point(mouse) and enabled
	var fill=(Color("ffe6ad") if hovered else Color("eccc8e")) if primary else Color("2b594a") if hovered else Color("163733ed")
	if not enabled: fill=Color("122823")
	panel(rect,fill,GOLD if primary else Color("62816a") if hovered else LINE)
	var size=15 if small else 18
	while font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x>rect.size.x-16 and size>10: size-=1
	var c=(BG if primary else WHITE) if enabled else Color("849b95")
	var w=font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x
	text_at(label,rect.position+Vector2((rect.size.x-w)*0.5,(rect.size.y+size)*0.5-3),size,c)
	buttons.append({"rect":rect,"action":action,"enabled":enabled})
func tag(label: String,p: Vector2,color: Color=MINT):
	label=tr_text(label)
	var w=font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,12).x+18
	panel(Rect2(p,Vector2(w,24)),Color("1e3930"),Color("365c46")); text_at(label,p+Vector2(9,17),12,color)
func unit_art(id: String,enemy: bool=false) -> Dictionary:
	return art_manifest.get("enemies" if enemy else "characters",{}).get(id,{})
func portrait_texture(path: String):
	if not portrait_textures.has(path):
		var image=tex(path)
		if image:
			# Pixel sampling belongs to the artwork texture. Phone text can retain
			# linear filtering for fractional canvas scaling without blurring art.
			var canvas=CanvasTexture.new()
			canvas.diffuse_texture=image;canvas.texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
			portrait_textures[path]=canvas
		else:portrait_textures[path]=null
	return portrait_textures[path]
func clear_portrait_cache():
	# Full-size originals are only retained while their screen is in use.
	for path in portrait_textures.keys():textures.erase(path)
	portrait_textures.clear()
func portrait_image_path(id: String,enemy: bool=false,fullbody: bool=false) -> String:
	var entry=unit_art(id,enemy)
	return str(entry.get("portrait" if fullbody else "card",entry.get("portrait","")))
func portrait_source(id: String,enemy: bool=false,fullbody: bool=false) -> Rect2:
	var entry=unit_art(id,enemy)
	if not fullbody and entry.has("card"):
		var card=tex(str(entry.card))
		if card:return Rect2(Vector2.ZERO,card.get_size())
	var bounds: Array=entry.get("portrait_bounds" if fullbody else "card_region",[0,0,96,128])
	return Rect2(bounds[0],bounds[1],bounds[2],bounds[3])
func portrait(id: String,rect: Rect2,enemy: bool=false,fade: float=1.0,fullbody: bool=false):
	var entry=unit_art(id,enemy)
	if entry.is_empty():return
	var image=portrait_texture(portrait_image_path(id,enemy,fullbody))
	if not image:return
	var source=portrait_source(id,enemy,fullbody)
	var factor=minf(rect.size.x/source.size.x,rect.size.y/source.size.y)
	var size=source.size*factor
	var destination=Rect2(rect.position+(rect.size-size)*0.5,size)
	if fullbody and entry.has("shadow"):
		var shadow=portrait_texture(str(entry.shadow))
		if shadow:draw_texture_rect_region(shadow,destination,source,Color(1,1,1,fade))
	draw_texture_rect_region(image,destination,source,Color(1,1,1,fade))
func header(subtitle: String):
	draw_rect(Rect2(0,0,1440,88),Color("0b211e"))
	draw_line(Vector2(32,87),Vector2(1408,87),LINE,1)
	text_at("SYLVARUNE",Vector2(38,39),23,MINT,true)
	text_at(tr_text("森符秘境 · 守林誓约"),Vector2(39,65),14,MUTED)
	text_at(subtitle,Vector2(330,52),21,WHITE)
	text_at(tr_text("守林印记  %d")%int(store.profile.qp),Vector2(1094,50),15,GOLD)
	if screen!="camp": button(tr_text("返回营地"),Rect2(1260,24,140,40),func(): go("camp"),false,true,true)
	else: button(tr_text("设置"),Rect2(1280,24,120,40),func(): go("settings"),false,true,true)
func _draw():
	buttons.clear()
	text_scroll_rects.clear()
	if screen not in ["battle","camp"]:draw_rect(Rect2(-position,battle_size()),Color(0.015,0.072,0.083,0.80))
	match screen:
		"camp": draw_camp()
		"campaign": draw_campaign()
		"roster": draw_roster()
		"codex": draw_codex()
		"journal": draw_journal()
		"settings": draw_settings()
		"characters":archives.draw_characters(self)
		"stories":archives.draw_stories(self)
		"battle": draw_battle_ui()
		"boons": draw_boons()
	if notification_left>0:
		if screen=="battle":
			if not battle_has_modal() and picked=="":
				var width=minf(850,battle_size().x-585)
				panel(Rect2((battle_size().x-width)/2,battle_size().y-165,width,30),Color("254338"),GOLD)
				text_fitted(notification,Vector2((battle_size().x-width)/2+12,battle_size().y-144),width-24,14,WHITE)
		else:
			panel(Rect2(440,20,560,44),Color("254338"),GOLD)
			text_fitted(notification,Vector2(460,48),520,15,WHITE)
func draw_camp():
	camp.draw(self)

func draw_campaign():
	header(tr_text("自由演练  /  全章节开放 · 不计进度") if practice else tr_text("主线战役  /  森林五部曲"))
	text_at(tr_text("选择一道防线"),Vector2(52,146),32,WHITE,true)
	button(tr_text("调整演练编队") if practice else tr_text("调整主线编队"),Rect2(1150,122,240,45),func(): roster_practice=practice; go("roster"),false,true,true)
	text_at(tr_text("演练可使用全部守林者；战斗数值与主线一致。") if practice else tr_text("首次通关获得守林印记，剧情推进解锁新伙伴。每一关都能重试。"),Vector2(53,182),17,MUTED)
	for c in 5:
		var x=48+c*272
		var unlocked_chapter=practice or store.stage_open(c*5)
		panel(Rect2(x,208,254,630),Color("0b2023ed"),GOLD if unlocked_chapter else LINE)
		var picture=tex("res://assets/dawn/card_"+BIOMES[c]+".webp")
		draw_texture_rect(picture,Rect2(x+2,210,250,125),false,Color.WHITE if unlocked_chapter else Color("949da8"))
		draw_rect(Rect2(x+2,210,53,39),Color(0.03,0.07,0.11,0.85))
		text_at("0%d"%(c+1),Vector2(x+12,238),21,GOLD,true)
		text_fitted(chapter_names[c],Vector2(x+15,368),224,22,WHITE,true)
		for local in 5:
			var idx=c*5+local; var s=content.stages[idx]; var y=393+local*85
			var unlocked=practice or store.stage_open(idx)
			var stars=int(store.profile.stars.get(s.id,0))
			button("%s  %s"%[s.id,s.name],Rect2(x+15,y,224,50),func(): enter_stage(idx,practice),local==4 and unlocked,unlocked,true)
			text_at("★".repeat(stars)+"☆".repeat(3-stars) if unlocked else tr_text("前一关通关后开放"),Vector2(x+24,y+68),12,GOLD if unlocked else MUTED)
	text_at(tr_text("首领关额外目标：击败首领。首领进入树心即判失败。"),Vector2(52,868),15,GOLD)
func squad_slot_rect(i: int) -> Rect2:
	return Rect2(52+i*89,196,80,113)
func roster_card_rect(i: int) -> Rect2:
	return Rect2(52+(i%6)*149,407+int(i/6)*145,136,132)
func begin_squad_edit():
	var source: Array=store.profile.get("practice_squad",[]) if roster_practice else store.profile.squad
	draft_squad=source.duplicate();saved_squad=source.duplicate();squad_dirty=false
	squad_mode="practice" if roster_practice else "campaign"
	flying_cards.clear();slot_pulses.clear();detail_scroll=0
func ensure_squad_edit():
	if squad_mode!=("practice" if roster_practice else "campaign"):begin_squad_edit()
func flying(id: String) -> bool:
	for card in flying_cards:
		if card.id==id:return true
	return false
func role_ink(role: String) -> Color:
	return {"射手":Color("96df9c"),"法师":Color("c5abf9"),"医疗":Color("82e4d9"),"盾卫":Color("91bff4"),"战士":Color("f69e7c"),"辅助":Color("edce7f")}.get(role,MINT)
func draw_squad_card(id: String,rect: Rect2,compact: bool=false,dim: bool=false):
	var h=hero_defs[id]
	var ink=role_ink(h.role)
	panel(rect,Color("0d2828").lerp(ink,0.16 if not dim else 0.035),GOLD if rect.has_point(mouse) else Color(ink,0.66 if compact else 0.35))
	draw_rect(Rect2(rect.position+Vector2(1,1),Vector2(rect.size.x-2,3)),Color(ink,0.4 if dim else 0.95))
	portrait(id,Rect2(rect.position+Vector2(8,4),Vector2(rect.size.x-16,69 if compact else 78)),false,0.25 if dim else 1.0)
	text_fitted(tr_text(h.name.split("·")[0]),rect.position+Vector2(8,87 if compact else 98),rect.size.x-16,13 if compact else 16,MUTED if dim else WHITE)
	text_fitted((str(int(h.deploy_cost))+" DP") if compact else tr_text(h.role)+" · "+str(int(h.deploy_cost))+" DP",rect.position+Vector2(8,104 if compact else 120),rect.size.x-16,11,MUTED)
func set_relaxed(enabled: bool):
	var previous=store.profile.get("story_assist",false)
	if previous==enabled:return
	store.profile.story_assist=enabled
	if not store.save():
		store.profile.story_assist=previous
		toast(tr_text("保存失败，请重试"))
		ui_sound("error")
		return
	queue_redraw()

func draw_roster():
	ensure_squad_edit()
	header(tr_text("关卡预览与编队") if preparation else tr_text("守林者编队"))
	text_at(tr_text("编入你的防线"),Vector2(48,137),29,WHITE,true)
	var relaxed=preparation and not preparation_endless and store.profile.get("story_assist",false)
	var hint=tr_text("点击下方卡片加入，点击上方卡片移出。保存后开始游戏。")
	if relaxed:
		hint="+28 starting DP, faster recovery, +4 HP per heart and weaker enemies." if locale=="en" else "初始部署点 +28，回费更快，每个核心生命 +4，敌人减弱。"
	text_fitted(hint,Vector2(48,164),586,14,MINT if relaxed else MUTED)
	if preparation and not preparation_endless:
		button("Standard" if locale=="en" else "标准",Rect2(650,119,140,44),func():set_relaxed(false),not relaxed,true,true)
		button("Relaxed" if locale=="en" else "轻松",Rect2(798,119,150,44),func():set_relaxed(true),relaxed,true,true)
	panel(Rect2(34,179,920,146),Color("0e2823"))
	for i in 10:
		var r=squad_slot_rect(i)
		panel(r,Color("0b201d"),LINE)
		text_at("%02d"%(i+1),r.position+Vector2(8,19),11,Color("557368"))
		draw_line(r.get_center()-Vector2(9,0),r.get_center()+Vector2(9,0),LINE,1)
		draw_line(r.get_center()-Vector2(0,9),r.get_center()+Vector2(0,9),LINE,1)
		if i<draft_squad.size():
			var id=str(draft_squad[i])
			if not flying(id):draw_squad_card(id,r,true)
			buttons.append({"rect":r,"action":func():toggle_squad(id),"enabled":not flying(id)})
		if slot_pulses.has(i):
			var a=float(slot_pulses[i])/0.45
			draw_rect(r.grow((1-a)*7),Color(0.86,0.78,0.48,a),false,2)
	text_at(tr_text("当前编队  %d / 10")%draft_squad.size(),Vector2(49,358),17,GOLD)
	text_at(tr_text("有未保存的调整") if squad_dirty else tr_text("编队已保存"),Vector2(49,384),12,MUTED if squad_dirty else MINT)
	button(tr_text("清空"),Rect2(549,342,103,40),func():clear_squad_draft(),false,not draft_squad.is_empty(),true)
	button(tr_text("还原"),Rect2(664,342,103,40),func():begin_squad_edit(),false,squad_dirty,true)
	button(tr_text("保存编队"),Rect2(779,342,174,40),func():save_squad_draft(),true,squad_dirty and not draft_squad.is_empty() and flying_cards.is_empty(),true)
	for i in content.roster.size():
		var h=content.roster[i];var r=roster_card_rect(i)
		var available=roster_practice or h.id in store.profile.unlocked
		var chosen=h.id in draft_squad
		draw_squad_card(h.id,r,false,chosen or not available)
		if chosen:tag(tr_text("已选"),r.position+Vector2(71,7))
		elif not available:tag(tr_text("未解锁"),r.position+Vector2(61,7),MUTED)
		buttons.append({"rect":r,"action":func():toggle_squad(h.id),"enabled":available and not flying(h.id)})
	text_at(tr_text("演练可用全部角色；主线保留解锁进度。"),Vector2(50,868),12,MUTED)
	draw_stage_preview()
	for card in flying_cards:
		var t=clampf(card.age/card.duration,0,1);var eased=1-pow(1-t,3)
		var from:Rect2=card.from;var to:Rect2=card.to
		var pos=from.position.lerp(to.position,eased)+Vector2(sin(t*PI)*30,-sin(t*PI)*42)
		draw_squad_card(card.id,Rect2(pos,from.size.lerp(to.size,eased)),eased>0.5)
func selected_map() -> Dictionary:
	if preparation:return Sim.resolve_map(content,battle_stage)
	return content.maps[0]
func draw_stage_preview():
	var x=978
	panel(Rect2(x,117,428,757),Color("102923"))
	if not preparation:
		text_at(tr_text("出发前的准备"),Vector2(x+22,166),25,WHITE,true)
		paragraph(tr_text("选择最多十名守林者并保存。进入任意关卡时，还能在这里结合地图与敌情调整编队。"),Vector2(x+22,220),380,18,WHITE,29)
		button(tr_text("选择关卡 →"),Rect2(x+22,813,384,44),func():practice=roster_practice;go("campaign"),true)
		button(tr_text("切换主线编队") if roster_practice else tr_text("切换演练编队"),Rect2(x+22,719,384,44),func():roster_practice=not roster_practice;begin_squad_edit(),false,true,true)
		return
	text_fitted(battle_stage.id+"  /  "+tr_text(battle_stage.name),Vector2(x+20,153),386,22,WHITE,true)
	var m=selected_map();var preview=Rect2(x+20,174,388,222)
	# Canvas draw commands retain only a RID. Keep the current overlay alive through the frame.
	var layout=str(m.get("layout_id",""))
	if preview_layout!=layout:
		preview_layout=layout
		preview_terrain=load("res://assets/dawn/"+layout+".webp") if layout!="" else null
	var image=preview_terrain
	var scene=tex("res://assets/dawn/"+m.id+".webp")
	if scene:
		var src_size=scene.get_size()*Vector2(0.69,0.74)
		draw_texture_rect_region(scene,preview,Rect2((scene.get_size()-src_size)*.5,src_size))
	if not image:image=tex("res://assets/hd/maps/"+m.id+"/background.png")
	if image:draw_texture_rect(image,preview,false)
	var factor=preview.size/Vector2(960,550)
	for route in m.routes.values():
		var points=PackedVector2Array()
		for c in route:points.append(preview.position+(Vector2(30,45)+Vector2(c[0]*60,c[1]*44))*factor)
		draw_polyline(points,Color(0.96,0.70,0.39,0.85),1.4)
		draw_circle(points[0],4,Color("edac7a"))
	var cores=m.get("cores",[{"id":"C1","cell":m.core}])
	for core in cores:
		var cp=preview.position+(Vector2(30,45)+Vector2(core.cell[0]*60,core.cell[1]*44))*factor
		draw_circle(cp,7,Color("bfe3b4"));draw_arc(cp,10,0,TAU,24,Color("f0df9f"),1.3)
		text_at(core.id,cp+Vector2(-7,23),10,WHITE)
	text_at(("%d ROUTES  ·  %d HEARTS  ·  %d WAVES" if locale=="en" else "%d 条地面路线  ·  %d 个核心  ·  %d 波")%[m.routes.size(),cores.size(),battle_stage.waves.size()],Vector2(x+21,422),12,GOLD)
	var description=str(m.get("summary_en" if locale=="en" else "summary_zh",tr_text(m.mechanic)))
	text_block(description,Rect2(x+21,438,384,104),14,WHITE)
	text_at(tr_text("敌人预览"),Vector2(x+21,572),17,MINT,true)
	var enemies:Array=[]
	for wave in battle_stage.waves:
		for group in wave.groups:
			if not group.enemy_id in enemies:enemies.append(group.enemy_id)
	for i in mini(enemies.size(),8):
		var id=enemies[i];var r=Rect2(x+20+(i%4)*98,586+int(i/4)*89,91,81)
		panel(r,Color("17342d"),Color("8d6755") if str(id).ends_with("7") else LINE)
		portrait(id,Rect2(r.position+Vector2(18,1),Vector2(54,51)),true)
		text_fitted(tr_text(enemy_defs[id].name.split("·")[-1]),r.position+Vector2(5,67),81,11,WHITE)
		buttons.append({"rect":r,"action":func():toast(tr_text(enemy_defs[id].name)+" · "+tr_text(enemy_defs[id].tier)),"enabled":true})
	if enemies.size()>8:text_at("+%d"%(enemies.size()-8),Vector2(x+355,768),12,MUTED)
	text_at(tr_text("任一核心失守即失败") if cores.size()>1 else tr_text("守住树心，击退全部波次"),Vector2(x+21,789),13,GOLD)
	button(tr_text("开始游戏 →"),Rect2(x+20,813,388,44),func():launch_prepared(true),true,not squad_dirty and not draft_squad.is_empty() and flying_cards.is_empty())
func toggle_squad(id: String):
	ensure_squad_edit()
	if flying(id):return
	if not roster_practice and not id in store.profile.unlocked:ui_sound("error");return
	var index=0
	for i in content.roster.size():
		if content.roster[i].id==id:index=i;break
	var adding=not id in draft_squad
	var slot=draft_squad.size() if adding else draft_squad.find(id)
	if adding and draft_squad.size()>=10:toast(tr_text("编队最多携带 10 人，请先移出一人"));ui_sound("error");return
	var card_rect=roster_card_rect(index);var slot_rect=squad_slot_rect(slot)
	if adding:draft_squad.append(id)
	else:draft_squad.erase(id)
	flying_cards.append({"id":id,"from":card_rect if adding else slot_rect,"to":slot_rect if adding else card_rect,"age":0.0,"duration":0.42,"adding":adding,"slot":slot})
	squad_dirty=draft_squad!=saved_squad
	ui_sound("pick" if adding else "remove")
func clear_squad_draft():
	draft_squad.clear();flying_cards.clear();squad_dirty=draft_squad!=saved_squad;ui_sound("remove")
func save_squad_draft() -> bool:
	if draft_squad.is_empty() or not flying_cards.is_empty():ui_sound("error");return false
	if roster_practice:store.profile.practice_squad=draft_squad.duplicate()
	else:store.profile.squad=draft_squad.duplicate()
	if not store.save():toast(tr_text("保存失败，请重试"));ui_sound("error");return false
	saved_squad=draft_squad.duplicate();squad_dirty=false;ui_sound("save")
	for i in draft_squad.size():slot_pulses[i]=0.45
	toast(tr_text("编队已保存"));return true
func draw_codex():
	header(tr_text("敌情档案  /  35 种敌人"))
	for c in 5: button(chapter_names[c],Rect2(46+c*270,120,250,44),func(): chapter_tab=c; selected_enemy=content.enemies[c*7].id,chapter_tab==c,true,true)
	for i in 7:
		var e=content.enemies[chapter_tab*7+i]; var x=44+(i%4)*236; var y=201+int(i/4)*286
		panel(Rect2(x,y,220,263),PANEL,GOLD if selected_enemy==e.id else LINE)
		portrait(e.id,Rect2(x+32,y+18,156,151),true,1.0,true)
		text_at(e.name.split("·")[-1],Vector2(x+15,y+199),19,WHITE)
		text_at(e.tier+" · "+(tr_text("空中") if e.air else tr_text("地面")),Vector2(x+15,y+225),14,GOLD)
		text_at("HP %d   DEF %d"%[e.hp,e.defense],Vector2(x+15,y+248),13,MUTED)
		buttons.append({"rect":Rect2(x,y,220,263),"action":func(): selected_enemy=e.id; detail_scroll=0,"enabled":true})
	var e=enemy_defs[selected_enemy]
	panel(Rect2(1010,201,389,640)); text_at(e.name,Vector2(1033,248),24,WHITE,true)
	text_at(tr_text("ATK %d   RES %d   重量 %d")%[e.attack,e.resistance,e.block_weight],Vector2(1033,287),16,MINT)
	text_block(tr_text("主动能力")+"\n"+tr_text(e.active)+"\n\n"+tr_text("被动与机制")+"\n"+tr_text(e.passive),Rect2(1033,330,342,467),16,WHITE)
func draw_journal():
	header(tr_text("守林手记  /  进度与操作"))
	panel(Rect2(50,128,650,710)); text_at(tr_text("每一个名字，都有归途"),Vector2(80,181),30,WHITE,true)
	var achieved=0
	for s in store.profile.stars:
		if store.profile.stars[s]>0: achieved+=1
	var rows=[[tr_text("守住第一封来信"),achieved>=1,tr_text("通关任意主线关卡")],[tr_text("掘王的终结"),int(store.profile.stars.get("1-5",0))>0,tr_text("通关第一章，开放无尽")],[tr_text("十八人的誓约"),store.profile.unlocked.size()==18,tr_text("集齐全部守林者")],[tr_text("未破的防线"),3 in store.profile.stars.values(),tr_text("任意关卡零漏怪通关")],[tr_text("黯根终战"),int(store.profile.stars.get("5-5",0))>0,tr_text("击败终章魔王")],[tr_text("无尽旅人"),int(store.profile.best_endless)>=30,tr_text("无尽守望完成第30关")]]
	for i in rows.size():
		var r=rows[i]; var y=240+i*88
		text_at("✓" if r[1] else "○",Vector2(82,y),24,MINT if r[1] else MUTED)
		text_at(r[0],Vector2(122,y),21,WHITE)
		text_at(r[2],Vector2(122,y+29),15,MUTED)
	panel(Rect2(726,128,664,710)); text_at(tr_text("战术手册"),Vector2(756,181),30,WHITE,true)
	paragraph(tr_text("① 先看道路和高台。战士、盾卫部署在路上；射手、法师、医疗、辅助部署在抬高的平台。\n\n② 拖动底部角色到绿色格后松开，再从落点向上下左右拖动并松开确认朝向。金色格显示覆盖范围。选择期间战斗自动冻结。\n\n③ 敌人会沿固定路线前进。阻挡按重量计算；射手优先攻击离树心更近的合法目标。\n\n④ 点击场上伙伴可释放技能、切换自动技能或撤退。撤退返还本次费用的一半，但需要等待重部署。\n\n⑤ 路线不同、地形不同，解法也不同。注意首领红色预警，在需要时撤退轮换。"),Vector2(756,231),598,18,WHITE,29)
	if touch_controls:
		text_at("Drag a card to a tile; lift, then drag to face." if locale=="en" else "拖动卡片至格子并松手，再拖动选择朝向。",Vector2(756,740),15,GOLD)
		text_at("Back cancels selection or pauses. Swipe text to read." if locale=="en" else "返回键取消选择或暂停；上下滑动阅读长文。",Vector2(756,778),15,GOLD)
	else:
		text_at(tr_text("空格  暂停     Tab  倍速     R  旋转     Enter  部署"),Vector2(756,740),15,GOLD)
		text_at(tr_text("1–9  选择伙伴     Q  技能     Esc / 右键  取消"),Vector2(756,778),15,GOLD)
func draw_settings():
	header(tr_text("设置  /  离线存档"))
	panel(Rect2(214,155,1012,643))
	text_at(tr_text("让森林以你喜欢的方式呼吸"),Vector2(257,219),30,WHITE,true)
	var buses=["Music","Ambience","SFX","UI"]; var names=[tr_text("背景音乐"),tr_text("风雨环境"),tr_text("战斗音效"),tr_text("界面声音")]
	for i in 4:
		var y=282+i*86; var bus=buses[i]; var volume=float(store.profile.settings[bus])
		text_at(names[i],Vector2(259,y+27),21,WHITE)
		for j in 10:
			var v=(j+1)*0.1
			button("",Rect2(482+j*46,y,38,36),func(): set_volume(bus,v),volume>=v)
		button(tr_text("静音"),Rect2(987,y,120,36),func(): set_volume(bus,0),volume==0,true,true)
	text_at(tr_text("Language / 语言"),Vector2(259,660),18,GOLD)
	button("English",Rect2(482,634,180,40),func(): set_language("en"),locale=="en")
	button(tr_text("简体中文"),Rect2(680,634,180,40),func(): set_language("zh"),locale=="zh")
	var classic=store.profile.get("classic_score",false)
	text_at("Soundtrack" if locale=="en" else "配乐版本",Vector2(259,726),18,GOLD)
	button("First Light" if locale=="en" else "林间初光",Rect2(482,699,180,42),func():choose_score(false),not classic)
	button("Classic" if locale=="en" else "经典原声",Rect2(680,699,180,42),func():choose_score(true),classic)
	var reduced=store.profile.get("reduce_motion",false)
	button(("Less motion" if locale=="en" else "减少动态效果")+"  "+(("On" if reduced else "Off") if locale=="en" else ("开" if reduced else "关")),Rect2(895,699,266,42),func():store.profile.reduce_motion=not reduced;store.save(),reduced)
	text_at(("Saved on this device   ·   Pauses in background" if locale=="en" else "本机自动存档  ·  切到后台自动暂停"),Vector2(259,780),15,MUTED)
func choose_score(classic: bool):
	store.profile.classic_score=classic
	if audio:audio.select_score(classic)
	store.save()

func set_volume(bus: String,v: float):
	store.profile.settings[bus]=v; store.save()
	if audio: audio.set_volume(bus,v)
func enter_stage(index: int,training: bool=false):
	stage_index=index; practice=training; roster_practice=training
	battle_stage=content.stages[index].duplicate(true)
	preparation=true; preparation_endless=false
	begin_squad_edit();transition_to(func():clear_portrait_cache();screen="roster",tr_text("整备防线"))
	clear_selection(); paused=true
	view.active=false; view.visible=false
	if audio: audio.start_music("camp"); audio.set_environment("")
func launch_prepared(animate: bool=false):
	if not preparation or squad_dirty or draft_squad.is_empty():return
	if animate:
		transition_to(func():launch_prepared();begin_battle(),tr_text(battle_stage.name));return
	var squad: Array=(store.profile.practice_squad if practice else store.profile.squad).duplicate()
	preparation=false
	if preparation_endless:
		var run=store.profile.endless
		run.squad=squad.duplicate(); store.save()
		start_battle(battle_stage,squad,run.buffs,int(run.seed)+int(run.stage),int(run.core))
	else: start_battle(battle_stage,squad,{},12345+stage_index)
func start_battle(stage: Dictionary,squad: Array,buffs: Dictionary,seed_value: int,core: int=-1):
	notification_left=0;briefing_open=false;story_open=false;archives.hide_reader()
	battle_stage=stage; sim=Sim.new(); sim.setup(content,stage,squad,buffs,seed_value,core,store.profile.get("story_assist",false))
	view.bind(sim,content); view.show_routes=true; view.visible=true
	view.motion_reduced=store.profile.get("reduce_motion",false)
	indicator_cache.clear();next_wave_flash=0.0
	paused=true; speed=1; accumulator=0; picked=""; pending_cell=Vector2i(-1,-1); selected_uid=-1; inspected_enemy=-1; result={}
	screen="battle";update_layout()
	if audio:
		audio.start_music("endless" if stage.get("endless",false) else "boss" if stage.id.ends_with("-5") else "battle")
		audio.set_environment(stage.map_id)
func begin_battle():
	briefing_open=false;story_open=false;archives.hide_reader()
	if sim.state=="ready": sim.start()
	clear_selection(); paused=false; view.show_routes=false
func battle_size() -> Vector2:
	return get_viewport_rect().size
func battle_field_rect() -> Rect2:
	var size=battle_size()
	return Rect2(24,98,size.x-48,size.y-240)
func update_layout():
	var size=battle_size()
	if last_screen==screen and last_size==size:return
	last_screen=screen;last_size=size
	position=Vector2.ZERO if screen=="battle" else (size-Vector2(1440,900))*0.5
	if view and screen=="battle":view.set_display_rect(battle_field_rect())
	if backdrop_layer:backdrop_layer.queue_redraw()
func draw_backdrop():
	var rect=Rect2(-position,battle_size())
	backdrop_layer.draw_rect(rect,BG)
	if screen=="battle":return
	var background=tex("res://assets/dawn/camp.webp")
	if background:
		var factor=maxf(rect.size.x/background.get_width(),rect.size.y/background.get_height())
		var source_size=rect.size/factor
		var source=Rect2((background.get_size()-source_size)*Vector2(0.76,0.47),source_size)
		backdrop_layer.draw_texture_rect_region(background,rect,source)
func battle_dialog_rect() -> Rect2:
	return Rect2((battle_size()-Vector2(379,563))*0.5,Vector2(379,563))
func briefing_rect() -> Rect2:
	return Rect2((battle_size()-Vector2(700,620))*0.5,Vector2(700,620))
func briefing_button_rect() -> Rect2:
	return Rect2(24,20,148,54)
func briefing_close_rect() -> Rect2:
	var rect=briefing_rect()
	return Rect2(rect.end-Vector2(164,67),Vector2(136,44))
func battle_has_modal() -> bool:
	return briefing_open or story_open or selected_uid>=0 or inspected_enemy>=0 or (sim!=null and sim.state in ["victory","defeat"])
func story_button_rect() -> Rect2:
	return Rect2(184,20,148,54)
func open_stage_story():
	clear_selection();briefing_open=false;story_open=true;archives.reset_reader()
func open_briefing():
	clear_selection();story_open=false;archives.hide_reader();briefing_open=true;detail_scroll=0
func close_briefing():
	briefing_open=false;detail_scroll=0
func bench_card_rect(index: int,count: int) -> Rect2:
	var width=minf(132,(battle_size().x-64)/maxi(count,1)-8)
	var start=(battle_size().x-(width+8)*count+8)*0.5
	return Rect2(start+index*(width+8),battle_size().y-122,width,110)
func draw_battle_ui():
	var size=battle_size();var w=size.x;var bottom=size.y
	panel(Rect2(12,10,w-24,76),Color(0.035,0.11,0.095,0.94),LINE)
	button("Briefing" if locale=="en" else "战术简报",briefing_button_rect(),open_briefing)
	button("Stage story" if locale=="en" else "本关剧情",story_button_rect(),open_stage_story)
	text_fitted(battle_stage.id+"  /  "+tr_text(battle_stage.name),Vector2(350,43),w-1250,21,WHITE,true)
	var mode=tr_text("自由演练 · 无进度奖励") if practice else tr_text("无尽守望") if battle_stage.get("endless",false) else tr_text(chapter_names[stage_index/5])
	if sim.stage_data.get("story_assist",false):
		mode=("Relaxed · Practice" if practice else "Relaxed · Campaign") if locale=="en" else ("轻松 · 自由演练" if practice else "轻松 · 主线战役")
	text_fitted(mode,Vector2(350,67),w-1250,13,MUTED)
	text_at(tr_text("树心"),Vector2(w-880,32),12,MUTED)
	if sim.core_states.size()>1:
		for i in sim.core_states.size():
			var heart=sim.core_states[i]
			text_at("%s  %d / %d"%[heart.id,heart.hp,heart.max_hp],Vector2(w-880,43+i*16) if sim.core_states.size()>2 else Vector2(w-880,52+i*20),14 if sim.core_states.size()>2 else 16,MINT if heart.hp>heart.max_hp*0.3 else GOLD)
	else:text_at("%02d / %02d"%[sim.core,sim.max_core],Vector2(w-880,65),26,MINT)
	text_at(tr_text("波次"),Vector2(w-690,32),12,MUTED)
	text_at("%d / %d"%[sim.wave,battle_stage.waves.size()],Vector2(w-690,65),26,GOLD if next_wave_flash>0.0 else WHITE)
	draw_rect(Rect2(w-690,72,97,3),LINE)
	draw_rect(Rect2(w-690,72,97.0*sim.spawn_cursor/maxi(1,sim.spawn_queue.size()),3),GOLD)
	text_at(tr_text("部署点"),Vector2(w-550,32),12,MUTED)
	text_at("%02d"%int(sim.dp),Vector2(w-550,67),32,GOLD)
	text_at("%d / %d"%[sim.heroes.size(),battle_stage.deploy_limit],Vector2(w-435,43),18,MINT)
	text_at("%02d:%02d"%[int(sim.time)/60,int(sim.time)%60],Vector2(w-435,67),14,MUTED)
	button("2×" if speed==2 else "1×",Rect2(w-348,22,70,50),func():speed=3-speed)
	button(tr_text("开始") if sim.state=="ready" else tr_text("继续") if paused else tr_text("暂停"),Rect2(w-266,22,112,50),func():begin_battle() if sim.state=="ready" else toggle_pause(),sim.state=="ready")
	button(tr_text("退出"),Rect2(w-142,22,112,50),func():paused=true;clear_selection();go("camp"))
	panel(Rect2(12,bottom-132,w-24,122),Color(0.035,0.11,0.095,0.94),LINE)
	var waiting=deployment_queue()
	if waiting.is_empty():
		text_fitted(tr_text("全员已部署 · 点击战场角色查看技能或撤退"),Vector2(w*0.5-260,bottom-65),520,18,MUTED)
	for i in waiting.size():
		var id=str(waiting[i]);var h=hero_defs[id];var rect=bench_card_rect(i,waiting.size())
		var x=rect.position.x;var y=rect.position.y;var card_w=rect.size.x
		var cd=float(sim.redeploy.get(id,0));var cost=sim.deploy_cost(id)
		var possible=cd<=0 and sim.dp>=cost
		var tint=role_ink(h.role)
		panel(rect,Color("244b40") if id==picked else PANEL.lerp(tint,0.10 if possible else 0.015),GOLD if id==picked or rect.has_point(mouse) else LINE)
		draw_rect(Rect2(x+2,y+1,(card_w-4)*clampf(sim.dp/maxf(cost,1),0,1),3),tint if possible else Color("748784"))
		portrait(id,Rect2(x+4,y+3,58,61),false,1.0 if possible else 0.42)
		text_at("%d"%((i+1)%10),Vector2(x+8,y+17),11,MUTED)
		text_at(str(cost),Vector2(x+card_w-43,y+29),23,GOLD if possible else MUTED)
		text_at("DP",Vector2(x+card_w-40,y+49),11,MUTED)
		text_fitted(h.name.split("·")[0],Vector2(x+9,y+79),card_w-16,17,WHITE)
		var status=tr_text("等待 %ds")%int(ceil(cd)) if cd>0 else tr_text(h.role)+" · "+(tr_text("地面") if h.block>0 else tr_text("高台"))
		text_fitted(status,Vector2(x+9,y+100),card_w-16,11,MUTED)
		buttons.append({"rect":rect,"action":func():start_card_drag(id),"enabled":not sim.state in ["victory","defeat"]})
	if picked!="":draw_deploy_panel()
	else:
		button(tr_text("隐藏路线") if view.show_routes else tr_text("显示路线"),Rect2(24,bottom-173,146,34),func():view.show_routes=not view.show_routes,false,true,true)
		var inc=sim.incoming_wave()
		if not battle_has_modal() and not paused and notification_left<=0 and not inc.is_empty():
			var lanes=sim.wave_routes.get(inc.wave,[])
			var names=PackedStringArray()
			for lane in lanes:
				names.append(("Air" if locale=="en" else "空中") if lane in sim.air_route_ids else str(lane))
			var lesson=battle_stage.id=="1-1" and sim.wave==0 and sim.heroes.is_empty()
			var hint=(("Drag a card to a lit tile. Lift, then swipe to face." if locale=="en" else "拖动卡片到亮起的格子，松手后再滑动选择朝向。") if lesson else ("Incoming   " if locale=="en" else "来袭路线   ")+"  /  ".join(names))
			var tw=font.get_string_size(hint,HORIZONTAL_ALIGNMENT_LEFT,-1,16).x+38
			panel(Rect2((w-tw)/2,bottom-179,tw,38),Color("0b221feb"),Color(GOLD,.6))
			text_at(hint,Vector2((w-tw)/2+19,bottom-154),16,WHITE)
		if not paused and not battle_has_modal() and not inc.is_empty():
			var rally=("Call wave %d   ·   %ds" if locale=="en" else "提前迎敌  %d  ·  %d秒")%[inc.wave,inc.seconds]
			if inc.bonus>0:rally+="   +%d DP"%inc.bonus
			button(rally,Rect2(w-282,bottom-185,258,46),call_wave,true,true,true)
		if paused and not battle_has_modal():
			panel(Rect2(w*0.5-210,bottom-169,420,30),Color(0.04,0.13,0.11,0.92),LINE)
			text_fitted(tr_text("已暂停 · 可以部署与查看范围"),Vector2(w*0.5-196,bottom-148),392,14,GOLD)
	if battle_has_modal():
		# A modal replaces all background hitboxes while open.
		buttons.clear();text_scroll_rects.clear()
		draw_rect(Rect2(Vector2.ZERO,size),Color(0.015,0.04,0.035,0.65))
		if story_open:archives.draw_stage_story(self)
		elif briefing_open:draw_tactics()
		else:
			panel(battle_dialog_rect(),PANEL,GOLD)
			if sim.state in ["victory","defeat"]:draw_result()
			elif selected_uid>=0:draw_hero_panel()
			elif inspected_enemy>=0:draw_enemy_panel()
func draw_tactics():
	var rect=briefing_rect();var x=rect.position.x+28;var y=rect.position.y
	panel(rect,PANEL,GOLD)
	tag(tr_text("战术简报"),Vector2(x,y+24))
	text_fitted(battle_stage.id+"  /  "+tr_text(battle_stage.name),Vector2(x,y+90),rect.size.x-56,28,WHITE,true)
	var description=stories[int(stage_index/5)] if not battle_stage.get("endless",false) else tr_text("守林者状态在每关重置，树心生命与已选增益会保留。每次胜利后，五份祝福中选择两份继续前行。")
	description=str(sim.map_data.get("summary_en" if locale=="en" else "summary_zh",description))
	var briefing=tr_text(description)+"\n\n"+tr_text("战场机制")+"\n"+tr_text(sim.map_data.mechanic)
	briefing+="\n\n"+("Protect every core. Drag a defender onto a highlighted tile, lift, then drag in a direction to deploy." if locale=="en" else "保护所有树心。拖动角色至高亮格子后松手，再向所需方向拖动确认部署。")
	if battle_stage.id.ends_with("-5") or battle_stage.get("boss","")!="":
		briefing+="\n\n"+tr_text("额外目标：必须击败首领，不能放任其进入树心。")
	text_block(briefing,Rect2(x,y+124,rect.size.x-56,365),18,WHITE)
	text_at(("Battle is frozen while this briefing is open." if locale=="en" else "查看简报期间，战斗时间冻结。"),Vector2(x,y+526),15,MUTED)
	button(tr_text("关闭"),briefing_close_rect(),close_briefing,true)
	if sim.state=="ready":button(tr_text("开始守卫  →"),Rect2(x,y+553,240,44),begin_battle,true)
func coverage(id: String,cell: Vector2i,face: int) -> int:
	var key=str([id,cell,face,sim.next_uid,sim.heroes.size()])
	if indicator_cache.has(key):return indicator_cache[key]
	var cells=sim.range_cells(id,cell,face)
	var amount=0
	if hero_defs[id].role=="医疗":
		for ally in sim.heroes:
			if ally.cell in cells:amount+=1
	else:
		for c in cells:
			if view.roads.has(c):amount+=1
	if indicator_cache.size()>128:indicator_cache.clear()
	indicator_cache[key]=amount
	return amount

func draw_deploy_panel():
	var w=battle_size().x;var bottom=battle_size().y
	panel(Rect2(24,bottom-173,w-48,34),Color(0.04,0.13,0.11,0.96),GOLD)
	var hint=tr_text("拖动角色到绿色可部署格，松开选择位置。") if pending_cell.x<0 else tr_text("从角色所在格向上、下、左或右拖动，松开确认朝向。")
	if pending_cell.x>=0:
		hint="Swipe to face, release to deploy." if locale=="en" else "滑动选方向，松手部署。"
		hint+="  "+(["EAST →","SOUTH ↓","WEST ←","NORTH ↑"][direction] if locale=="en" else ["向右 →","向下 ↓","向左 ←","向上 ↑"][direction])
	if pending_cell.x>=0:
		var n=coverage(picked,pending_cell,direction)
		var label=("Allies in reach" if locale=="en" else "覆盖友军") if hero_defs[picked].role=="医疗" else ("Path tiles in reach" if locale=="en" else "覆盖道路格")
		hint+="     ·     "+label+"  "+str(n)
	text_fitted(tr_text(hero_defs[picked].name.split("·")[0])+"  ·  "+hint,Vector2(38,bottom-150),w-250,15,WHITE)
	button(tr_text("取消选择"),Rect2(w-166,bottom-173,142,34),clear_selection,false,true,true)
func draw_hero_panel():
	var h=find_uid(selected_uid)
	if h.is_empty(): selected_uid=-1; return
	var d=hero_defs[h.id]; var x=battle_dialog_rect().position.x+23;var y=battle_dialog_rect().position.y-126
	tag(tr_text("在场守林者 / ")+d.role,Vector2(x,y+148))
	text_at(d.name,Vector2(x,y+211),25,WHITE,true)
	text_at(tr_text("生命 %d / %d")%[int(h.hp),int(h.max_hp)],Vector2(x,y+253),18,MINT)
	text_at(tr_text("技能持续 %ds")%int(ceil(h.skill_left)) if h.skill_left>0 else tr_text("技能就绪") if h.skill_cd<=0 else tr_text("技能冷却 %ds")%int(ceil(h.skill_cd)),Vector2(x,y+289),18,GOLD)
	text_block(d.active,Rect2(x,y+321,330,150),15,WHITE)
	button(tr_text("释放技能   Q"),Rect2(x,y+490,331,46),func(): use_skill(),true,h.skill_cd<=0 and h.skill_left<=0)
	button(tr_text("自动技能：开启") if h.auto_skill else tr_text("自动技能：关闭"),Rect2(x,y+549,331,42),func(): sim.set_auto(h.uid,not h.auto_skill))
	button(tr_text("撤退 · 返还半数费用"),Rect2(x,y+603,214,45),func(): sim.retreat(h.uid); clear_selection())
	button(tr_text("关闭"),Rect2(x+225,y+603,106,45),func(): clear_selection())
func draw_enemy_panel():
	var e={}
	for enemy in sim.enemies:
		if enemy.uid==inspected_enemy: e=enemy
	if e.is_empty(): inspected_enemy=-1; return
	var d=enemy_defs[e.id]; var x=battle_dialog_rect().position.x+23;var y=battle_dialog_rect().position.y-126
	tag(d.tier+" / "+d.faction,Vector2(x,y+148))
	text_at(d.name,Vector2(x,y+211),24,WHITE,true)
	text_at(tr_text("生命 %d / %d")%[int(e.hp),int(e.max_hp)],Vector2(x,y+252),18,GOLD)
	text_block(tr_text(d.active)+"\n\n"+tr_text(d.passive),Rect2(x,y+296,330,293),15,WHITE)
	button(tr_text("关闭档案"),Rect2(x,y+621,331,44),func(): clear_selection())
func draw_result():
	var won=sim.state=="victory"; var x=battle_dialog_rect().position.x+23;var y=battle_dialog_rect().position.y-126
	tag(tr_text("防线守住了") if won else tr_text("树心需要你"),Vector2(x,y+150))
	text_at(tr_text("守林誓约 · 达成") if won else tr_text("整队，再来一次"),Vector2(x,y+214),28,WHITE,true)
	text_at("★".repeat(result.get("stars",0))+"☆".repeat(3-result.get("stars",0)) if won else tr_text("防线失守"),Vector2(x,y+273),36,GOLD)
	text_at(tr_text("击败 %d   ·   漏过 %d   ·   %02d:%02d")%[sim.kills,sim.leaks,int(sim.time)/60,int(sim.time)%60],Vector2(x,y+317),16,MUTED)
	var result_y=y+358.0
	if won and not practice:
		text_at(tr_text("获得守林印记 +%d")%int(result.get("qp",0)),Vector2(x,result_y),18,MINT); result_y+=38
		for id in result.get("unlocked",[]):
			text_at(tr_text("新伙伴：")+hero_defs[id].name,Vector2(x,result_y),18,GOLD); result_y+=29
	if not won: paragraph(tr_text("试着调整朝向，让医疗覆盖阻挡者。对高护甲敌人使用法术，把技能留给密集波次或首领。"),Vector2(x,result_y),330,17,WHITE,28)
	if won and battle_stage.get("endless",false): button(tr_text("选择林间祝福  →"),Rect2(x,y+529,331,48),func(): go("boons"),true)
	elif won and stage_index<24: button(tr_text("下一关  →"),Rect2(x,y+529,331,48),func(): enter_stage(stage_index+1,practice),true)
	else: button(tr_text("重新挑战"),Rect2(x,y+529,331,48),func(): retry_battle(),true)
	button(tr_text("重试本关"),Rect2(x,y+591,158,44),func(): retry_battle(),false,not (won and battle_stage.get("endless",false)))
	button(tr_text("返回营地"),Rect2(x+171,y+591,160,44),func(): go("camp"))
func deployment_queue() -> Array:
	var deployed: Dictionary={}
	for h in sim.heroes: deployed[h.id]=true
	return sim.squad.filter(func(id): return not deployed.has(id))
func find_hero(id: String) -> Dictionary:
	for h in sim.heroes:
		if h.id==id: return h
	return {}
func find_uid(uid: int) -> Dictionary:
	for h in sim.heroes:
		if h.uid==uid: return h
	return {}
func pick_hero(id: String):
	var h=find_hero(id)
	if not h.is_empty():
		clear_selection(); selected_uid=h.uid; return
	var cd=float(sim.redeploy.get(id,0))
	if cd>0: toast(tr_text("还需 %d 秒可以重部署")%int(ceil(cd))); return
	if sim.dp<sim.deploy_cost(id): toast(tr_text("部署点不足，继续战斗会每秒恢复部署点")); return
	if sim.heroes.size()>=int(battle_stage.deploy_limit): toast(tr_text("场上人数已达上限，可先撤退一位伙伴")); return
	picked=id; pending_cell=Vector2i(-1,-1); selected_uid=-1; inspected_enemy=-1; direction=0
	drag_phase="card"; drag_origin=mouse; drag_moved=false
func clear_selection():
	picked=""; pending_cell=Vector2i(-1,-1); selected_uid=-1; inspected_enemy=-1
	drag_phase=""; drag_moved=false; facing_drag=false; facing_distance=0; detail_scroll=0
func click_battle():
	if battle_has_modal() or not view.contains_screen_point(mouse):return
	var cell=view.screen_to_cell(mouse)
	if picked!="":
		if cell in sim.available_cells(picked):
			pending_cell=cell; drag_phase="facing"; facing_drag=false; facing_distance=0
		else: toast(tr_text("这个位置不能部署该职业，请选择绿色格"))
		return
	var nearest={}; var closest=36.0*view.scale.x
	for h in sim.heroes:
		var dist=mouse.distance_to(view.point(h.pos)-Vector2(0,20)*view.scale.x)
		if dist<closest: closest=dist; nearest=h
	if not nearest.is_empty(): selected_uid=nearest.uid; inspected_enemy=-1; return
	for e in sim.enemies:
		if not sim.is_visible(e):continue
		var dist=mouse.distance_to(view.point(e.pos)-Vector2(0,16)*view.scale.x)
		if dist<closest: closest=dist; nearest=e
	if not nearest.is_empty(): inspected_enemy=nearest.uid; selected_uid=-1; return
	for kind in ["lamps","totems","fissures"]:
		for c in sim.map_data.special.get(kind,[]):
			if cell==Vector2i(c[0],c[1]):
				var outcome=sim.operate_device(cell); toast(tr_text("装置已操作") if outcome.ok else str(outcome.reason)); return
	clear_selection()
func confirm_deploy():
	if picked=="" or pending_cell.x<0: return
	var outcome=sim.deploy(picked,pending_cell,direction)
	if outcome.ok:
		sim.set_auto(outcome.uid,true)
		if audio: audio.play_sfx("deploy")
		clear_selection()
	else: toast(str(outcome.reason))
func use_skill():
	var outcome=sim.cast_skill(selected_uid)
	if outcome is Dictionary and not outcome.get("ok",false): toast(str(outcome.get("reason",tr_text("技能暂不可用"))))
	else:
		if audio: audio.play_sfx("buff")
		clear_selection()
func call_wave():
	if paused or picked!="" or battle_has_modal():return
	if sim.rally_wave():ui_sound("confirm")

func toggle_pause():
	clear_selection(); paused=not paused
func finish_battle():
	if not result.is_empty(): return
	paused=true; clear_selection()
	var stars=3 if sim.leaks==0 else 2 if sim.core>=sim.max_core*0.5 else 1
	result={"stars":stars if sim.state=="victory" else 0,"qp":0,"unlocked":[]}
	if sim.state=="victory":
		if battle_stage.get("endless",false): store.endless_won(sim.core,battle_stage.get("boss",""))
		elif not practice:
			result.merge(store.complete(battle_stage,stars,sim.statistics),true)
		if audio: audio.play_sfx("victory")
	else:
		if audio: audio.play_sfx("defeat")
		if battle_stage.get("endless",false): store.profile.endless.active=false; store.save()
func retry_battle():
	if battle_stage.get("endless",false):
		if not store.profile.endless.get("active",false): store.start_endless(store.profile.squad)
		launch_endless_stage()
	else: enter_stage(stage_index,practice)
func enter_endless():
	practice=false
	if not store.profile.endless.get("active",false): store.start_endless(store.profile.squad)
	if store.profile.endless.get("pending",false): go("boons")
	else: launch_endless_stage()
func launch_endless_stage():
	var run=store.profile.endless
	if run.is_empty(): return
	var stage=store.make_endless(int(run.stage),int(run.seed),run)
	battle_stage=stage; preparation=true; preparation_endless=true; roster_practice=false
	begin_squad_edit();transition_to(func():clear_portrait_cache();screen="roster",tr_text("整备防线"));clear_selection();paused=true
	view.active=false; view.visible=false
func draw_boons():
	header(tr_text("林间祝福  /  五选二"))
	var run=store.profile.endless
	text_at(tr_text("森林记得你的守护"),Vector2(68,170),42,WHITE,true)
	text_at(tr_text("选择 2 项成长。已经选择 %d / 2  ·  树心 %d / %d  ·  选项和选择会立即保存。")%[run.chosen.size(),run.core,run.max_core],Vector2(70,218),18,MUTED)
	for i in run.offers.size():
		var id=run.offers[i]; var b={}
		for value in content.endless_buffs:
			if value.id==id: b=value
		var x=64+i*265; var chosen=id in run.chosen
		panel(Rect2(x,288,250,407),Color("244b39") if chosen else PANEL,GOLD if chosen else LINE)
		tag(b.category,Vector2(x+21,310))
		text_at("✧",Vector2(x+96,409),64,GOLD,true)
		text_at(b.name,Vector2(x+22,464),25,WHITE,true)
		paragraph(b.effect,Vector2(x+22,504),206,17,MUTED,28)
		button(tr_text("已选 ✓") if chosen else tr_text("接受祝福"),Rect2(x+21,629,208,44),func(): select_boon(id),chosen,not chosen and run.chosen.size()<2)
	if run.chosen.size()>=2:
		button(tr_text("前往第 %d 关  →")%int(run.stage),Rect2(541,755,358,57),func(): launch_endless_stage(),true)
	else: text_at(tr_text("选择会保留到本轮远征结束；离开后可以继续。"),Vector2(489,794),17,GOLD)
func select_boon(id: String):
	if store.choose_buff(id) and audio: audio.play_sfx("buff")

func _exit_tree():
	transition_callback=Callable()
	buttons.clear()
	if is_instance_valid(audio): audio.stop_all()
	if is_instance_valid(view): view.sim=null
	sim=null

func quit_safely():
	if quitting: return
	quitting=true
	paused=true
	if store: store.save()
	if audio: audio.stop_all()
	await get_tree().create_timer(0.15).timeout
	get_tree().quit()

func set_language(code: String):
	locale=code; detail_scroll=0; store.profile.language=code; store.save(); queue_redraw()
func tr_text(value: String) -> String:
	if locale!="en": return value
	if translations.has(value): return str(translations[value])
	if localized.has(value):return localized[value]
	# Avoid scanning every translation key for already-localized labels, clocks and scores.
	var han=false
	for i in value.length():
		var cp=value.unicode_at(i)
		if cp>=0x3400 and cp<=0x9fff:han=true;break
	if not han:return value
	var out=value
	# Templates are localized before interpolation where possible; dynamic fragments
	# are replaced longest-first to keep names and numbers intact.
	for key in translation_keys:
		if out.contains(key): out=out.replace(key,str(translations[key]))
	if localized.size()>=1024:localized.clear()
	localized[value]=out
	return out
var translation_keys: Array=[]
func start_card_drag(id: String):
	pick_hero(id)
	if picked==id:
		drag_phase="card"; drag_origin=mouse; drag_moved=false
func finish_card_drag(at: Vector2):
	if picked=="": return
	var cell=view.screen_to_cell(at)
	if cell in sim.available_cells(picked):
		pending_cell=cell; drag_phase="facing"; facing_drag=false; facing_distance=0
	else:
		toast(tr_text("这个位置不能部署该职业，请选择绿色格"))
		clear_selection()
func update_drag_direction(at: Vector2):
	if pending_cell.x<0: return
	var previous_direction=direction
	var offset=at-view.point(Vector2(pending_cell))
	facing_distance=offset.length()
	if facing_distance<16: return
	direction=(0 if offset.x>=0 else 2) if absf(offset.x)>absf(offset.y) else (1 if offset.y>=0 else 3)
	if direction!=previous_direction:ui_sound("direction")

func text_fitted(value: String,p: Vector2,width: float,size: int,color: Color=WHITE,title: bool=false):
	value=tr_text(value)
	while (title_font if title else font).get_string_size(value,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x>width and size>11: size-=1
	text_at(value,p,size,color,title)
func text_block(value: String,rect: Rect2,size: int=15,color: Color=WHITE):
	value=tr_text(value)
	var lines: Array=[]
	var line=""
	var units: Array=[]
	if locale=="en":
		for word in value.replace("\n"," \n ").split(" ",false): units.append(word if word=="\n" else word+" ")
	else:
		for ch in value: units.append(ch)
	for unit in units:
		if unit=="\n":
			lines.append(line);line=""
		elif font.get_string_size(line+unit,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x>rect.size.x and line!="":
			lines.append(line);line=unit
		else:line+=unit
	if line!="":lines.append(line)
	var line_height=size+9
	var capacity=maxi(1,int((rect.size.y-18)/line_height))
	var start=mini(detail_scroll,maxi(0,lines.size()-capacity))
	for i in mini(capacity,lines.size()-start):
		text_at(lines[start+i],rect.position+Vector2(0,size+i*line_height),size,color)
	if lines.size()>capacity:
		text_scroll_rects.append(rect)
		var hint=("SWIPE TO READ  %d–%d / %d" if locale=="en" else "滑动阅读  %d–%d / %d") if touch_controls else ("SCROLL TO READ  %d–%d / %d" if locale=="en" else "滚动阅读  %d–%d / %d")
		text_at(hint%[start+1,mini(lines.size(),start+capacity),lines.size()],rect.position+Vector2(0,rect.size.y-2),11,GOLD)

func ui_sound(kind: String):
	if not audio:return
	if audio.has_method("play_ui"):audio.play_ui(kind)
	else:audio.play_sfx({"hover":"ui_page","scroll":"ui_page","pick":"ui_confirm","slot":"ui_confirm","remove":"ui_cancel","save":"ui_confirm","transition":"ui_page","error":"insufficient","direction":"ui_page","cancel":"ui_cancel"}.get(kind,"ui_confirm"))
func mouse_feedback(at: Vector2,kind: String):
	click_rings.append({"pos":at,"age":0.0,"kind":kind})
	ui_sound(kind)
func update_hover_feedback():
	var next=""
	for i in range(buttons.size()-1,-1,-1):
		if buttons[i].rect.has_point(mouse):
			next=str(buttons[i].rect);break
	if next!=hover_key:
		hover_key=next
		if next!="":ui_sound("hover")
func transition_to(callback: Callable,title: String):
	if not transition_enabled or store.profile.get("reduce_motion",false):
		callback.call();return
	if transition_time>=0:return
	transition_callback=callback;transition_title=title;transition_time=0.0;transition_switched=false
	ui_sound("transition")
func update_presentation(delta: float):
	for card in flying_cards:card.age+=delta
	for card in flying_cards:
		if card.age>=card.duration:
			if card.adding:slot_pulses[card.slot]=0.45
			ui_sound("slot")
	flying_cards=flying_cards.filter(func(card):return card.age<card.duration)
	for i in slot_pulses.keys():
		slot_pulses[i]-=delta
		if slot_pulses[i]<=0:slot_pulses.erase(i)
	for ring in click_rings:ring.age+=delta
	click_rings=click_rings.filter(func(ring):return ring.age<0.42)
	if transition_time>=0:
		transition_time+=delta
		if transition_time>=0.33 and not transition_switched:
			transition_switched=true
			if transition_callback.is_valid():transition_callback.call()
			transition_callback=Callable()
		if transition_time>=0.85:transition_time=-1.0
	if feedback_layer:feedback_layer.queue_redraw()
func draw_feedback():
	if transition_time>=0:
		var t=transition_time
		var alpha=clampf(t/0.28,0,1) if t<0.33 else clampf((0.85-t)/0.38,0,1)
		feedback_layer.draw_rect(Rect2(-position,battle_size()),Color(0.025,0.075,0.06,alpha))
		for i in int(battle_size().y/61)+2:
			var y=-position.y+70+i*61;var shift=sin(t*3+i)*40
			feedback_layer.draw_line(Vector2(-position.x-70+shift,y),Vector2(battle_size().x-position.x+70+shift,y-70),Color(0.19,0.33,0.25,alpha*0.22),26)
		var title=transition_title
		var width=title_font.get_string_size(title,HORIZONTAL_ALIGNMENT_LEFT,-1,30).x
		feedback_layer.draw_string(title_font,Vector2((battle_size().x-width)/2,battle_size().y/2+4)-position,title,HORIZONTAL_ALIGNMENT_LEFT,-1,30,Color(0.90,0.91,0.77,alpha))
		return
	for ring in click_rings:
		var t=ring.age/0.42
		var color=Color(0.87,0.78,0.46,(1-t)*0.75) if ring.kind!="cancel" else Color(0.76,0.53,0.40,(1-t)*0.75)
		feedback_layer.draw_arc(ring.pos,5+t*22,0,TAU,32,color,1.8)
		feedback_layer.draw_circle(ring.pos,3*(1-t),color)
	for i in range(buttons.size()-1,-1,-1):
		var b=buttons[i]
		if b.rect.has_point(mouse):
			feedback_layer.draw_rect(b.rect.grow(2),Color(0.79,0.83,0.61,0.30 if b.enabled else 0.12),false,1.5)
			break
