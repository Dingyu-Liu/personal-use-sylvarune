extends RefCounted

const INK=Color("0b2626")
const GOLD=Color("f6d698")
const CREAM=Color("fff3d0")
const SUBTLE=Color("a9c5b9")
const ACCENT=Color("99e6ca")
var display: Font

func _init():
	display=FontVariation.new()
	display.base_font=load("res://assets/fonts/cinzel/cinzel.ttf")
	display.variation_opentype={TextServerManager.get_primary_interface().name_to_tag("wght"):600}

func centered(g,f: Font,label: String,x: float,y: float,size: int,col: Color):
	var p=Vector2(x-f.get_string_size(label,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x/2,y)
	g.draw_string(f,p+Vector2(1,3),label,HORIZONTAL_ALIGNMENT_LEFT,-1,size,Color(0.03,0.09,0.09,0.78))
	g.draw_string(f,p,label,HORIZONTAL_ALIGNMENT_LEFT,-1,size,col)

func diamond(g,p: Vector2,r: float,col: Color):
	g.draw_colored_polygon(PackedVector2Array([p+Vector2.UP*r,p+Vector2.RIGHT*r*0.68,p+Vector2.DOWN*r,p+Vector2.LEFT*r*0.68]),col)

func crest(g,p: Vector2):
	g.draw_arc(p,27,0,TAU,56,Color(GOLD,.53),1.25,true)
	for sign_dir in [-1,1]:
		g.draw_line(p+Vector2(41*sign_dir,0),p+Vector2(176*sign_dir,0),Color(GOLD,.55),1,true)
		diamond(g,p+Vector2(183*sign_dir,0),4,GOLD)
		for i in 3:
			var pt=p+Vector2(sign_dir*(9+i*6),7-i*6)
			g.draw_line(pt,pt+Vector2(-sign_dir*(9+i*6),8),GOLD,1.7,true)
			g.draw_line(pt,pt+Vector2(sign_dir*2,-6),GOLD,1.7,true)
	g.draw_line(p+Vector2(0,-20),p+Vector2(0,22),GOLD,2,true)
	diamond(g,p-Vector2(0,11),10,ACCENT)
	diamond(g,p-Vector2(0,32),4,GOLD)

func item(g,label: String,r: Rect2,action: Callable,enabled: bool=true):
	var hot=enabled and r.has_point(g.mouse)
	var p=r.position
	if hot:g.panel(r,Color(0.09,0.28,0.24,0.75),Color(GOLD,0.6))
	var col=CREAM if hot else Color("e1eee0") if enabled else Color("92aba1")
	diamond(g,p+Vector2(13,27),7 if hot else 4,GOLD if enabled else SUBTLE)
	g.text_fitted(label,p+Vector2(31 if hot else 27,35),r.size.x-35,21,col)
	g.buttons.append({"rect":r,"action":action,"enabled":enabled})

func draw(g):
	var en=g.locale=="en"
	var rect=Rect2(-g.position,g.battle_size())
	g.draw_texture_rect(g.tex("res://assets/dawn/veil.png"),rect,false)
	var glow=g.tex("res://assets/dawn/glow.png")
	if not g.store.profile.get("reduce_motion",false):
		for i in 57:
			var t=g.clock_time*(0.4+fposmod(i*.846,0.55))
			var p=rect.position+Vector2(fposmod(78.1+i*249.3+sin(t+i*12)*19,rect.size.x),fposmod(128+i*67.4-t*10,rect.size.y))
			var a=0.35+0.32*sin(t*1.9+i)
			g.draw_texture_rect(glow,Rect2(p-Vector2(13,13),Vector2(26,26)),false,Color(0.94,1,0.34,a*.71))
			g.draw_rect(Rect2(p,Vector2(2.5,2.5)),Color(1,1,.66,a))
	crest(g,Vector2(340,127))
	centered(g,display if en else g.title_font,"SylvaRune" if en else "森 符 秘 境",340,250,84 if en else 82,CREAM)
	centered(g,display if en else g.title_font,"O A T H   O F   T H E   F O R E S T" if en else "守  林  誓  约",340,299,19 if en else 24,GOLD)
	var progress=0
	var stars=0
	for value in g.store.profile.stars.values():stars+=int(value)
	while progress<24 and g.store.stage_open(progress+1):progress+=1
	var stage=g.content.stages[progress]
	var r=Rect2(86,373,508,87)
	var hot=r.has_point(g.mouse)
	g.panel(r,Color("ffe7ae") if hot else Color("eed199"),Color("ffeabb"))
	g.draw_rect(r.grow(-5),Color("b58c54"),false,1.0)
	diamond(g,r.position+Vector2(35,43),12,INK)
	var label=("Continue" if en else "继续征程") if stars>0 else ("Begin adventure" if en else "踏上旅程")
	g.text_at(label,r.position+Vector2(62,39),25,INK,true)
	g.text_fitted(stage.id+"   /   "+g.tr_text(stage.name),r.position+Vector2(63,65),382,15,Color("405441"))
	var tip=r.position+Vector2(479 if hot else 471,43)
	g.draw_line(tip-Vector2(23,0),tip,INK,1.75,true)
	g.draw_polyline(PackedVector2Array([tip-Vector2(9,8),tip,tip-Vector2(9,-8)]),INK,1.75,true)
	g.buttons.append({"rect":r,"action":func():g.enter_stage(progress,false),"enabled":true})
	var endless_open=int(g.store.profile.stars.get("1-5",0))>0
	var endless_label=("Endless watch" if en else "无尽守望") if endless_open else ("Endless • Clear 1-5" if en else "无尽守望 · 通关 1-5")
	item(g,"Campaign" if en else "主线战役",Rect2(85,502,246,55),func():g.practice=false;g.go("campaign"))
	item(g,"Practice" if en else "自由演练",Rect2(353,502,255,55),func():g.practice=true;g.go("campaign"))
	item(g,"Characters" if en else "角色总览",Rect2(85,572,246,55),func():g.go("characters"))
	item(g,"Story archive" if en else "剧情总览",Rect2(353,572,255,55),func():g.go("stories"))
	item(g,"Squad" if en else "守林者编队",Rect2(85,642,246,55),func():g.roster_practice=false;g.go("roster"))
	item(g,endless_label,Rect2(353,642,255,55),func():g.enter_endless(),endless_open)
	for i in 2:g.draw_line(Vector2(90,566+i*70),Vector2(592,566+i*70),Color(GOLD,.24),1)
	g.draw_line(Vector2(91,757),Vector2(591,757),Color(GOLD,.5),1)
	g.text_at(("★  %d / 75      ·      %d / 18  Wardens" if en else "★  %d / 75      ·      %d / 18  守林者")%[stars,g.store.profile.unlocked.size()],Vector2(95,800),17,GOLD)
	g.button("Bestiary" if en else "敌情档案",Rect2(954,796,134,55),func():g.go("codex"))
	g.button("Journal" if en else "守林手记",Rect2(1100,796,134,55),func():g.go("journal"))
	g.button("Settings" if en else "设置",Rect2(1246,796,134,55),func():g.go("settings"))
