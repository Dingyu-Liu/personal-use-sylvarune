extends Node
# Offline reading views. Reading never changes recruitment or campaign progress.
var host: WeakRef
var books: Dictionary={}
var selected_character=""
var character_tab=0
var article=""
var chapter_section="body"
var scroll: ScrollContainer
var prose: RichTextLabel
var reader_key=""
var reader_source=""
var reader_rect=Rect2()

func setup(game):
	host=weakref(game)
	for language in ["zh","en"]:
		books[language]=JSON.parse_string(FileAccess.get_file_as_string("res://data/lore_"+language+".json"))
	scroll=ScrollContainer.new();scroll.name="ArchiveReader";scroll.z_index=20
	scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	scroll.vertical_scroll_mode=ScrollContainer.SCROLL_MODE_AUTO
	scroll.mouse_filter=Control.MOUSE_FILTER_STOP;scroll.scroll_deadzone=10
	prose=RichTextLabel.new();prose.name="FullText";prose.bbcode_enabled=true
	prose.fit_content=true;prose.scroll_active=false
	prose.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	prose.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	prose.mouse_filter=Control.MOUSE_FILTER_PASS
	prose.add_theme_font_override("normal_font",game.font)
	prose.add_theme_font_override("bold_font",game.title_font)
	prose.add_theme_font_size_override("normal_font_size",19)
	prose.add_theme_font_size_override("bold_font_size",19)
	prose.add_theme_color_override("default_color",game.WHITE)
	prose.add_theme_constant_override("line_separation",8)
	scroll.add_child(prose);game.add_child(scroll);scroll.hide()
	var bar=scroll.get_v_scroll_bar();bar.custom_minimum_size.x=9
	for style_name in ["grabber","grabber_highlight","grabber_pressed"]:
		var style=StyleBoxFlat.new();style.bg_color=Color("719c7a");style.set_corner_radius_all(4)
		bar.add_theme_stylebox_override(style_name,style)
	scroll.gui_input.connect(reader_input)
	scroll.scroll_started.connect(func():game.ui_sound("scroll"))

func reader_input(event):
	var game=host.get_ref()
	if event is InputEventMouseButton and event.pressed:
		game.ui_sound("scroll" if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] else "click")

func data(game) -> Dictionary:return books.get(game.locale,books.zh)
func words(game,zh: String,en: String) -> String:return en if game.locale=="en" else zh
func reset_reader():reader_key=""
func hide_reader():
	if scroll:scroll.hide()
func sync_visibility(game):
	if not (game.story_open or game.screen=="characters" and selected_character!="" or game.screen=="stories" and article!=""):hide_reader()

func markup(value: String) -> String:
	# Source is bundled text, never executable markup or an external URL.
	value=value.replace("[","［").replace("]","］")
	var lines=PackedStringArray()
	var bold=RegEx.new();bold.compile("\\*\\*(.+?)\\*\\*")
	for line in value.split("\n"):
		if line.begins_with("### "):line="[color=#d9bd7d][b]"+line.substr(4)+"[/b][/color]"
		elif line.begins_with("## "):line="[font_size=23][color=#d9bd7d][b]"+line.substr(3)+"[/b][/color][/font_size]"
		elif line.begins_with("# "):line="[font_size=25][b]"+line.substr(2)+"[/b][/font_size]"
		line=bold.sub(line,"[b]$1[/b]",true)
		lines.append(line)
	return "\n".join(lines)

func show_reader(key: String,text: String,rect: Rect2):
	reader_rect=rect;scroll.position=rect.position;scroll.size=rect.size;scroll.show()
	if reader_key!=key:
		reader_key=key;reader_source=text;prose.text=markup(text)
		scroll.scroll_vertical=0;scroll.set_deferred("scroll_vertical",0)

func open_character(id: String):
	var game=host.get_ref();game.clear_portrait_cache()
	selected_character=id;character_tab=0;reset_reader()
func close_character():
	selected_character="";hide_reader();host.get_ref().clear_portrait_cache()
func select_tab(tab: int):character_tab=tab;reset_reader()
func open_article(key: String):
	article=key;chapter_section="body";reset_reader()
func back_to_stories():article="";hide_reader();reset_reader()
func close_stage_story():
	host.get_ref().story_open=false;hide_reader();reset_reader()
func navigate_back(game) -> bool:
	if game.story_open:close_stage_story();return true
	if game.screen=="characters" and selected_character!="":close_character();return true
	if game.screen=="stories" and article!="":back_to_stories();return true
	return false

func draw_characters(game):
	var book=data(game)
	game.header(words(game,"角色总览","Character gallery"))
	game.text_at(words(game,"每一个名字，都有自己的故事","Every warden has a story"),Vector2(56,145),32,game.WHITE,true)
	game.text_at(words(game,"全部 18 位角色均可预览与阅读 · 不受解锁进度限制","All 18 portraits and complete dossiers are open to read"),Vector2(58,182),17,game.MUTED)
	for i in game.content.roster.size():
		var id=str(game.content.roster[i].id);var character=book.characters[id]
		var rect=Rect2(55+i%6*224,211+int(i/6)*210,210,198)
		var accent=game.role_ink(game.hero_defs[id].role)
		game.panel(rect,game.PANEL.lerp(accent,0.24 if rect.has_point(game.mouse) else 0.08),game.GOLD if rect.has_point(game.mouse) else Color(accent,0.45))
		game.draw_rect(Rect2(rect.position+Vector2(2,2),Vector2(206,3)),accent)
		var image=game.portrait_texture(character.gallery)
		if image:
			var area=Rect2(rect.position+Vector2(8,6),Vector2(194,141))
			var size=image.get_size()*minf(area.size.x/image.get_width(),area.size.y/image.get_height())
			game.draw_texture_rect(image,Rect2(area.position+(area.size-size)*.5,size),false)
		game.text_fitted(str(character.name),rect.position+Vector2(12,169),186,19,game.WHITE,true)
		game.text_fitted(game.tr_text(game.hero_defs[id].role)+"  ·  "+str(int(game.hero_defs[id].deploy_cost))+" DP",rect.position+Vector2(12,188),186,12,game.MUTED)
		game.buttons.append({"rect":rect,"action":func():open_character(id),"enabled":true})
	if selected_character!="":draw_character_detail(game)

func draw_character_detail(game):
	var character=data(game).characters[selected_character]
	game.buttons.clear();game.draw_rect(Rect2(0,0,1440,900),Color(0.01,.035,.028,.83))
	game.panel(Rect2(62,108,1316,733),game.PANEL,game.GOLD)
	game.text_at(str(character.name),Vector2(95,163),30,game.WHITE,true)
	game.text_at(str(character.full_name),Vector2(96,194),16,game.GOLD)
	game.button(words(game,"关闭","Close"),Rect2(1231,128,119,43),close_character,false,true,true)
	game.text_fitted(str(character.tagline),Vector2(333,230),650,19,game.MINT)
	var labels=[words(game,"简介与经历","Life & biography"),words(game,"个人故事","Personal story"),words(game,"人物档案","Character profile")]
	for i in 3:game.button(labels[i],Rect2(90,248+i*60,214,46),func():select_tab(i),character_tab==i,true,true)
	game.paragraph(words(game,"档案公开\n阅读不要求角色解锁。","Open archive\nReading requires no unlock."),Vector2(96,487),193,16,game.MUTED,28)
	var title=words(game,"简介与主要经历","Biography & life history")
	var body=str(character.biography)+"\n\n## "+words(game,"主要经历","Life history")+"\n\n"+str(character.history)
	if character_tab==1:
		title=str(character.story_title);body=str(character.timing)+"\n\n"+str(character.story)
	elif character_tab==2:title=words(game,"人物档案","Character profile");body=str(character.profile)
	game.text_fitted(title,Vector2(334,278),630,24,game.GOLD,true)
	show_reader("character/"+selected_character+"/"+str(character_tab)+"/"+game.locale,body,Rect2(334,302,648,477))
	game.panel(Rect2(1010,205,337,558),Color("142f29"),game.LINE)
	game.portrait(selected_character,Rect2(1019,216,319,532),false,1.0,true)
	var ids=data(game).characters.keys();var index=ids.find(selected_character)
	game.button("←",Rect2(1020,778,65,42),func():open_character(ids[posmod(index-1,ids.size())]))
	game.text_at("%02d / 18"%(index+1),Vector2(1135,806),16,game.MUTED)
	game.button("→",Rect2(1273,778,65,42),func():open_character(ids[(index+1)%ids.size()]))

func draw_stories(game):
	var book=data(game)
	game.header(words(game,"剧情总览","Story archive"))
	if article!="":draw_article(game);return
	game.text_at(words(game,"根脉相连，故事仍在继续","Where roots meet, stories continue"),Vector2(56,147),32,game.WHITE,true)
	game.text_at(words(game,"世界观、五章主线与逐关剧情 · 全部开放阅读","The world, five chapters and every stage · All open to read"),Vector2(58,182),17,game.MUTED)
	for i in 2:
		var x=62+i*674
		game.panel(Rect2(x,211,640,150))
		game.text_at(words(game,"世界观简介","The world") if i==0 else words(game,"剧情简介","The story"),Vector2(x+22,251),25,game.WHITE,true)
		var summary=words(game,"古树、五符文与各族的生活。了解灾难如何沿根脉蔓延，以及守林者为何相遇。","The ancient tree, five runes and the peoples of the forest. Discover how a blight spread along the roots.") if i==0 else words(game,"从矿道求援到黯根终战。追随同盟夺回符文、重连根脉与重建森林的旅程。","From a call at the mines to the Duskroot Throne. Follow the alliance as it reclaims the runes and restores the forest.")
		game.paragraph(summary,Vector2(x+22,284),446,16,game.MUTED,25)
		game.button(words(game,"阅读 →","Read →"),Rect2(x+484,288,133,45),func():open_article("world" if i==0 else "synopsis"),false,true,true)
	for i in 5:
		var chapter=book.chapters[i];var x=62+i*267
		game.panel(Rect2(x,387,249,367))
		var image=game.tex("res://assets/dawn/card_"+str(chapter.map_id)+".webp")
		if image:game.draw_texture_rect(image,Rect2(x+8,395,233,124),false,Color.WHITE)
		game.text_at("0%d"%(i+1),Vector2(x+19,568),31,game.GOLD,true)
		game.paragraph(str(chapter.title).split("：")[-1].split(": ")[-1],Vector2(x+19,603),211,19,game.WHITE,28)
		game.text_at(words(game,"五关故事 · 正文与对白","Five stages · Story & dialogue"),Vector2(x+19,686),12,game.MUTED)
		game.button(words(game,"展开章节 →","Open chapter →"),Rect2(x+17,702,215,36),func():open_article("chapter:"+str(i)),false,true,true)
	for i in 3:
		var key=["prologue","epilogue","timeline"][i]
		game.button([words(game,"序章","Prologue"),words(game,"战后尾声","Epilogue"),words(game,"时间线与人物关系","Timeline & bonds")][i],Rect2(62+i*450,786,425,51),func():open_article(key),false,true,true)

func draw_article(game):
	var book=data(game)
	game.button(words(game,"← 剧情目录","← Story index"),Rect2(54,119,248,43),back_to_stories,false,true,true)
	var keys=["world","synopsis","prologue","chapter:0","chapter:1","chapter:2","chapter:3","chapter:4","epilogue","timeline"]
	var labels=[words(game,"世界观","The world"),words(game,"剧情简介","Story synopsis"),words(game,"序章","Prologue")]
	for i in 5:labels.append(words(game,"第 %d 章"%(i+1),"Chapter %d"%(i+1)))
	labels.append(words(game,"尾声","Epilogue"));labels.append(words(game,"时间线与关系","Timeline & bonds"))
	for i in keys.size():game.button(labels[i],Rect2(54,184+i*61,248,47),func():open_article(keys[i]),article==keys[i],true,true)
	game.panel(Rect2(329,119,1057,716))
	var title="";var body="";var top=231.0
	match article:
		"world":title=words(game,"希尔瓦之心与五枚符文","The Heart of Sylva & the five runes");body=book.worldview
		"synopsis":title=words(game,"守林誓约 · 故事简介","Oath of the Forest · Story synopsis");body=book.synopsis
		"prologue","epilogue":title=book[article].title;body=book[article].body
		"timeline":title=words(game,"时间线与人物关系","Timeline & bonds");body=book.timeline
		_:
			if article.begins_with("chapter:"):
				var index=int(article.get_slice(":",1));var chapter=book.chapters[index]
				title=chapter.title;top=293
				for i in 3:
					var key=["body","dialogue","stages"][i]
					game.button([words(game,"故事正文","Chapter story"),words(game,"关键对白","Key dialogue"),words(game,"本章五关","Stage stories")][i],Rect2(359+i*325,217,307,44),func():chapter_section=key;reset_reader(),chapter_section==key,true,true)
				if chapter_section=="stages":
					hide_reader()
					for j in 5:
						var id=str(index+1)+"-"+str(j+1);var stage=book.stages[id]
						game.button(str(stage.title)+"   →",Rect2(359,294+j*98,992,74),func():open_article("stage:"+id),false,true,true)
				else:body=chapter[chapter_section]
			elif article.begins_with("stage:"):
				var id=article.get_slice(":",1);var stage=book.stages[id];title=stage.title
				body=stage.body+"\n\n"+stage.dialogue
				game.button(words(game,"返回本章","Back to chapter"),Rect2(1130,777,226,39),func():open_article("chapter:"+str(int(stage.chapter)-1)),false,true,true)
	game.text_fitted(title,Vector2(359,177),986,28,game.WHITE,true)
	if body!="":show_reader("article/"+article+"/"+chapter_section+"/"+game.locale,body,Rect2(359,top,992,752-top))
	game.text_at(words(game,"全部剧情可阅读，不影响主线进度。","Reading is open to everyone and does not advance the campaign."),Vector2(359,811),13,game.MUTED)

func stage_text(game) -> Dictionary:
	var id=str(game.battle_stage.get("layout_id",game.battle_stage.id)) if game.battle_stage.get("endless",false) else str(game.battle_stage.id)
	var stage=data(game).stages.get(id,{})
	return {"title":str(stage.get("title",id)),"body":str(stage.get("body",""))+"\n\n"+str(stage.get("dialogue","")),"id":id}

func draw_stage_story(game):
	var size=game.battle_size();var rect=Rect2((size-Vector2(1120,760))*.5,Vector2(1120,760))
	var stage=stage_text(game)
	game.panel(rect,game.PANEL,game.GOLD)
	game.tag(words(game,"地图背景故事","Map background story") if game.battle_stage.get("endless",false) else words(game,"本关剧情","Stage story"),rect.position+Vector2(28,23))
	game.text_fitted(stage.title,rect.position+Vector2(28,103),944,28,game.WHITE,true)
	game.button(words(game,"关闭","Close"),Rect2(rect.end-Vector2(155,737),Vector2(125,44)),close_stage_story,false,true,true)
	show_reader("battle-story/"+stage.id+"/"+game.locale,stage.body,Rect2(rect.position+Vector2(29,132),Vector2(1060,556)))
	game.text_at(words(game,"全文与对白已完整展示 · 滚动阅读 · 可随时关闭，阅读期间战斗冻结","Full story and dialogue · Scroll to read · Close at any time · Battle is frozen"),rect.position+Vector2(29,731),14,game.MUTED)

func _exit_tree():
	if is_instance_valid(scroll):scroll.queue_free()
