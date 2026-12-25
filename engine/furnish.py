"""Furnishing by rule: furnish(room) lays out one room by its type; auto_spots(room) places its ceiling spots.
Runs inside build.py after pieces.py. A project's own interior.py may call these per room and add to them, or replace them.

How it works: every room edge is sampled into wall runs (solid, window, vent, gap). Doors, openings and resting door leaves
are kept clear. slot() tries every place a piece could stand and keeps the best one; hold() marks the floor as taken."""
OCC={n:[] for n in ROOMS}; BUMP=[]; OPP={"N":"S","S":"N","E":"W","W":"E"}; NOTE=lambda room,t:print(f"NOTE {room}: {t}")
MAIN={n:max(rs,key=lambda r:(r[2]-r[0])*(r[3]-r[1])) for n,rs in ROOMS.items()}
def _cell(x,y,z):
    f=lambda v,A:next((i for i in range(len(A)-1) if A[i]<=v<A[i+1]),-1); return C.get((f(x,xs),f(y,ys),f(z,zs)))
KEEP={n:[] for n in ROOMS}      # floor that must stay free: in front of every way through, and under open door leaves
for k_,n_,q_ in OPEN:
    if k_ not in("door","open","slider"): continue
    for rm_,d_ in sides(q_):
        if not rm_: continue
        g_=.28 if k_=="slider" and TYPE[rm_]=="balcony" else .50 if k_=="slider" else .45 if TYPE[rm_]=="toilet" else .75; ax_=q_[2]-q_[0]>q_[3]-q_[1]
        if n_ in LEAF:            # a leaf that opens into the room, not back against a wall, needs a way round its end
            l_=LEAF[n_]; t_=next((t for t in ROOMS[rm_] if t[0]-.02<=l_[0] and t[1]-.02<=l_[1] and t[2]+.02>=l_[2] and t[3]+.02>=l_[3]),None)
            if t_ and min((l_[1]-t_[1],t_[3]-l_[3]) if l_[2]-l_[0]>l_[3]-l_[1] else (l_[0]-t_[0],t_[2]-l_[2]))>.45 and TYPE[rm_]!="toilet": g_=max(l_[2]-l_[0],l_[3]-l_[1])+.50
        KEEP[rm_].append((q_[0],q_[3],q_[2],q_[3]+g_) if ax_ and d_[1]>0 else (q_[0],q_[1]-g_,q_[2],q_[1]) if ax_ else (q_[2],q_[1],q_[2]+g_,q_[3]) if d_[0]>0 else (q_[0]-g_,q_[1],q_[0],q_[3]))
for n_,q_ in LEAF.items(): r_=near((q_[0]+q_[2])/2,(q_[1]+q_[3])/2)[1]; KEEP[r_].append((q_[0]-.02,q_[1]-.02,q_[2]+.02,q_[3]+.02))
hit=lambda a,b:a[0]<b[2]-1e-6 and b[0]<a[2]-1e-6 and a[1]<b[3]-1e-6 and b[1]<a[3]-1e-6
def fp(at,face,f0,f1,s0,s1):
    d=D[face]; p=[(at[0]+d[0]*f-d[1]*s,at[1]+d[1]*f+d[0]*s) for f in(f0,f1) for s in(s0,s1)]; return (min(q[0] for q in p),min(q[1] for q in p),max(q[0] for q in p),max(q[1] for q in p))
def pt(at,face,f,s): d=D[face]; return (at[0]+d[0]*f-d[1]*s,at[1]+d[1]*f+d[0]*s)
def within(room,q): return any(t[0]-1e-3<=q[0] and t[1]-1e-3<=q[1] and t[2]+1e-3>=q[2] and t[3]+1e-3>=q[3] for t in ROOMS[room])
def clear_(room,q,keep=True): return not any(hit(q,o) for o in OCC[room]) and not(keep and any(hit(q,o) for o in KEEP[room]))
def hold(room,*qs):          # pieces held in one call belong together (a bed and its nightstands)
    old=list(OCC[room])
    for q in qs:
        for o in old:
            if min(q[2],o[2])-max(q[0],o[0])>.06 and min(q[3],o[3])-max(q[1],o[1])>.06 and q!=o: BUMP.append((room,tuple(round(v,2) for v in q),tuple(round(v,2) for v in o)))
        OCC[room].append(q)
def walls(room):
    """Runs of wall: [face, at(t) -> point, t0, t1, kind]; face looks into the room, t runs along x or y."""
    out=[]
    for t in ROOMS[room]:
        for face,ax,c,lo,hi in(("S",0,t[1],t[0],t[2]),("N",0,t[3],t[0],t[2]),("E",1,t[0],t[1],t[3]),("W",1,t[2],t[1],t[3])):
            d=D[face]; n=max(1,round((hi-lo)/.05)); st=(hi-lo)/n; run=None
            for i in range(n+1):
                v=lo+st*(i+.5); p=(v,c) if ax==0 else (c,v)
                q=None if i==n else ["#"==_cell(p[0]-d[0]*.07,p[1]-d[1]*.07,z) for z in(.2,1.0,1.7,2.3)]
                kd=None if q is None else "solid" if all(q) else "window" if q[0] and not q[2] and not q[1] else "high" if q[0] and q[1] else "gap"
                if run and kd!=run[4]: out.append(run); run=None
                if kd and not run: run=[face,(lambda v,c=c,ax=ax:(v,c) if ax==0 else (c,v)),v-st/2,v+st/2,kd]
                elif run: run[3]=v+st/2
    return [r for r in out if r[4]!="gap"]
def slot(room,depth,width,kinds=("solid",),front=.6,score=None,faces="NESW",keep=True,step=.05,gap=0.0):
    """Best wall place for a piece depth x width with `front` metres free before it: (score, at, face, run) or None."""
    best=None
    for run in walls(room):
        face,P,a,b,kd=run
        if kd not in kinds or face not in faces or b-a<width-.011: continue
        n=max(0,int((b-a-width)/step+.01))
        for i in range(n+1):
            for t in ({a+width/2+i*step,b-width/2-i*step} if n else {(a+b)/2}):
                at=P(t)
                if not within(room,fp(at,face,0,depth,-width/2,width/2)) or not clear_(room,fp(at,face,0,depth,-width/2-gap,width/2+gap),keep): continue
                if front and (not within(room,fp(at,face,depth,depth+front,-width/2+.02,width/2-.02)) or any(hit(fp(at,face,depth,depth+front,-width/2+.02,width/2-.02),o) for o in OCC[room])): continue
                sc=score(at,face,run,t) if score else -abs(t-(a+b)/2)
                if best is None or sc>best[0]+1e-9: best=(sc,at,face,run)
    return best
def ways(room): return [((q[0]+q[2])/2,(q[1]+q[3])/2) for k,n,q in OPEN if k in("door","open") and any(m==room for m,_ in sides(q))]
def door_dist(room,p): return min((math.hypot(p[0]-w[0],p[1]-w[1]) for w in ways(room)),default=3)
def span(room,at,face):       # how far the solid wall runs to either side of a point, along s
    d=D[face]; lo=hi=0
    ok=lambda s:(lambda p:any(t[0]-1e-3<=p[0]+d[0]*.02<=t[2]+1e-3 and t[1]-1e-3<=p[1]+d[1]*.02<=t[3]+1e-3 for t in ROOMS[room]) and all("#"==_cell(p[0]-d[0]*.09,p[1]-d[1]*.09,z) for z in(.2,1.0,1.7,2.3)))(pt(at,face,0,s))
    while ok(hi+.03): hi+=.02
    while ok(lo-.03): lo-=.02
    return lo,hi
def panel(room,at,face,mat,th=.008,z0=0,z1=None,lo=None,hi=None): a,b=span(room,at,face); LB("wallpanel",at,face,0,th,max(a,lo if lo is not None else a),min(b,hi if hi is not None else b),z0,z1 or H,mat,bevel=0)
def off(at,face,f): return pt(at,face,f,0)
def drapes(room,h=2.66,both=True):
    """Curtains on every window and balcony door of a room, from the room's side."""
    for k,n,q in OPEN:
        if k not in("window","slider"): continue
        for (rm,d),(o2,_) in(sides(q),sides(q)[::-1]):
            if rm!=room or not(o2 is None or is_out(o2)): continue
            ax=q[2]-q[0]>q[3]-q[1]; i=0 if ax else 1; j=1-i; wall=q[j+2] if d[j]>0 else q[j]; t=next(t for t in ROOMS[room] if t[i]-.01<=q[i] and t[i+2]+.01>=q[i+2] and abs((t[j] if d[j]>0 else t[j+2])-wall)<.02)
            a,b=max(t[i]+.02,q[i]-.22),min(t[i+2]-.02,q[i+2]+.22); c=wall+d[j]*.085; w=min(.34,(b-a)*.17); A="x" if ax else "y"; own=lambda a0,a1:(a0,min(wall,wall+d[j]*.16),a1,max(wall,wall+d[j]*.16)) if ax else (min(wall,wall+d[j]*.16),a0,max(wall,wall+d[j]*.16),a1)
            for a0,a1 in((a,a+w),(b-w,b)):
                if clear_(room,own(a0,a1),False): drape(a0,a1,c,z1=h,ax=A,inn=d); hold(room,own(a0,a1))
            if b-a>1.5: drape(a+w+.02,a+w+.34,c-d[j]*.045,"sheer",z1=h,ax=A,inn=d)
            rod(a-.01,b+.01,c,h,ax=A)
def corner_plant(room,m="potted_plant_01",h=1.5,r=.27):
    best=None
    for t in ROOMS[room]:
        for x,sx in((t[0],1),(t[2],-1)):
            for y,sy in((t[1],1),(t[3],-1)):
                p=(x+sx*(r+.06),y+sy*(r+.06)); q=(p[0]-r,p[1]-r,p[0]+r,p[1]+r)
                if within(room,q) and clear_(room,q) and all("#"==_cell(*c,1.0) for c in((x-sx*.07,y+sy*.1),(x+sx*.1,y-sy*.07))) and (best is None or door_dist(room,p)>best[0]): best=(door_dist(room,p),p,q)
    if best: plant(m,*best[1],h); hold(room,best[2])
    return best
def console(room,at,face,w,pic_,pw=.74,ph=1.0):
    LB("console",at,face,.02,.32,-w/2,w/2,.70,.74,"walnut",bevel=.004); [LB("console",at,face,.04,.30,s-.02,s+.02,0,.70,"walnut",bevel=.003) for s in(-w/2+.04,w/2-.04)]
    picture(at,face,min(pw,w-.1),ph,1.55,pic_,"walnut"); vase(*pt(at,face,.17,w*.3),.74,.26,"chalk",1); books(*pt(at,face,.17,-w*.27),.74,("olive","flax","terra")); hold(room,fp(at,face,0,.34,-w/2,w/2))
def desk(room,at,face,w=1.1,pic_="pic8"):
    LB("desk",at,face,0,.50,-w/2,w/2,.72,.755,"walnut"); [LB("desk_side",at,face,0,.48,s,s+.03,0,.72,"walnut") for s in(-w/2,w/2-.03)]
    LB("laptop",at,face,.16,.38,-.16,.16,.755,.768,"steel",bevel=.003); LB("laptop",at,face,.155,.165,-.16,.16,.765,.975,"black",bevel=.003); reading_lamp(room,*pt(at,face,.20,w/2-.16),.755,"clayp",5,.16,.10)
    dchair(*pt(at,face,.62,0),OPP[face],"mush"); picture(at,face,.70,.50,1.55,pic_,"walnut",.03); hold(room,fp(at,face,0,.90,-w/2,w/2))

# ------------------------------------------------ bedrooms: bed first, then the wardrobe, then what still fits
LOOKS=[dict(wall="clay",z1=1.30,kind="cane",head="mush",throw="terra",pil=("terra","ochre"),pics=("pic4","pic5")),dict(wall="sage",z1=None,kind="channel",head="flax",throw="olive",pil=("olive","flax"),pics=("pic6",)),
 dict(wall="sand",z1=None,kind="channel",head="mush",throw="ochre",pil=("ochre","terra"),pics=("pic8",))]
def bedroom(room):
    ms=TYPE[room]=="master"; look=dict(wall="flute",z1=H-.20,kind="wide",head="flax",throw="char",pil=("mush","terra"),pics=("pic7",)) if ms else LOOKS[[n for n,t in TYPE.items() if t=="bedroom"].index(room)%3]
    r=MAIN[room]; found=None; mid=((r[0]+r[2])/2,(r[1]+r[3])/2)
    for W in((1.80,1.70,1.50,1.35,1.20) if ms else (1.50,1.35,1.20,1.0)):
        L_,side=2.02,.50; tries=[]
        for run in walls(room):
            face,P,a,b,kd=run; full=W+2*side
            if kd!="solid" or b-a<full: continue
            for i in range(int((b-a-full)/.1)+1):
                t=a+full/2+i*.1; at=P(t); q=[fp(at,face,0,L_+.06,-W/2-.06,W/2+.06),fp(at,face,0,.52,-full/2,full/2)]; walk=[fp(at,face,L_+.06,L_+.60,-W/2,W/2)]+[fp(at,face,.5,L_,*s) for s in((-W/2-.50,-W/2-.06),(W/2+.06,W/2+.50))]
                if not all(within(room,k) and clear_(room,k) for k in q) or not all(within(room,k) for k in walk): continue
                OCC[room]+=[*q,*walk[1:]]; best=None
                for n in(6,5,4,3,2):
                    for w,sl,fr in((.53,False,.58),(.60,True,.45)):
                        if sl and n%2: continue
                        c=slot(room,.60,n*w,front=fr,step=.1,score=lambda at_,f_,run_,t_:-min(t_-run_[2],run_[3]-t_)+.2*(f_ in(OPP[face],)))
                        if c and (best is None or n*w>best[1]*best[2]+.05): best=(c,n,w,sl)
                    if best: break
                del OCC[room][-4:]
                tries.append(((min(best[1]*best[2],2.4)*1.2 if best else 0)-.25*abs(t-(a+b)/2)+.25*min(door_dist(room,at),3)+(.4 if b-a>full+.6 else 0),at,face,best))
        if tries:
            top=max(tries,key=lambda k:k[0])
            if top[3] or W<=1.35 or not found: found=(W,L_,side,top)
            if top[3] and top[3][1]*top[3][2]>=1.5: break
    if not found: NOTE(room,"no wall takes a bed with a way round it; lay this room out by hand"); return
    W,L_,side,(_,at,face,wd)=found; std=side-.22; hold(room,fp(at,face,0,L_+.06,-W/2-.06,W/2+.06),fp(at,face,0,.52,-W/2-side,W/2+side))
    if wd: (_,wa,wf,_),n,w,sl=wd; wardrobe(wa,wf,n*w,.60 if sl else .56,n,room=room,slide=sl,mat="flutel",pull="brass"); hold(room,fp(wa,wf,0,.62,-n*w/2,n*w/2))
    else: NOTE(room,"no wardrobe fits beside the bed")
    th=.03 if ms else .008; panel(room,at,face,look["wall"],th,0,look["z1"])
    if look["wall"]=="clay": panel(room,at,face,"walnut",.015,1.30,1.32)
    a_=off(at,face,th+.002); bed2(room,a_,face,W,L_,"linen",look["throw"],look["pil"],look["head"],look["kind"],lamps=not ms,standoff=std)
    if ms:
        for s in(-1,1): p=pt(a_,face,.24,s*(W/2+std)); globe(room,*p,1.12,.085,9,top=H-.20)
    if len(look["pics"])==2: [picture(pt(a_,face,0,s*.27),face,.44,.58,1.72,p,"walnut",.04) for s,p in zip((-1,1),look["pics"])]
    else: picture(off(at,face,th),face,1.45 if ms else 1.10,.70,1.86 if ms else 1.66,look["pics"][0],"walnut" if ms else "oakl",.03)
    q=fp(at,face,.95,L_+.42,-W/2-.42,W/2+.42); q=[max(q[0],r[0]+.03),max(q[1],r[1]+.03),min(q[2],r[2]-.03),min(q[3],r[3]-.03)]
    for o in [fp(wa,wf,0,.66,-n*w/2,n*w/2)] if wd else []:
        if hit(q,o): k=max(range(4),key=lambda k:[(q[2]-o[2])*(q[3]-q[1]),(q[3]-o[3])*(q[2]-q[0]),(o[0]-q[0])*(q[3]-q[1]),(o[1]-q[1])*(q[2]-q[0])][k]); q[k]=[o[2],o[3],o[0],o[1]][k]
    if min(q[2]-q[0],q[3]-q[1])>1: B("rug",*q,.004,.020,"rugc")
    tvw=1.0 if r[2]-r[0]<3.6 and r[3]-r[1]<3.6 else 1.25; c=slot(room,.37,1.30,front=.5,faces=OPP[face],score=lambda p,f,_,t:-abs((p[0]-at[0])*D[face][1]+(p[1]-at[1])*D[face][0]))
    if c and abs((c[1][0]-at[0])*D[face][1])+abs((c[1][1]-at[1])*D[face][0])<.9: tv2(c[1],c[2],1.30,tvw); hold(room,fp(c[1],c[2],0,.38,-.66,.66))
    c=slot(room,.92,1.10,front=0,score=lambda p,f,_,t:door_dist(room,p))
    if c: desk(room,c[1],c[2])
    else:
        c=slot(room,.38,.96,front=.55,score=lambda p,f,_,t:door_dist(room,p))
        if c: LB("bench",c[1],c[2],.03,.36,-.46,.46,.40,.45,"walnut"); puff("bench",c[1],c[2],.20,0,.475,(.90,.32,.07),look["throw"],.03,.01); [LB("bench",c[1],c[2],.06,.33,s-.02,s+.02,0,.40,"walnut") for s in(-.42,.42)]; hold(room,fp(c[1],c[2],0,.38,-.48,.48))
    drapes(room); soffit(room,r,band=.36,w=6); FOCUS[room]=pt(at,face,1.0,0)

# ------------------------------------------------ living: sofa and television face to face
def living(room):
    r=MAIN[room]; best=None
    for Ls in(2.30,2.10,1.90,1.70,1.50):
        for run in walls(room):
            face,P,a,b,kd=run
            if kd!="solid" or b-a<Ls: continue
            for i in range(int((b-a-Ls)/.1)+1):
                t=a+Ls/2+i*.1; at=P(t); q=fp(at,face,0,.96,-Ls/2-.02,Ls/2+.02)
                if not within(room,q) or not clear_(room,q): continue
                deep=(r[2]-r[0]) if D[face][0] else (r[3]-r[1])
                if deep<2.5: continue
                tv_=off(at,face,deep); lo,hi=span(room,tv_,OPP[face]); lw=min(2.6,2*min(-lo,hi))      # wall for the television, centred on the sofa
                wq=fp(tv_,OPP[face],0,.40,-.65,.65)
                if lw<1.3 or not clear_(room,wq): continue
                while lw>1.3 and not clear_(room,fp(tv_,OPP[face],0,.40,-lw/2,lw/2)): lw-=.1
                sc=Ls+.35*lw-.25*abs(t-(a+b)/2)-.5*max(0,deep-4.2)+.1*min(door_dist(room,at),3)
                if best is None or sc>best[0]: best=(sc,at,face,Ls,tv_,lw,deep)
        if best and best[3]==Ls: break
    for Ls in(2.30,2.10,1.90,1.70) if not best else ():      # no two facing walls: the sofa stands free, its back to the open side
        for run in walls(room):
            tf_,P,a,b,kd=run
            if kd!="solid" or b-a<1.35: continue
            for i in range(int((b-a-1.35)/.1)+1):
                t=a+.675+i*.1; ta_=P(t); lw=min(2.6,2*min(t-a,b-t)+.001)
                while lw>1.3 and not clear_(room,fp(ta_,tf_,0,.40,-lw/2,lw/2)): lw-=.1
                if lw<1.3 or not clear_(room,fp(ta_,tf_,0,.40,-lw/2,lw/2)): continue
                for deep in(3.5,3.3,3.1,2.9,2.7):
                    at,face=off(ta_,tf_,deep),OPP[tf_]; q=fp(at,face,0,.96,-Ls/2-.02,Ls/2+.02)
                    if not within(room,q) or not clear_(room,q): continue
                    sc=Ls+.35*lw-.4*abs(deep-3.2)-.2*abs(t-(a+b)/2)
                    if best is None or sc>best[0]: best=(sc,at,face,Ls,ta_,lw,deep)
        if best: break
    if not best: NOTE(room,"no pair of facing walls takes a sofa and a television; lay this room out by hand"); return
    _,at,face,Ls,ta,lw,deep=best; tf=OPP[face]; hold(room,fp(at,face,0,.96,-Ls/2-.02,Ls/2+.02),fp(ta,tf,0,.40,-lw/2,lw/2)); lo,hi=span(room,ta,tf); sw=min(lw-.55,2.0)
    LB("wallpanel",ta,tf,0,.025,max(lo,-lw/2-.15),min(hi,lw/2+.15),0,H-.20,"flute",bevel=0); LB("wallpanel",ta,tf,0,.038,-sw/2,sw/2,.485,1.98,"slab",bevel=.002); tw=1.42 if lw>1.9 else 1.10; tb=off(ta,tf,.035); tv2(tb,tf,lw,tw)
    for s in(-1,1): LB("strip",ta,tf,.022,.032,s*(sw/2+.018)-.006,s*(sw/2+.018)+.006,.49,1.98,glow(room,"halo"),bevel=0); add_light(room,"POINT",(*pt(ta,tf,.11,s*(sw/2+.06)),1.3),3,size=.05)
    vase(*pt(ta,tf,.22,-lw/2+.17),.485,.30,"clayp",0); stems(*pt(ta,tf,.22,-lw/2+.17),.74,6,.36,"olive"); books(*pt(ta,tf,.22,lw/2-.20),.485,("ochre","char"))
    sofa2(off(at,face,.03),face,Ls,.92,"cream",[(-Ls*.35,.46,"olive",.10),(-Ls*.20,.40,"flax",-.12),(Ls*.35,.46,"terra",-.10)]); a,b=span(room,at,face)
    if b-a>1.7: picture(at,face,1.50,.95,1.62,"pic1")
    free_=deep-.96-.40; cr=min(.40,free_*.24); cf=.96+free_*.44; x,y=pt(at,face,cf,-.12); disc("coffee",x,y,cr,.29,.335,"trav",.014); lathe("coffee",x,y,[(cr*.42,.0),(cr*.42,.29)],"trav"); books(x-.06,y-.06,.335,("terra","linen","olive")); vase(x+cr*.45,y+cr*.3,.335,.15,"chalk",2); hold(room,(x-cr,y-cr,x+cr,y+cr))
    if free_>1.5: x2,y2=pt(at,face,cf-.10,.62); disc("coffee",x2,y2,.25,.40,.425,"walnut",.010); lathe("coffee",x2,y2,[(.13,.0),(.045,.10),(.045,.40)],"walnut"); lathe("bowl",x2,y2,[(.04,.425),(.09,.44),(.11,.475),(.105,.475),(.08,.448),(.02,.435)],"clayp"); hold(room,(x2-.25,y2-.25,x2+.25,y2+.25))
    q=fp(at,face,.36,deep-.62,-Ls/2-.05,Ls/2+.05); q=(max(q[0],r[0]+.05),max(q[1],r[1]+.05),min(q[2],r[2]-.05),min(q[3],r[3]-.05)); B("rug",*q,.004,.020,"rugc")
    got=0
    for s in(Ls/2+.10,-Ls/2-.10,Ls/2-.25,-Ls/2+.25,Ls/2+.45,-Ls/2-.45):
        for f in(cf,cf-.25,cf+.25):
            p=pt(at,face,f,s); q=(p[0]-.44,p[1]-.44,p[0]+.44,p[1]+.44)
            if got<2 and within(room,q) and clear_(room,q) and not any(hit((p[0]-.8,p[1]-.8,p[0]+.8,p[1]+.8),k) for k in KEEP[room][:0]):
                c=pt(at,face,cf,0); tub(*p,math.degrees(math.atan2(c[0]-p[0],c[1]-p[1])),"mush"); hold(room,q); got+=1; break
    for s in(-Ls/2-.24,Ls/2+.24):
        p=pt(at,face,.28,s); q=(p[0]-.20,p[1]-.20,p[0]+.20,p[1]+.20)
        if within(room,q) and clear_(room,q): x,y=p; disc("lamp",x,y,.14,0,.025,"brass",.006); K.cyl("lamp",x,-y,.011,.02,1.42,M["brass"],bevel=0); K.cyl("lamp_shade",x,-y,.21,1.36,1.62,glow(room,"shade"),r2=.17,bevel=.002); add_light(room,"POINT",(x,y,1.70),12,size=.06); hold(room,q); break
    corner_plant(room); c=slot(room,.34,1.20,front=.8,score=lambda p,f,_,t:-abs(door_dist(room,p)-1.5)); 
    if c: console(room,c[1],c[2],1.20,"pic2")
    drapes(room,2.60); soffit(room,r); FOCUS[room]=pt(at,face,cf*.8,0)

# ------------------------------------------------ dining: table in the middle, chairs that can be pulled out
def dining(room):
    r=MAIN[room]; best=None
    for Lg,Wd,seats in((1.86,.90,3),(1.40,.86,2),(1.05,1.05,1)):
        for ax in "xy":
            hx,hy=(Lg/2,Wd/2+.42) if ax=="x" else (Wd/2+.42,Lg/2)
            if seats==1: hx=hy=Lg/2+.42
            nx,ny=int((r[2]-r[0]-2*hx)/.1),int((r[3]-r[1]-2*hy)/.1)
            if r[2]-r[0]<2*hx or r[3]-r[1]<2*hy: continue
            for i in range(nx+1):
                for j in range(ny+1):
                    x,y=r[0]+hx+i*.1,r[1]+hy+j*.1; q=(x-hx,y-hy,x+hx,y+hy)
                    if not clear_(room,q): continue
                    g=sorted((q[0]-r[0],r[2]-q[2])),sorted((q[1]-r[1],r[3]-q[3])); walk=max(g[0][1],g[1][1]); sc=min(walk,.75)*2-.35*math.hypot(x-(r[0]+r[2])/2,y-(r[1]+r[3])/2)
                    if best is None or sc>best[0]: best=(sc,x,y,Lg,Wd,seats,ax,q)
        if best and best[0]>.9: break
    if not best: NOTE(room,"no table fits; lay this room out by hand"); return
    _,x,y,Lg,Wd,seats,ax,q=best; hold(room,q); al=ax=="x"; at_=lambda a,b:(x+a,y+b) if al else (x+b,y+a)
    disc("table",x,y,.5,.725,.76,"walnut",.012,(Lg,Wd) if al else (Wd,Lg),72)
    for a in((-.21*Lg,.21*Lg) if seats>1 else (0,)): lathe("table",*at_(a,0),[(.20,0),(.17,.10),(.17,.60),(.22,.725)],"flute")
    sp=[0] if seats==1 else [Lg*.61*(i/(seats-1)-.5) for i in range(seats)]; near_,far_=("S","N") if al else ("E","W")
    seat=[(at_(a,-Wd/2-.19),near_) for a in sp]+[(at_(a,Wd/2+.19),far_) for a in sp]+([(at_(-Lg/2-.19,0),"E"),(at_(Lg/2+.19,0),"W")] if seats==1 else [])
    for p,f in seat:
        dchair(*p,f); u=pt(p,f,.40,0); lathe("plate",*u,[(.05,.76),(.125,.772),(.13,.776),(.08,.768),(.02,.767)],"chalk"); lathe("plate",*u,[(.03,.768),(.055,.785),(.075,.815),(.071,.815),(.05,.788),(.01,.778)],"clayp",28)
    if seats>1: B("runner",*((x-Lg*.43,y-.08,x+Lg*.43,y+.08) if al else (x-.08,y-Lg*.43,x+.08,y+Lg*.43)),.7605,.763,"linen",bevel=0)
    vase(x,y,.763,.24,"clayp",0); stems(x,y,.96,9,.36,"olive",.2); n=5 if seats==3 else 3; pl=.32*(n-1)+.12
    B("pend",*((x-pl/2,y-.01,x+pl/2,y+.01) if al else (x-.01,y-pl/2,x+.01,y+pl/2)),1.90,1.92,"brass",bevel=0); [K.cyl("cord",*(lambda p:(p[0],-p[1]))(at_(s*pl*.32,0)),.004,1.92,H,M["brass"],bevel=0) for s in(-1,1)]; [globe(room,*at_(.32*(i-(n-1)/2),0),1.80,.075,27.5/n,False) for i in range(n)]
    for w in(1.5,1.2,.9):
        c=slot(room,.40,w,front=.45,score=lambda p,f,_,t:-math.hypot(p[0]-x,p[1]-y))
        if c: break
    done=set()
    if c:
        _,a,f,_=c; done.add(f); hold(room,fp(a,f,0,.41,-w/2,w/2)); k=3 if w>1.3 else 2; LB("sideboard",a,f,.0,.38,-w/2,w/2,.16,.80,"walnut",bevel=.005); LB("sideboard",a,f,.0,.39,-w/2-.005,w/2+.005,.80,.825,"trav",bevel=.004); [LB("sideboard",a,f,.38,.386,-w/2+w/k*i+.03,-w/2+w/k*(i+1)-.03,.20,.76,"cane",bevel=0) for i in range(k)]; [LB("leg",a,f,.05,.09,s-.02,s+.02,0,.16,"brass",bevel=0) for s in(-w/2+.07,w/2-.07)]
        picture(a,f,min(1.10,w-.2),.80,1.58,"pic3","walnut",.05); reading_lamp(room,*pt(a,f,.19,-w/2+.18),.825,"clayp",7); vase(*pt(a,f,.19,w/2-.18),.825,.22,"chalk",0)
    runs=sorted((u for u in walls(room) if u[4]=="solid" and u[0] not in done and u[3]-u[2]>1.4),key=lambda u:-(u[3]-u[2]))
    if runs: u=runs[0]; m=u[1]((u[2]+u[3])/2); panel(room,m,u[0],"clay")
    if len(runs)>1: u=runs[1]; picture(u[1]((u[2]+u[3])/2),u[0],1.15,.78,1.52,"pic9","oakl",.04)
    corner_plant(room,"potted_plant_01",1.35,.24); drapes(room); FOCUS[room]=(x,y)

# ------------------------------------------------ kitchen: a run under the window and, where it fits, one round the corner
def counter(room,at,face,a,b,seam=.52,skip=()):
    """Base units from s=a to s=b with stone top and splash; skip = [(s0,s1)] without a splash above the sill (windows)."""
    LB("base",at,face,0,.60,a,b,.10,.86,"lacq",bevel=.002); LB("plinth",at,face,0,.55,a,b,0,.10,"black",bevel=0); LB("top",at,face,0,.63,a,b,.86,.90,"slab"); n=max(1,round((b-a)/seam)); w=(b-a)/n
    for i in range(n):
        if i: LB("seam",at,face,.598,.602,a+w*i-.002,a+w*i+.002,.12,.85,"black",bevel=0)
        LB("pull",at,face,.60,.62,a+w*(i+.5)-.13,a+w*(i+.5)+.13,.795,.805,"brass",bevel=0)
    e=[a]+[v for q in sorted(skip) for v in(max(a,q[0]),min(b,q[1]))]+[b]
    for s0,s1 in zip(e[::2],e[1::2]):
        if s1-s0>.05: LB("splash",at,face,0,.015,s0,s1,.90,1.50,"slab",bevel=0)
def fridge(room,at,face):
    """0.64 wide, doors open on a click."""
    w=.32
    for q in((0,.60,-w,-w+.02),(0,.60,w-.02,w),(0,.02,-w+.02,w-.02)): LB("fridge",at,face,*q,.02,1.80,"steel",bevel=0)
    LB("fridge",at,face,.02,.60,-w+.02,w-.02,1.78,1.80,"steel",bevel=0); LB("fridge",at,face,.02,.60,-w+.02,w-.02,.02,.06,"steel",bevel=0)
    for q in((.02,.03,-.30,.30,.06,1.78),(.03,.59,-.30,-.29,.06,1.78),(.03,.59,.29,.30,.06,1.78),(.03,.59,-.29,.29,1.12,1.16)): LB("inside",at,face,*q,"ceramic",bevel=0)
    for z in(.10,.42,.74,1.45): LB("inside",at,face,.03,.52,-.29,.29,z,z+.012,"glass",bevel=0)
    for f,s,z,q,h,m in((.12,-.15,.112,.16,.20,"ochre"),(.33,.10,.112,.14,.16,"burg"),(.16,-.17,.432,.10,.24,"linen"),(.31,-.02,.432,.09,.26,"olive"),(.22,.14,.432,.12,.12,"cream"),(.18,-.12,.752,.22,.10,"terra"),(.32,.12,.752,.12,.18,"ochre"),(.18,-.08,1.17,.22,.16,"flax"),(.22,.05,1.462,.18,.14,"cream")): LB("inside",at,face,f,f+q,s,s+q*.8,z,z+h,m,bevel=.015,seg=3)
    d=D[face]
    for k,z0,z1,p0,p1 in((room+" fridge",.02,1.135,.75,1.08),(room+" freezer",1.145,1.80,1.20,1.45)):
        part(LB("leaf",at,face,.602,.64,-w,w,z0,z1,"steel",bevel=.006),k); part(LB("pull",at,face,.64,.67,-w+.04,-w+.06,p0,p1,"black"),k); OPENERS.append(dict(id=k,room=room,kind="hinge",hinge=list(pt(at,face,.621,w)),out=list(d),along=[d[1],-d[0]],w=.64))
def kitchen(room):
    r=MAIN[room]; runs=[u for u in walls(room)]; merged=[]
    for u in runs:                    # a counter may run on under a window
        m=merged[-1] if merged else None
        if m and m[0]==u[0] and abs(m[3]-u[2])<.03 and u[1](0)==m[1](0): m[3]=u[3]; m[5].append((u[2],u[3],u[4]))
        else: merged.append([*u,[(u[2],u[3],u[4])]])
    def trim(u):                      # the longest stretch whose 0.62 m strip is free of doors
        face,P,a,b=u[:4]; best=(0,0); s=None; n=int(round((b-a)/.05))
        for i in range(n+1):
            ok=i<n and (lambda q:within(room,q) and clear_(room,q))(fp(P(a+.05*(i+.5)),face,0,.64,-.025,.025))
            if ok and s is None: s=i
            if not ok and s is not None: best=max(best,(i-s,s)); s=None
        return a+.05*best[1],a+.05*(best[1]+best[0])
    cand=[(*trim(u),u) for u in merged]; cand=[c for c in cand if c[1]-c[0]>=1.2]
    if not cand: NOTE(room,"no wall takes a counter; lay this room out by hand"); return
    win=lambda u:any(k!="solid" for *_,k in u[5]); A=max(cand,key=lambda c:min(c[1]-c[0],3.2)+(1.5 if win(c[2]) else 0)); face=A[2][0]; P=A[2][1]; a,b=A[0],min(A[1],A[0]+3.6); deep=(r[3]-r[1]) if D[face][1] else (r[2]-r[0]); wide=(r[2]-r[0]) if D[face][1] else (r[3]-r[1])
    # second run round a corner, if a 0.95 m aisle is left
    B2_=None
    for c in cand:
        f2=c[2][0]
        if f2 in(face,OPP[face]) or wide<1.62 or B2_: continue
        c0=c[2][1](0); corner=c0[0] if D[f2][0] else c0[1]      # position of the side wall along A
        if min(abs(corner-a),abs(corner-b))>.03: continue
        base=P(0)[1] if D[face][1] else P(0)[0]; lo,hi=c[0],c[1]
        if min(abs(lo-base),abs(hi-base))>.05: continue
        ln=min(hi-lo,2.6)
        if ln<1.25: continue
        B2_=(f2,c[2],(lo,lo+ln) if abs(lo-base)<.05 else (hi-ln,hi),abs(corner-a)<.03,abs(lo-base)<.05)
    # the fridge closes the free end of a run
    if B2_:                           # ... on solid wall, and only if enough counter is left for the hob
        (l2,h2),atlo=B2_[2],B2_[4]; q0,q1=(h2-.68,h2) if atlo else (l2,l2+.68)
        if h2-l2-1.30<.75 or any(k!="solid" and e1>q0+.01 and e0<q1-.01 for e0,e1,k in B2_[1][5]): B2_=None
    mid=(a+b)/2; at=P(mid); sg=1 if D[face][0]-D[face][1]>0 else -1; S_=lambda t:(t-mid)*sg       # t along the wall -> s in the piece's frame
    fr=None
    if B2_:
        f2,u2,(l2,h2),_,atlo=B2_; t=h2-.34 if atlo else l2+.34; fr=(u2[1](t),f2); l2,h2=(l2,h2-.70) if atlo else (l2+.70,h2); l2,h2=(l2+.60,h2) if atlo else (l2,h2-.60)
    else:
        OCC[room].append(fp(at,face,0,.64,*sorted((S_(a),S_(b)))))          # the counter itself, while the fridge looks for a place
        c=slot(room,.66,.68,front=.6,kinds=("solid",),faces="".join(f for f in "NESW" if f!=face),score=lambda p,f,_,t:-math.hypot(p[0]-at[0],p[1]-at[1]))
        OCC[room].pop()
        if c: fr=(c[1],c[2])
        elif b-a>2.6: e=min((a,b),key=lambda t:door_dist(room,P(t))); t=a+.34 if e==a else b-.34; fr=(P(t),face); a,b=(a+.70,b) if e==a else (a,b-.70)
    if fr: hold(room,fp(*fr,0,.66,-.33,.33)); fridge(room,*fr)
    else: NOTE(room,"no place for a fridge")
    hold(room,fp(at,face,0,.64,*sorted((S_(a),S_(b)))))
    wins=[(max(q[0],a),min(q[1],b)) for q in A[2][5] if q[2]!="solid" and min(q[1],b)-max(q[0],a)>.05]; ws=[tuple(sorted((S_(p),S_(q)))) for p,q in wins]
    sa,sb=sorted((S_(a),S_(b))); counter(room,at,face,sa,sb,skip=ws)
    sink=sum(max(ws,key=lambda q:q[1]-q[0]))/2 if ws else sa+(sb-sa)*(.72 if B2_ else .75); sink=min(max(sink,sa+.42),sb-.42)
    LB("sink",at,face,.12,.52,sink-.32,sink+.32,.892,.903,"steel"); LB("bowl",at,face,.16,.48,sink-.28,sink+.28,.898,.9045,"char",bevel=0); x,y=pt(at,face,.07,sink); K.cyl("tap",x,-y,.013,.90,1.20,M["brass"]); LB("tap",at,face,.07,.30,sink-.011,sink+.011,1.185,1.205,"brass"); LB("tap",at,face,.288,.304,sink-.008,sink+.008,1.12,1.19,"brass")
    hobs=None
    if B2_ and h2-l2>.75:
        f2,u2=B2_[:2]; m2=(l2+h2)/2; a2=u2[1](m2); hw=(h2-l2)/2; w2=[tuple(sorted(((q[0]-m2)*(1 if D[f2][0]-D[f2][1]>0 else -1),(q[1]-m2)*(1 if D[f2][0]-D[f2][1]>0 else -1)))) for q in u2[5] if q[2]!="solid" and q[1]>l2 and q[0]<h2]
        counter(room,a2,f2,-hw,hw,skip=w2); hold(room,fp(a2,f2,0,.64,-hw,hw)); hobs=(a2,f2,0,bool(w2))
        if hw>.72 and not w2:
            for s0,s1 in((-hw+.02,-.36),(.36,hw-.02)):
                for z in(1.50,1.86): LB("shelf",a2,f2,0,.27,s0,s1,z,z+.035,"walnut",bevel=.002)
                for z,h,m,k in((1.535,.20,"chalk",2),(1.895,.22,"clayp",0)): vase(*pt(a2,f2,.14,(s0+s1)/2),z,h,m,k)
    else: s=sa+.45 if sink-(sa+.45)>.70 or sb-sink<sink-sa else sb-.45; hobs=(at,face,s,any(q[0]<s+.3 and q[1]>s-.3 for q in ws))
    ha,hf,hs,hw_=hobs; LB("hob",ha,hf,.07,.55,hs-.30,hs+.30,.90,.906,"tv"); [K.cyl("burner",*(lambda p:(p[0],-p[1]))(pt(ha,hf,f,hs+s)),.065,.906,.922,M["black"]) for f in(.20,.42) for s in(-.15,.15)]; lathe("pot",*pt(ha,hf,.20,hs-.15),[(.09,.925),(.11,.94),(.112,1.04),(.105,1.045),(.10,1.06),(.02,1.075)],"clayp")
    if not hw_: LB("hood",ha,hf,.0,.43,hs-.33,hs+.33,1.62,2.30,"chalk",bevel=.03); LB("hood",ha,hf,.01,.42,hs-.30,hs+.30,1.60,1.625,"steel",bevel=0)
    # wall units wherever the main run has solid wall above it
    e=[sa]+[v for q in sorted(ws) for v in(q[0]-.03,q[1]+.03)]+[sb]
    for s0,s1 in zip(e[::2],e[1::2]):
        parts=[(s0,s1)] if hobs[0] is not at or hs+.36<s0 or hs-.36>s1 else [(s0,hs-.36),(hs+.36,s1)]
        for u0,u1 in parts:
            if u1-u0<.45: continue
            LB("upper",at,face,0,.35,u0,u1,1.50,2.28,"shell",bevel=.002); n=max(1,round((u1-u0)/.5)); w=(u1-u0)/n
            for i in range(n):
                if i: LB("seam",at,face,.349,.352,u0+w*i-.002,u0+w*i+.002,1.51,2.27,"black",bevel=0)
                q=u0+w*(i+1)-.045 if i%2==0 else u0+w*i+.045; LB("pull",at,face,.35,.37,q-.004,q+.004,1.54,1.74,"brass",bevel=0)
            LB("strip",at,face,.28,.295,u0+.03,u1-.03,1.485,1.498,glow(room,"strip"),bevel=0); k=max(1,round((u1-u0)/.8)); [add_light(room,"POINT",(*pt(at,face,.24,u0+(u1-u0)*(i+.5)/k),1.44),3.5,size=.04) for i in range(k)]
    fs=[s for s in(sa+.75+.1*i for i in range(int((sb-sa-1.1)/.1)+1)) if abs(s-sink)>.60 and (hobs[0] is not at or abs(s-hs)>.62)]
    if fs: x,y=pt(at,face,.30,fs[0]); lathe("bowl",x,y,[(.06,.90),(.13,.93),(.16,.985),(.155,.985),(.12,.938),(.03,.915)],"trav"); [puff("fruit",(x+dx,y+dy),"S",0,0,.985,(.07,.07,.07),m,.034,0,cuts=5) for dx,dy,m in((-.05,0,"ochre"),(.04,.04,"terra"),(.03,-.05,"ochre"))]
    if len(fs)>4: K.place("potted_plant_04",*(lambda p:(p[0],-p[1]))(pt(at,face,.24,fs[-1])),z=.90,height=.27)
    if deep>1.7: B("rug",*(lambda q:(max(q[0],r[0]+.7*(D[face][1]!=0 and B2_ is not None)),q[1],q[2],q[3]))(fp(at,face,.78,1.35,sink-.6,sink+.6)),.004,.016,"jute")
    FOCUS[room]=pt(at,face,.4,(sa+sb)/2)

# ------------------------------------------------ the small rooms
def toilet(room):
    far=lambda p,f,_,t:door_dist(room,p); sh=slot(room,.32,.80,kinds=("solid",),front=.4,score=lambda p,f,u,t:far(p,f,u,t)+.3*(u[3]-u[2]<1.8))
    if sh: hold(room,fp(sh[1],sh[2],0,.75,-.38,.38))
    wcx=slot(room,.64,.72,kinds=("solid","high"),front=.40,score=far) or slot(room,.64,.60,kinds=("solid","high"),front=.30,score=far)
    if wcx: hold(room,fp(wcx[1],wcx[2],0,.64,-.30,.30))
    va=slot(room,.47,.66,front=.45,score=lambda p,f,_,t:-door_dist(room,p)) or slot(room,.47,.66,front=.35,keep=False,score=far)
    if not(sh and wcx and va): NOTE(room,f"does not fit: {'' if sh else 'shower '}{'' if wcx else 'wc '}{'' if va else 'basin'}; lay it out by hand"); return
    hold(room,fp(va[1],va[2],0,.48,-.33,.33)); a,b=span(room,sh[1],sh[2]); acc=fp(sh[1],sh[2],0,.008,a,b); sh_=off(sh[1],sh[2],.008); mv=lambda v:off(v[1],v[2],.008) if v[2]==sh[2] and abs((v[1][0]-sh[1][0])*D[v[2]][0]+(v[1][1]-sh[1][1])*D[v[2]][1])<.01 else v[1]
    bath(room,mv(va),va[2],sh_,sh[2],mv(wcx),wcx[2],acc); c=slot(room,.08,.60,front=.4,score=lambda p,f,_,t:-math.hypot(p[0]-sh[1][0],p[1]-sh[1][1]))
    if c: LB("towel",c[1],c[2],.045,.06,-.28,.28,1.20,1.215,"brass",bevel=0); LB("towel",c[1],c[2],.035,.07,-.20,.12,.78,1.22,"linen",**soft(.012)); LB("towel",c[1],c[2],.03,.075,.14,.24,.90,1.22,"terra",**soft(.012)); hold(room,fp(c[1],c[2],0,.08,-.3,.3))
    corner_plant(room,"potted_plant_04",.42,.13); FOCUS[room]=pt(va[1],va[2],.2,0)
def lobby(room):
    c=next((c for w in(1.5,1.2,.9) for c in[slot(room,.36,w,front=.75)] if c),None)
    if c:
        w=min(1.5,2*min(-span(room,c[1],c[2])[0],span(room,c[1],c[2])[1])); w=next(q for q in(1.5,1.2,.9) if q<=w+.02); a,f=c[1],c[2]; n=round(w/.38); LB("shoe",a,f,0,.34,-w/2,w/2,.08,.90,"walnut",bevel=.004); LB("shoe",a,f,0,.35,-w/2,w/2,.90,.925,"trav",bevel=.004); LB("plinth",a,f,0,.28,-w/2+.04,w/2-.04,0,.08,"black",bevel=0); [LB("shoe",a,f,.34,.345,-w/2+w/n*i+.03,-w/2+w/n*(i+1)-.03,.13,.85,"cane",bevel=0) for i in range(n)]
        picture(a,f,min(.8,w-.2),.95,1.62,"pic2","walnut",.04); vase(*pt(a,f,.18,w/2-.25),.925,.30,"clayp",1); stems(*pt(a,f,.18,w/2-.25),1.18,7,.34); hold(room,fp(a,f,0,.36,-w/2,w/2)); FOCUS[room]=pt(a,f,.2,0)
    r=MAIN[room]; globe(room,(r[0]+r[2])/2,(r[1]+r[3])/2,2.22,.10,10)
def passage(room):
    for i,u in enumerate(sorted((u for u in walls(room) if u[4]=="solid" and u[3]-u[2]>.7),key=lambda u:-(u[3]-u[2]))[:2]):
        m=u[1]((u[2]+u[3])/2)
        if clear_(room,fp(m,u[0],0,.05,-.3,.3),True): picture(m,u[0],.55 if u[3]-u[2]<1.2 else .80,.70,1.55,("pic9","pic5")[i],"oakl",.04)
def balcony(room):
    r=MAIN[room]; w,h=r[2]-r[0],r[3]-r[1]; rl=[q for q in RAIL if near((q[0]+q[2])/2,(q[1]+q[3])/2)[1]==room]; q=max(rl,key=lambda q:max(q[2]-q[0],q[3]-q[1])) if rl else None
    if q:
        ax=q[2]-q[0]>q[3]-q[1]; f=("N" if q[1]>(r[1]+r[3])/2 else "S") if ax else ("W" if q[0]>(r[0]+r[2])/2 else "E"); lo,hi=(r[0],r[2]) if ax else (r[1],r[3]); at=((lo+hi)/2,r[3] if f=="N" else r[1]) if ax else (r[2] if f=="W" else r[0],(lo+hi)/2); L_=min(hi-lo-.3,3.0); deep=h if ax else w
        if deep>.95:
            LB("planter",at,f,.05,.33,-L_/2,L_/2,-.02,.32,"chalk",bevel=.01); hold(room,fp(at,f,0,.36,-L_/2,L_/2)); n=max(2,int(L_/.55))
            for i in range(n): plant(("potted_plant_02","potted_plant_01")[i%2],*pt(at,f,.19,-L_/2+L_*(i+.5)/n),(.54,.76,.50,.68)[i%4],.32)
    lounge=None; sl=[((k[0]+k[2])/2,(k[1]+k[3])/2) for k in KEEP[room]] or [((r[0]+r[2])/2,(r[1]+r[3])/2)]; spots=[]
    for i in range(int((w-.90)/.05)+1):
        for j in range(int((h-.90)/.05)+1):
            p=(r[0]+.45+i*.05,r[1]+.45+j*.05); b=(p[0]-.42,p[1]-.42,p[0]+.42,p[1]+.42)
            if clear_(room,b): spots.append((min(math.hypot(p[0]-c[0],p[1]-c[1]) for c in sl),p,b))
    if spots: _,lounge,b=max(spots); hold(room,b)
    else: FOCUS[room]=(r[0]+w*.12,r[1]+h*.5) if w>h else (r[0]+w*.5,r[1]+h*.12)
    if lounge:
        c=((r[0]+r[2])/2,(r[1]+r[3])/2); tub(*lounge,math.degrees(math.atan2(c[0]-lounge[0],c[1]-lounge[1])),"mush"); best=None
        for i in range(16):
            a=i*math.pi/8; p=(lounge[0]+.70*math.cos(a),lounge[1]+.70*math.sin(a)); b=(p[0]-.2,p[1]-.2,p[0]+.2,p[1]+.2)
            if within(room,b) and clear_(room,b): best=p; hold(room,b); break
        if best: disc("side",*best,.19,.38,.405,"trav"); lathe("side",*best,[(.10,-.02),(.03,.06),(.03,.38)],"brass"); vase(*best,.405,.14,"clayp",2)
        FOCUS[room]=lounge
    for x,y in((r[0]+.16,r[1]+.16),(r[2]-.16,r[1]+.16),(r[0]+.16,r[3]-.16),(r[2]-.16,r[3]-.16)):
        if clear_(room,(x-.1,y-.1,x+.1,y+.1)): globe(room,x,y,.08,.10,3,False); hold(room,(x-.1,y-.1,x+.1,y+.1)); break
    if min(w,h)>1.2 and lounge: B("rug",max(r[0]+.1,lounge[0]-.8),max(r[1]+.1,lounge[1]-.6),min(r[2]-.1,lounge[0]+.8),min(r[3]-.1,lounge[1]+.6),-.018,-.008,"jute")
def utility(room):
    c=slot(room,.62,.62,kinds=("solid","window","high"),front=.4,score=lambda p,f,_,t:door_dist(room,p))
    if c: a,f=c[1],c[2]; LB("washer",a,f,.02,.60,-.30,.30,-.02,.85,"ceramic",bevel=.02); x,y=pt(a,f,.60,0); o=K.cyl("washer_door",x,-y,.20,-.012,.012,M["tv"]); o.rotation_euler=(0,math.pi/2,math.atan2(-D[f][1],D[f][0])); o.location.z=.45; hold(room,fp(a,f,0,.64,-.32,.32)); FOCUS[room]=pt(a,f,.3,0)
    corner_plant(room,"potted_plant_02",.75,.20)
def study(room):
    c=slot(room,.92,1.40,front=0,score=lambda p,f,_,t:door_dist(room,p)) or slot(room,.92,1.10,front=0)
    if c: desk(room,c[1],c[2],1.40 if c[3][3]-c[3][2]>=1.4 else 1.10); FOCUS[room]=pt(c[1],c[2],.4,0)
    c=slot(room,.34,1.20,front=.6); 
    if c: console(room,c[1],c[2],1.20,"pic9",.9,.7)
    corner_plant(room); drapes(room); soffit(room,MAIN[room],band=.34,w=6)
def pooja(room):
    c=slot(room,.36,.9,front=.3) or slot(room,.36,.6,front=.3)
    if c: a,f=c[1],c[2]; w=.44; panel(room,a,f,"clay"); LB("shoe",a,f,0,.34,-w,w,.0,.80,"walnut",bevel=.004); LB("shoe",a,f,0,.35,-w,w,.80,.825,"trav",bevel=.004); lathe("bowl",*pt(a,f,.18,0),[(.05,.825),(.12,.85),(.145,.885),(.14,.885),(.11,.855),(.03,.84)],"brass"); [vase(*pt(a,f,.17,s),.825,.22,"clayp",2) for s in(-.28,.28)]; FOCUS[room]=pt(a,f,.2,0)
    r=MAIN[room]; globe(room,(r[0]+r[2])/2,(r[1]+r[3])/2,2.1,.09,8)
def store(room): pass
def furnish(room): dict(bedroom=bedroom,master=bedroom,living=living,dining=dining,kitchen=kitchen,toilet=toilet,lobby=lobby,passage=passage,balcony=balcony,utility=utility,study=study,pooja=pooja,store=store)[TYPE[room]](room)

def auto_spots(room):
    """Ceiling spots: round a lowered border where there is one, else down the middle; (points, watts)."""
    pts=[]
    if room in SOFFIT:
        r=SOFFIT[room][0]; i=.18; 
        for x0,y0,x1,y1 in((r[0]+i,r[1]+i,r[2]-i,r[1]+i),(r[0]+i,r[3]-i,r[2]-i,r[3]-i)): n=max(1,round((x1-x0)/1.6)); pts+=[(x0+(x1-x0)*(k+.5)/n,y0) for k in range(n)]
        for x in(r[0]+i,r[2]-i): n=max(1,round((r[3]-r[1])/1.8)); pts+=[(x,r[1]+(r[3]-r[1])*(k+.5)/n) for k in range(n)]
        for t in ROOMS[room]:
            if t!=MAIN[room]: pts.append(((t[0]+t[2])/2,(t[1]+t[3])/2))
        return pts,max(8,min(15,100/len(pts)))
    for t in ROOMS[room]:
        w,h=t[2]-t[0],t[3]-t[1]; n=max(1,round(max(w,h)/1.35)); m=2 if min(w,h)>2.2 else 1
        for k in range(n):
            for q in range(m): a,b=(k+.5)/n,(q+.5)/m; pts.append((t[0]+w*a,t[1]+h*b) if w>=h else (t[0]+w*b,t[1]+h*a))
    ar=sum((t[2]-t[0])*(t[3]-t[1]) for t in ROOMS[room]); return pts,max(12,min(24,(16+ar*7)/len(pts)))

def report():
    """Called once every room is laid out: pieces standing in each other are a mistake in a rule or in interior.py."""
    for room,q,o in BUMP: NOTE(room,f"two pieces overlap: {q} and {o}")
