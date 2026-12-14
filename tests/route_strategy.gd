extends RefCounted
# A repeatable player for smoke replays. Plan from the current map only, then
# pay normal costs and respect the squad, deploy limit and redeployment timers.
static func plan(sim, ids: Array) -> Array:
	var orders=[]
	var claimed={}
	var coverage={}
	var previous=[]
	for lane in sim.ground_route_ids:
		coverage[lane]=0
	for id in ids:
		var def=sim.hero_defs[id]
		var best: Dictionary={}
		for cell in sim.valid_deploy_cells(id):
			if claimed.has(cell):continue
			for facing in 4:
				var shape=sim.range_cells(id,cell,facing)
				var score=0.0
				var covered=[]
				if def.role=="医疗":
					for ally in previous:
						if ally.cell in shape:score+=5 if ally.ground else 2
				else:
					for lane in sim.ground_route_ids:
						var path=sim.routes[lane]
						if def.block>0:
							var n=path.find(Vector2(cell))
							if n<0:continue
							score+=(6.0+4.0*n/path.size()+(2.0 if n>0 and Vector2i(path[n-1]) in shape else 0.0))/(1+coverage[lane])
							covered.append(lane)
						else:
							var hits=0.0
							for n in range(0,path.size()-1):
								if Vector2i(path[n]) in shape:hits+=1.0+0.4*n/path.size()
							if hits>0:
								score+=(hits+1.5)/(1.0+coverage[lane])
								covered.append(lane)
					if def.block==0:
						for ally in previous:
							if ally.ground and ally.cell in shape:score+=1.6
						for lane in sim.air_route_ids:
							for point in sim.routes[lane]:
								if Vector2i(point) in shape:score+=0.22
				if best.is_empty() or score>best.score:
					best={"cell":cell,"dir":facing,"score":score,"lanes":covered,"ground":def.block>0}
		if best.is_empty():continue
		for lane in best.lanes:coverage[lane]+=1
		claimed[best.cell]=true
		previous.append(best)
		orders.append([id,best.cell.x,best.cell.y,best.dir])
	return orders
