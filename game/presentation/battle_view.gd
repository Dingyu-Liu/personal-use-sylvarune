extends Node2D
var sim
var content: Dictionary = {}
var map_data: Dictionary = {}
var active = false
var origin = Vector2(40,168)
var tile = Vector2(60,44)
var hovered = Vector2i(-1,-1)
var deployment_id = ""
var chosen_cell = Vector2i(-1,-1)
var facing = 0
var selected_uid = -1
var show_routes = false
var animation_time = 0.0
var font: Font
var locale = "en"
var pointer = Vector2.ZERO
var dragging = false
var choosing_facing = false
var animation_paused = false
var animation_playback_rate = 1.0
var actor_poses: Dictionary = {}
var last_positions: Dictionary = {}
var moving_directions: Dictionary = {}
var last_moved: Dictionary = {}
var death_ghosts: Array = []
var scene_render: Texture2D
var has_hd_map = false
var textures: Dictionary = {}
var animation_metadata: Dictionary = {}
var animation_clips: Dictionary = {}
var roads: Dictionary = {}
var highs: Dictionary = {}
var decorations: Array = []
var palette = [Color("152d29"),Color("344239"),Color("62826c")]
func bind(battle, data: Dictionary):
	sim = battle; content = data; map_data = sim.map_data
	# Release previous chapter textures before loading a new battle on mobile.
	animation_clips.clear();animation_metadata.clear();textures.clear()
	animation_time=0.0
	actor_poses.clear(); last_positions.clear(); moving_directions.clear(); last_moved.clear(); death_ghosts.clear()
	scene_render=texture("res://assets/hd/levels/"+str(map_data.get("layout_id",""))+"/background.png")
	if not scene_render:scene_render=texture("res://assets/hd/maps/"+map_data.id+"/background.png")
	has_hd_map=scene_render!=null
	roads.clear(); highs.clear(); decorations.clear()
	for route in map_data.routes.values():
		for i in route.size()-1:
			var a = Vector2i(route[i][0],route[i][1]); var b = Vector2i(route[i+1][0],route[i+1][1])
			var direction = Vector2i(sign(b.x-a.x),sign(b.y-a.y))
			while a != b:
				roads[a]=true; a+=direction
			roads[b]=true
	for p in map_data.high: highs[Vector2i(p[0],p[1])]=true
	var rng = RandomNumberGenerator.new(); rng.seed = hash(map_data.id)
	for y in 11:
		for x in 15:
			var c = Vector2i(x,y)
			if not roads.has(c) and not highs.has(c) and rng.randf() < 0.3:
				decorations.append({"cell":c,"type":["tree","rock","crystal"][rng.randi_range(0,2)],"n":rng.randf()})
	match map_data.id:
		"cave": palette = [Color("172e2b"),Color("42544a"),Color("90aa84")]
		"marsh": palette = [Color("173737"),Color("365d52"),Color("8fb590")]
		"forest": palette = [Color("0d2826"),Color("2f4f3e"),Color("7da371")]
		"grave": palette = [Color("1c3038"),Color("4d5a5b"),Color("9eafac")]
		"rift": palette = [Color("271d31"),Color("4d3c4c"),Color("ad7d67")]
	active=true
func texture(path: String):
	if not textures.has(path):
		textures[path] = load(path) if ResourceLoader.exists(path) else null
	return textures[path]
# Unit IDs overlap between the two sides (for example D1), so every asset cache
# key includes the side. The original supplied sheets remain unchanged.
func animation_base(id: String, friendly: bool) -> String:
	return "res://assets/delivered/"+("characters/" if friendly else "enemies/")+id+"/"
func animation_meta(id: String, friendly: bool) -> Dictionary:
	var base=animation_base(id,friendly)
	if not animation_metadata.has(base):
		var path=base+"animations.json"
		var parsed=JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else {}
		animation_metadata[base]=parsed if parsed is Dictionary else {}
	return animation_metadata[base]
func animation_clip(id: String, friendly: bool, requested: String) -> Dictionary:
	var key=animation_base(id,friendly)+requested
	if animation_clips.has(key):return animation_clips[key]
	var meta=animation_meta(id,friendly)
	var states: Dictionary=meta.get("states",{})
	var state=requested
	if not states.has(state):state="attack" if requested=="skill" and states.has("attack") else "idle"
	var spec: Dictionary=states.get(state,{})
	var cell_data: Array=spec.get("cell",meta.get("cell",[96,128]))
	var pivot_data: Array=spec.get("pivot",meta.get("pivot",[48,116]))
	var cell=Vector2(float(cell_data[0]),float(cell_data[1]))
	var pivot=Vector2(float(pivot_data[0]),float(pivot_data[1]))
	var filename=str(spec.get("file",state+"_sheet.png"))
	var path=animation_base(id,friendly)+filename
	var sheet=texture(path)
	if not sheet:
		# Existing projects without the delivered pack can still open. A complete
		# new pack always resolves above and never depends on old preview sprites.
		for folder in ["hd","art"]:
			var fallback="res://assets/"+folder+"/"+("characters/" if friendly else "enemies/")+id+"/"+state+"_sheet.png"
			sheet=texture(fallback)
			if sheet:path=fallback;break
	if not sheet:
		animation_clips[key]={};return {}
	var frames=mini(int(spec.get("frames",sheet.get_width()/cell.x)),int(sheet.get_width()/cell.x))
	var fps=float(meta.get("fps",{}).get(state,4.0 if state=="idle" else 10.0))
	var duration=float(meta.get("duration",{}).get(state,frames/maxf(0.01,fps)))
	var clip={"sheet":sheet,"path":path,"state":state,"frames":maxi(1,frames),"cell":cell,"pivot":pivot,"directions":spec.get("directions",meta.get("directions",["south","west","east","north"])),"fps":maxf(0.01,fps),"duration":maxf(0.01,duration)}
	animation_clips[key]=clip
	return clip
# This sampling helper is also used by visual validation. Looping idle/walk use
# authored fps; one-shot actions use authored duration so every frame is shown.
func animation_sample(id: String, friendly: bool, state: String, direction: int, elapsed: float, looping: bool=false, duration_override: float=-1.0) -> Dictionary:
	var clip=animation_clip(id,friendly,state)
	if clip.is_empty():return {}
	var directions: Array=clip.directions
	var row=directions.find(["east","south","west","north"][posmod(direction,4)])
	if row<0:row=0
	var duration=float(clip.duration) if duration_override<=0 else duration_override
	var frame=posmod(int(floor(maxf(0,elapsed)*float(clip.fps))),int(clip.frames)) if looping else mini(int(clip.frames)-1,int(floor(clampf(elapsed/duration,0,1)*int(clip.frames))))
	return {"sheet":clip.sheet,"path":clip.path,"state":clip.state,"frame":frame,"row":row,"frames":clip.frames,"cell":clip.cell,"pivot":clip.pivot,"duration":duration,"source":Rect2(Vector2(frame*clip.cell.x,row*clip.cell.y),clip.cell)}
func draw_actor_animation(id: String, friendly: bool, state: String, direction: int, elapsed: float, looping: bool, foot: Vector2, size: float, tint: Color=Color.WHITE, duration_override: float=-1.0):
	var sample=animation_sample(id,friendly,state,direction,elapsed,looping,duration_override)
	if sample.is_empty():return
	draw_texture_rect_region(sample.sheet,Rect2(foot-sample.pivot*size,sample.cell*size),sample.source,tint)
func play_actor_pose(unit: Dictionary, friendly: bool, state: String):
	var uid=int(unit.uid)
	var priorities={"hurt":1,"attack":2,"skill":3}
	if actor_poses.has(uid) and int(priorities.get(actor_poses[uid].kind,0))>int(priorities.get(state,0)):return
	var clip=animation_clip(str(unit.id),friendly,state)
	var duration=float(clip.get("duration",0.2 if state=="hurt" else 1.0 if state=="skill" else 0.65))
	if state=="attack":duration=minf(duration,maxf(0.15,float(unit.get("attack_cd",duration))))
	actor_poses[uid]={"kind":state,"remaining":duration,"duration":duration}
# Rendering stays in the original map coordinates. Public helpers translate to
# the parent HUD's coordinates, including its expanded landscape viewport.
const MAP_ART_RECT = Rect2(40,145,960,550)
var display_rect = MAP_ART_RECT
var display_fitted = false
func set_display_rect(rect: Rect2):
	if rect.size.x<=0 or rect.size.y<=0: return
	display_rect=rect
	display_fitted=true
	var factor=minf(rect.size.x/MAP_ART_RECT.size.x,rect.size.y/MAP_ART_RECT.size.y)
	scale=Vector2.ONE*factor
	position=rect.get_center()-MAP_ART_RECT.get_center()*factor
	queue_redraw()
func local_point(cell: Vector2) -> Vector2:
	return origin+Vector2(cell.x*tile.x,cell.y*tile.y)+tile*0.5
func point(cell: Vector2) -> Vector2:
	return transform*local_point(cell)
func screen_to_cell(p: Vector2) -> Vector2i:
	var local=transform.affine_inverse()*p
	return Vector2i(int(floor((local.x-origin.x)/tile.x)),int(floor((local.y-origin.y)/tile.y)))
func contains_screen_point(p: Vector2) -> bool:
	return Rect2(origin,tile*Vector2(15,11)).has_point(transform.affine_inverse()*p)
func fitted_map_rect() -> Rect2:
	return Rect2(transform*MAP_ART_RECT.position,MAP_ART_RECT.size*scale)

func cell_poly(c: Vector2i, height: float=0) -> PackedVector2Array:
	var p=origin+Vector2(c.x*tile.x,c.y*tile.y-height)
	return PackedVector2Array([p,p+Vector2(tile.x,0),p+tile,p+Vector2(0,tile.y)])
func glyph(text_value: String, p: Vector2, size: int, color: Color):
	if font: draw_string(font,p,text_value,HORIZONTAL_ALIGNMENT_LEFT,-1,size,color)
func _process(delta):
	var animation_delta=0.0 if animation_paused else delta*animation_playback_rate
	animation_time+=animation_delta
	if active:
		for uid in actor_poses.keys():
			actor_poses[uid].remaining-=animation_delta
			if actor_poses[uid].remaining<=0: actor_poses.erase(uid)
		for ghost in death_ghosts: ghost.age+=animation_delta
		death_ghosts=death_ghosts.filter(func(g): return g.age<g.duration)
		if sim:
			for unit in sim.heroes+sim.enemies:
				var prev=last_positions.get(unit.uid,unit.pos)
				var movement=unit.pos-prev
				if movement.length()>0.0001:
					last_moved[unit.uid]=sim.time
					moving_directions[unit.uid]=(0 if movement.x>0 else 2) if absf(movement.x)>absf(movement.y) else (1 if movement.y>0 else 3)
				last_positions[unit.uid]=unit.pos
		queue_redraw()
func _draw():
	if not active or sim==null: return
	if display_fitted: draw_landscape_extension()
	if has_hd_map:
		draw_texture_rect(scene_render,MAP_ART_RECT,false)
	# Raised battlefield slab, with separate ground, paths and high platforms.
	if not has_hd_map: draw_colored_polygon(PackedVector2Array([origin+Vector2(0,484),origin+Vector2(944,484),origin+Vector2(944,505),origin+Vector2(0,505)]),Color("071d1b"))
	var range_list: Array = []
	var valid: Array = []
	if deployment_id!="":
		valid=sim.valid_deploy_cells(deployment_id)
		var c=chosen_cell if chosen_cell.x>=0 else hovered
		range_list=sim.range_cells(deployment_id,c,facing)
	else:
		for h in sim.heroes:
			if h.uid==selected_uid:
				for yy in 11:
					for xx in 15:
						if sim.in_range(h,Vector2(xx,yy)): range_list.append(Vector2i(xx,yy))
	for y in 11:
		for x in 15:
			var c = Vector2i(x,y)
			var road = roads.has(c); var high=highs.has(c)
			var noise = sin(x*36.1+y*16.9)*0.025
			var color=palette[1] if road else palette[0]
			color=color.lightened(noise)
			var p=local_point(Vector2(c))
			if not has_hd_map:
				draw_colored_polygon(cell_poly(c),color)
				var tile_kind="road" if road else "ground"
				var tile_texture=texture("res://assets/art/maps/"+map_data.id+"/"+tile_kind+"_"+str((x+y)%3)+".png")
				if tile_texture:
					var q=origin+Vector2(x*tile.x,y*tile.y-14.67)
					draw_texture_rect(tile_texture,Rect2(q,Vector2(64,58.67)),false,Color(0.9,0.94,0.86,0.8) if road else Color(0.7,0.8,0.72,0.5))
				if road:
					for j in 3:
						var n=fmod(abs(sin(x*15+y*37+j*5)*100),1)
						draw_line(p+Vector2(-22+j*18,-8+n*15),p+Vector2(-12+j*18,-8+n*15),palette[2]*Color(1,1,1,0.18),1)
				else:
					for j in 3:
						var n=sin(x*17.0+y*7+j*11)
						var q=p+Vector2(n*22,j*9-10)
						draw_line(q,q+Vector2(3,-5),palette[2]*Color(1,1,1,0.18),1)
				if high:
					draw_colored_polygon(cell_poly(c),Color("182d2c"))
					draw_colored_polygon(cell_poly(c,10),palette[1].lightened(0.14))
					draw_polyline(cell_poly(c,10)+PackedVector2Array([cell_poly(c,10)[0]]),Color("7a9987"),1)
					draw_rect(Rect2(p+Vector2(-6,-16),Vector2(12,5)),Color("b4c7a0"),false,1)
			if c in valid:
				draw_colored_polygon(cell_poly(c,10 if high else 0),Color(0.2,0.8,0.65,0.19))
				draw_polyline(cell_poly(c,10 if high else 0)+PackedVector2Array([cell_poly(c,10 if high else 0)[0]]),Color(0.4,0.86,0.66,0.55),1)
			if c in range_list:
				draw_colored_polygon(cell_poly(c,10 if high else 0),Color(0.85,0.72,0.35,0.28))
			if c==hovered and deployment_id!="":
				draw_polyline(cell_poly(c,10 if high else 0)+PackedVector2Array([cell_poly(c,10 if high else 0)[0]]),Color("f5e2b0"),2)
	# Route arrows are an optional tactical overlay, not a substitute for paths.
	if show_routes:
		for route in map_data.routes.values():
			for i in route.size()-1:
				draw_line(local_point(Vector2(route[i][0],route[i][1])),local_point(Vector2(route[i+1][0],route[i+1][1])),Color(0.9,0.73,0.4,0.48),2)
	var entities: Array=[]
	for d in ([] if has_hd_map else decorations): entities.append({"kind":"decor","pos":Vector2(d.cell),"d":d})
	for h in sim.heroes: entities.append({"kind":"hero","pos":h.pos,"d":h})
	for e in sim.enemies:
		if sim.has_method("is_visible") and not sim.is_visible(e): continue
		entities.append({"kind":"enemy","pos":e.pos,"d":e})
	entities.sort_custom(func(a,b): return a.pos.y<b.pos.y)
	for v in entities:
		var p=local_point(v.pos)
		var d=v.d
		if v.kind=="decor":
			var tex=texture("res://assets/art/maps/"+map_data.id+"/"+d.type+".png")
			if tex:
				var s=Vector2(tex.get_size())*0.55
				draw_texture_rect(tex,Rect2(p-Vector2(s.x*0.5,s.y*0.82),s),false,Color(0.65,0.8,0.71,0.7))
			continue
		var friendly=v.kind=="hero"
		var is_boss=not friendly and str(d.id).ends_with("7")
		var s=0.57 if friendly else 0.74 if is_boss else 0.48
		if friendly and highs.has(d.cell): p.y-=10
		var foot=p
		draw_set_transform(p,0,Vector2(1,0.35))
		draw_circle(Vector2(0,0),21*s,Color(0,0,0,0.45))
		draw_set_transform(Vector2.ZERO)
		if d.get("air",false): p.y-=20+sin(animation_time*3+d.uid)*3
		var pose="walk" if sim.time-float(last_moved.get(d.uid,-1))<0.2 else "idle"
		var actor_direction=int(d.dir) if friendly else int(moving_directions.get(d.uid,0))
		var elapsed=animation_time+float(d.uid)*0.13
		var duration_override=-1.0
		var looping=not actor_poses.has(d.uid)
		if not looping:
			var action=actor_poses[d.uid]
			pose=str(action.kind);elapsed=float(action.duration)-float(action.remaining);duration_override=float(action.duration)
			actor_direction=int(action.get("dir",actor_direction))
		draw_actor_animation(str(d.id),friendly,pose,actor_direction,elapsed,looping,p,s,Color.WHITE,duration_override)
		if friendly:
			var directions=[Vector2.RIGHT,Vector2.DOWN,Vector2.LEFT,Vector2.UP]
			var vec=directions[int(d.dir)]
			draw_line(foot,foot+vec*18,Color("d0dd9c"),2)
			if d.uid==selected_uid:
				draw_arc(foot,22,0,TAU,32,Color("f0d796"),2)
			if d.skill_left>0:
				draw_arc(foot,24,animation_time,animation_time+5,24,Color("99dfbc"),2)
			elif d.skill_cd<=0:
				draw_circle(p+Vector2(18,-45),3,Color("efce7d"))
		var bar_width=54 if is_boss else 32
		var hp_ratio=clampf(float(d.hp)/float(d.max_hp),0,1)
		var hp_pos=p+Vector2(-bar_width/2.0,-65 if is_boss else -54 if friendly else -44)
		draw_rect(Rect2(hp_pos,Vector2(bar_width,4)),Color("0b1715"))
		draw_rect(Rect2(hp_pos,Vector2(bar_width*hp_ratio,4)),Color("8ad4a5") if friendly else Color("e18c78"))
		if sim.shield_total(d)>0: draw_line(hp_pos+Vector2(0,-3),hp_pos+Vector2(bar_width*minf(1,sim.shield_total(d)/d.max_hp),-3),Color("9ce2e9"),2)
		for status in d.get("statuses",[]):
			if status.kind in ["freeze","stun","root"]: draw_arc(foot,19,0,TAU,20,Color("a1dfeb"),2)
		if friendly and not d.blocked.is_empty():
			glyph(("BLK " if locale=="en" else "挡 ")+str(d.blocked.size()),foot+Vector2(-13,18),10,Color("d8e2bd"))
	for key in map_data.special:
		for c in map_data.special[key]:
			var p=local_point(Vector2(c[0],c[1]))
			var device=sim.devices.get("%d,%d"%[c[0],c[1]],{})
			var engaged=device.get("active",false) or device.get("suppressed",false)
			match key:
				"lamps":
					draw_rect(Rect2(p-Vector2(3,26),Vector2(6,28)),Color("698477"))
					draw_circle(p-Vector2(0,27),7,Color("efdc92") if engaged else Color("6e7a65"))
					if engaged: draw_circle(p-Vector2(0,27),16,Color(1,0.9,0.5,0.15))
					glyph(("LIT" if locale=="en" else "已点亮") if engaged else "5 DP",p+Vector2(-17,18),11,Color("d8d7aa"))
				"totems":
					draw_rect(Rect2(p-Vector2(12,27),Vector2(24,30)),Color("71827e"))
					glyph(("OFF" if engaged else "SEAL") if locale=="en" else ("静" if engaged else "封"),p+Vector2(-7,-8),14,Color("c6d8bd"))
				"fissures":
					draw_line(p-Vector2(15,5),p+Vector2(14,7),Color("dc987c"),4)
				"bog": draw_bog(p,c[0]*7+c[1]*13)
				"veins":
					for i in 3: draw_line(p+Vector2(i*6-9,0),p+Vector2(i*6-7,-12-i*3),Color("79c8b0"),3)
	for heart in sim.core_states:
		var core_pos=local_point(Vector2(heart.cell))
		var pulse=0.80+sin(animation_time*2.0)*0.12
		draw_set_transform(core_pos,0,Vector2(1,0.55))
		draw_circle(Vector2.ZERO,27,Color(0.40,0.83,0.62,0.13*pulse))
		draw_arc(Vector2.ZERO,28,0,TAU,40,Color("92d6b2"),3)
		draw_set_transform(Vector2.ZERO)
		var crystal=texture("res://assets/art/maps/"+map_data.id+"/core.png")
		if crystal:draw_texture_rect(crystal,Rect2(core_pos-Vector2(28,55),Vector2(56,64)),false,Color("baf4cc"))
		var label=("HEART " if locale=="en" else "树心 ")+heart.id
		if sim.core_states.size()>1:label+="  %d/%d"%[heart.hp,heart.max_hp]
		var width=font.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,12).x if font else 60
		glyph(label,core_pos+Vector2(-width/2,24),12,Color("d2efd1"))
	for route_name in map_data.routes:
		var c=map_data.routes[route_name][0]; var p=local_point(Vector2(c[0],c[1]))
		draw_arc(p,20,0,TAU,24,Color("e29475"),2)
		glyph(route_name,p+Vector2(-5,5),16,Color("f6c29c"))
	for effect in sim.effects: draw_effect(effect)
	for ghost in death_ghosts:
		var p=local_point(ghost.pos)
		if ghost.friendly and highs.has(Vector2i(ghost.pos)):p.y-=10
		var s=0.57 if ghost.friendly else 0.74 if str(ghost.id).ends_with("7") else 0.48
		var alpha=1.0-clampf((ghost.age/ghost.duration-0.65)/0.35,0,1)
		draw_actor_animation(ghost.id,ghost.friendly,"death",int(ghost.dir),float(ghost.age),false,p,s,Color(1,1,1,alpha),float(ghost.duration))
	if show_routes or deployment_id!="":
		for x in 15: glyph(str(x),origin+Vector2(x*60+26,-7),11,Color("789389"))
		for y in 11: glyph(str(y),origin+Vector2(-19,y*44+26),11,Color("789389"))
	if chosen_cell.x>=0 and deployment_id!="":
		var p=local_point(Vector2(chosen_cell)); var vec=[Vector2.RIGHT,Vector2.DOWN,Vector2.LEFT,Vector2.UP][facing]
		draw_line(p,p+vec*32,Color("ffe5a3"),4)
		draw_circle(p+vec*32,5,Color("ffe5a3"))
	if map_data.id in ["marsh","forest"]:
		for i in 40:
			var p=origin+Vector2(fmod(i*91.3+animation_time*28,938),fmod(i*54+animation_time*160,484))
			draw_line(p,p+Vector2(-2,7),Color(0.65,0.8,0.8,0.13),1)


	if deployment_id!="": draw_deploy_ghost()

func draw_landscape_extension():
	var local_rect=Rect2(transform.affine_inverse()*display_rect.position,display_rect.size/scale)
	var base=palette[0].darkened(0.12)
	draw_rect(local_rect,base)
	# Broad horizontal atmosphere layers keep the entire viewport part of the scene.
	for band in 22:
		var top=local_rect.position.y+local_rect.size.y*band/22.0
		var glow=sin((band+0.5)*PI/22.0)*0.045
		draw_rect(Rect2(local_rect.position.x,top,local_rect.size.x,local_rect.size.y/22.0+1),palette[2]*Color(1,1,1,glow))
	for side in [-1,1]:
		var boundary=MAP_ART_RECT.position.x if side<0 else MAP_ART_RECT.end.x
		var outer=local_rect.position.x if side<0 else local_rect.end.x
		var width=absf(outer-boundary)
		if width<2: continue
		# Layered silhouettes are scenery only; no duplicate routes or deployment tiles.
		for layer in 3:
			var contour=PackedVector2Array()
			contour.append(Vector2(boundary,local_rect.end.y))
			for j in 13:
				var x=boundary+side*width*j/12.0
				var y=MAP_ART_RECT.position.y+250+layer*74+sin(j*1.31+side+layer*2.4)*30
				contour.append(Vector2(x,y))
			contour.append(Vector2(outer,local_rect.end.y))
			draw_colored_polygon(contour,palette[1].darkened(0.45+layer*0.13))
		var scenery_count=maxi(3,int(width/48))
		for j in scenery_count:
			var fraction=(j+0.45)/float(scenery_count)
			var x=boundary+side*width*fraction
			var y=MAP_ART_RECT.position.y+225+fposmod(j*137.3+side*37,280)
			var p=Vector2(x,y)
			var height=36+fposmod(j*31.7,65)
			var col=palette[0].darkened(0.14+fraction*0.45)
			if map_data.id in ["cave","rift"]:
				draw_colored_polygon(PackedVector2Array([p+Vector2(-17,15),p+Vector2(-12,-height*0.65),p+Vector2(1,-height),p+Vector2(17,-height*0.4),p+Vector2(19,15)]),col)
				draw_line(p+Vector2(1,-height),p+Vector2(5,8),palette[2]*Color(1,1,1,0.18),2)
			elif map_data.id=="grave":
				draw_rect(Rect2(p+Vector2(-13,-height),Vector2(26,height+20)),col)
				draw_line(p+Vector2(-13,-height),p+Vector2(13,-height),palette[2]*Color(1,1,1,0.15),2)
			else:
				draw_line(p+Vector2(0,12),p+Vector2(2,-height),col,7)
				for branch in 4:
					var q=p+Vector2(1,-height+branch*18)
					var breadth=16+branch*7
					draw_colored_polygon(PackedVector2Array([q+Vector2(0,-28),q+Vector2(-breadth,15),q+Vector2(breadth,15)]),col)
			if map_data.id=="marsh":
				draw_set_transform(p+Vector2(0,16),0,Vector2(1,0.2))
				draw_arc(Vector2.ZERO,24,0,TAU,20,palette[2]*Color(1,1,1,0.1),1)
				draw_set_transform(Vector2.ZERO)
		# Slow drifting lights provide atmosphere on the decorative flanks.
		for j in 9:
			var p=Vector2(boundary+side*width*fposmod(j*0.137+0.08,1),MAP_ART_RECT.position.y+80+fposmod(j*83.0-animation_time*3.0,440))
			var alpha=0.12+0.12*sin(animation_time*0.7+j*1.8)
			draw_circle(p,4,palette[2]*Color(1,1,1,alpha*0.2))
			draw_circle(p,1,palette[2]*Color(1,1,1,alpha))

func draw_deploy_ghost():
	var local_pointer=transform.affine_inverse()*pointer
	var p=local_pointer if dragging else local_point(Vector2(chosen_cell)) if chosen_cell.x>=0 else local_pointer
	if chosen_cell.x>=0 and highs.has(chosen_cell): p.y-=10
	var valid=chosen_cell.x>=0 or hovered in sim.valid_deploy_cells(deployment_id)
	draw_set_transform(p,0,Vector2(1,0.4));draw_circle(Vector2.ZERO,22,Color(0.45,0.9,0.7,0.3));draw_set_transform(Vector2.ZERO)
	draw_actor_animation(deployment_id,true,"idle",facing,animation_time,true,p,0.65,Color(1,1,1,0.95) if valid else Color(1,0.55,0.45,0.7))
	if choosing_facing:
		var center=local_point(Vector2(chosen_cell))
		for i in 4:
			var vec=[Vector2.RIGHT,Vector2.DOWN,Vector2.LEFT,Vector2.UP][i]
			var col=Color("ffe8ad") if i==facing else Color(0.8,0.9,0.8,0.4)
			draw_line(center+vec*24,center+vec*61,col,4 if i==facing else 2)
			draw_colored_polygon(PackedVector2Array([center+vec*68,center+vec*53+vec.orthogonal()*6,center+vec*53-vec.orthogonal()*6]),col)
		glyph("DRAG TO FACE · RELEASE" if locale=="en" else "拖动选择朝向 · 松开部署",center+Vector2(-93,89),12,Color("ffe8ad"))

func receive_event(event: Dictionary):
	var kind=str(event.get("type",""))
	if kind in ["attack","enemy_attack"] and event.has("from"):
		var units=sim.heroes if kind=="attack" else sim.enemies
		for unit in units:
			if unit.pos.distance_to(event.from)<0.15:
				play_actor_pose(unit,kind=="attack","attack")
				if kind=="enemy_attack":
					var offset=event.to-event.from
					moving_directions[unit.uid]=(0 if offset.x>=0 else 2) if absf(offset.x)>absf(offset.y) else (1 if offset.y>=0 else 3)
					actor_poses[unit.uid].dir=moving_directions[unit.uid]
				break
	if kind=="hurt" and not actor_poses.has(event.uid):play_actor_pose({"uid":event.uid,"id":event.id},bool(event.get("hero",false)),"hurt")
	if kind=="skill":play_actor_pose({"uid":event.uid,"id":event.id},true,"skill")
	if kind in ["death","hero_death","retreat"]:
		var clip=animation_clip(str(event.id),kind!="death","death")
		death_ghosts.append({"id":str(event.id),"pos":event.pos,"friendly":kind!="death","age":0.0,"duration":float(clip.get("duration",0.7)),"dir":event.get("dir",moving_directions.get(event.get("uid",-1),0))})
		actor_poses.erase(event.get("uid",-1))

func draw_bog(p: Vector2,seed_value: float):
	var t=animation_time+seed_value
	draw_set_transform(p,0,Vector2(1,0.56))
	draw_circle(Vector2.ZERO,23,Color(0.07,0.2,0.17,0.65))
	for j in 3:
		var phase=fposmod(t*0.45+j*0.33,1)
		var center=Vector2(sin(seed_value+j*5)*11,cos(seed_value+j*2)*9)
		draw_arc(center,3+phase*18,0,TAU,32,Color(0.49,0.71,0.48,(1-phase)*0.65),1)
		if phase<0.25: draw_circle(center+Vector2(0,-phase*15),2.5,Color(0.56,0.72,0.4,0.7))
	draw_set_transform(Vector2.ZERO)
	for j in 3:
		var phase=fposmod(t*0.12+j*0.31,1)
		var mist=p+Vector2(sin(t*0.5+j)*14,-phase*33)
		draw_circle(mist,7+phase*10,Color(0.46,0.65,0.37,sin(phase*PI)*0.055))

func draw_effect(effect: Dictionary):
	var kind=str(effect.get("kind",""))
	var duration=maxf(0.1,float(effect.get("duration",0.3)))
	var phase=clampf(1.0-float(effect.get("ttl",0.3))/duration,0,1)
	var alpha=1-phase
	var col=Color("b6e3b0") if kind in ["heal","healing","root"] else Color("b8e9f2") if kind in ["frost","sniper"] else Color("c9b6f4") if kind=="lightning" else Color("f4b46f") if kind in ["fire","explosion"] else Color("e18d7c") if kind=="enemy_attack" else Color("f2d5a0")
	var pos=local_point(Vector2(effect.get("pos",Vector2.ZERO)))
	if kind.contains("warning"):
		draw_set_transform(pos,0,Vector2(1,0.733))
		var radius=float(effect.get("radius",1))*60
		draw_circle(Vector2.ZERO,radius,Color(0.9,0.2,0.1,0.1+sin(animation_time*10)*0.04))
		draw_arc(Vector2.ZERO,radius,0,TAU,48,Color("eb9679"),2)
		draw_arc(Vector2.ZERO,radius-4,-PI/2,-PI/2+TAU*phase,48,Color("ffe6aa"),3)
		draw_set_transform(Vector2.ZERO); return
	if effect.has("from") and effect.has("to"):
		var a=local_point(Vector2(effect.from))-Vector2(0,30);var b=local_point(Vector2(effect.to))-Vector2(0,24)
		var unit=(b-a).normalized(); var tip=a.lerp(b,minf(1,phase*1.8))
		if kind in ["arrow","sniper"]:
			if kind=="arrow": tip.y-=sin(minf(1,phase*1.8)*PI)*12
			draw_line(tip-unit*18,tip,Color(0.95,0.93,0.7,alpha),2)
			draw_line(tip-unit*30,tip-unit*18,Color(0.65,0.91,0.82,alpha*0.4),3)
			draw_colored_polygon(PackedVector2Array([tip+unit*4,tip-unit*3+unit.orthogonal()*3,tip-unit*3-unit.orthogonal()*3]),Color(0.9,1,0.93,alpha))
		elif kind in ["slash","enemy_attack","hit"]:
			var angle=unit.angle()
			for j in 3:
				var c=col; c.a=alpha*(0.8-j*0.2)
				draw_arc(b,17+j*4,angle-1.4+phase*1.2,angle+1.0+phase*1.2,24,c,3-j*0.7)
		elif kind=="lightning":
			var points=PackedVector2Array()
			for j in 9: points.append(a.lerp(b,j/8.0)+unit.orthogonal()*sin(j*5.3+floor(animation_time*18))*8*sin(j*PI/8))
			draw_polyline(points,Color(0.5,0.4,1,alpha*0.25),7)
			draw_polyline(points,Color(0.85,0.9,1,alpha),2)
		elif kind in ["fire","magic","frost","heal"]:
			for j in 6:
				var trail=a.lerp(tip,maxf(0,1-j*0.065))
				trail.y-=sin(phase*PI)*7
				var c=col;c.a=alpha*(1-j/7.0)
				draw_circle(trail,5-j*0.5,c)
			if kind=="heal":
				draw_arc(b,14+phase*10,0,TAU,28,Color(0.7,0.98,0.65,alpha*0.6),2)
		if phase>0.5:
			for j in 6:
				var angle=j*TAU/6+0.3
				var q=b+Vector2.from_angle(angle)*(phase-0.5)*30
				draw_line(q,q+Vector2.from_angle(angle)*4,Color(col,alpha),2)
	if kind in ["skill","explosion","root","rally","summon","poison","rift"]:
		draw_set_transform(pos,0,Vector2(1,0.733))
		var radius=14+phase*float(effect.get("radius",1))*38
		draw_arc(Vector2.ZERO,radius,0,TAU,40,Color(col,alpha*0.8),2)
		draw_arc(Vector2.ZERO,radius*0.8,phase*2,phase*2+5,28,Color(col,alpha*0.3),4)
		draw_set_transform(Vector2.ZERO)
		for j in 9:
			var q=pos+Vector2(sin(j*9.2)*25,-phase*36+cos(j*13.7)*13)
			draw_rect(Rect2(q,Vector2(2,3)),Color(col,alpha*0.7))
