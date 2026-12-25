"""Flat -> browser: one mesh per room, baked light per circuit (light adds up, so the page can mix any switches), GLB + scene.json.
FLAT=<project folder> blender -b --factory-startup -P export.py -- [--rooms A,B] [--spp 64] [--dayspp 192] [--nobake 1]"""
import json,math,os,sys,time
ENGINE=os.path.dirname(os.path.abspath(__file__)); HERE=os.path.abspath(os.environ["FLAT"]); W=f"{HERE}/raw"; os.makedirs(W,exist_ok=True)
G={"__file__":f"{ENGINE}/build.py","__name__":"flat"}; exec(compile(open(f"{ENGINE}/build.py").read(),"build.py","exec"),G)
import bpy,bmesh,numpy as np
from mathutils import Vector
globals().update({k:G[k] for k in("scene","K","M","CEIL","OPT","ROOMS","OPEN","RAIL","switch","SKY","H","C","xs","ys","zs","LB","PR","SHELL","OPENERS","LEAF","B","PLAN","TYPE","OPT_","SH","sides","is_out","near","SOFFIT","FOCUS","X0","Y0","X1","Y1","CX","CY")})
D=G["D"]
def room_of(x,y):
    best=min(((max(r[0]-x,0,x-r[2])**2+max(r[1]-y,0,y-r[3])**2),n) for n,rs in ROOMS.items() for r in rs); return best[1],best[0]**.5
# ---------------- collisions: solid cells at chest height, then furniture footprints
kz=next(k for k in range(len(zs)-1) if zs[k]<=1.0<zs[k+1]); col=[]
for i in range(len(xs)-1):
    j=0
    while j<len(ys)-1:
        if C[i,j,kz]=="#":
            j0=j
            while j<len(ys)-1 and C[i,j,kz]=="#": j+=1
            col.append([xs[i],ys[j0],xs[i+1],ys[j]])
        else: j+=1
NWALL=len(col); col+=[list(r) for r in RAIL]; col+=[list(o[2]) for o in OPEN if o[1]=="Entrance"]      # the front door is the edge of the world
[o.modifiers.remove(o.modifiers["t"]) for o in scene.objects if "t" in o.modifiers]      # thin cloth: one side is enough for the page
dg=bpy.context.evaluated_depsgraph_get(); src=[]          # (object, matrix, is_model)
for inst in dg.object_instances:
    o=inst.object
    if o.type!="MESH": continue
    src.append((o.original,inst.matrix_world.copy(),inst.is_instance))
SKIP=("rug","plate","floor","ceil","walls","city","ground","book","lamp","pend","cord","disc","trim","strip","art","pillow","mirror_light","door ","leaf","pull","inside","wardrobe","fridge","plinth","cushion","duvet","throw","stem","vase","bowl","towel","jaali","tap","runner","mattress","fruit","pot","board","wallpanel")
TALL=[]           # what blocks the view at eye height
BOXES=[]          # everything that stands near a wall, so no light switch lands behind it
groups={}; first={}; PART={o["id"]:i+1 for i,o in enumerate(OPENERS)}; foot={}
def bounds(o,mw): p=[mw@Vector(c) for c in o.bound_box]; return [min(q[i] for q in p) for i in range(3)],[max(q[i] for q in p) for i in range(3)]
def put(key,ob): groups.setdefault(key,[]).append(ob)
def fresh(o,mw,name):
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); me.transform(mw)
    if mw.determinant()<0: me.flip_normals()
    n=bpy.data.objects.new(name,me); scene.collection.objects.link(n); return n
FX={"glass","rail","sheer","frost"}
for o,mw,isinst in src:
    k=o.name.split(".")[0]; lo,hi=bounds(o,mw); cx,cy=(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2; rn,dist=room_of(cx,cy)
    if lo[2]<1.32 and hi[2]>1.12 and hi[0]-lo[0]<8 and k not in("walls","city","ground"): BOXES.append((lo[0],-hi[1],hi[0],-lo[1]))
    if lo[2]<1.45 and hi[2]>1.55 and hi[0]-lo[0]<8 and hi[1]-lo[1]<8 and not k.startswith(("walls","city","ground","glass","rail","curtain","cord","frame","lamp","art","wallpanel","strip","mirror")): TALL.append((lo[0],-hi[1],hi[0],-lo[1]))
    solid=hi[2]>.15 and lo[2]<1.3 and not k.startswith(SKIP)
    if isinst:
        n=fresh(o,mw,k); nf=len(n.data.polygons)
        if nf>6000:
            md=n.modifiers.new("d","DECIMATE"); md.ratio=6000/nf; bpy.context.view_layer.update(); d2=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(n.evaluated_get(d2)); n.modifiers.clear(); n.data=me
        put("model|"+rn,n)
        g_=.28 if hi[0]-lo[0]>1.1 else .05      # a turned lounge chair fills far less than its box
        if solid: col.append([lo[0]+g_,-hi[1]+g_,hi[0]-g_,-lo[1]-g_])
        continue
    if solid: col.append([lo[0],-hi[1],hi[0],-lo[1]])
    mats=[s.material.name.split(".")[0] if s.material else "" for s in o.material_slots]
    if k in("wardrobe","fridge","leaf"):      # one footprint per cupboard: you cannot step inside
        f=foot.setdefault((rn,k=="fridge" or (k=="leaf" and TYPE[rn]=="kitchen")),[9e9,9e9,-9e9,-9e9]); f[0]=min(f[0],lo[0]); f[1]=min(f[1],-hi[1]); f[2]=max(f[2],hi[0]); f[3]=max(f[3],-lo[1])
    if k.startswith("door "): put("door|"+k[5:],fresh(o,mw,k)); continue
    if k=="inside": put(("fx|" if mats[0] in FX else "in|")+rn,fresh(o,mw,k)); continue
    if k in("city","ground"): put("city|",fresh(o,mw,k)); continue
    n=fresh(o,mw,k)
    if k=="curtain" and sum((f.normal.x*o["inn"][0]-f.normal.y*o["inn"][1])*f.area for f in n.data.polygons)<0: n.data.flip_normals()      # one-sided cloth must face the room
    if "part" in o: at=n.data.attributes.new("part","INT","FACE"); at.data.foreach_set("value",[PART[o["part"]]]*len(n.data.polygons))
    if k=="trim": n.data.materials.clear(); n.data.materials.append(first.setdefault("trim",PR("ceiltrim",(.82,.81,.79),.3)))
    if k in("floor","ceil") or k.startswith(("floor ","ceil ")):
        rn=k.split(" ",1)[1]; bm=bmesh.new(); bm.from_mesh(n.data); s=1 if k.startswith("floor") else -1
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z*s<.5],context="FACES"); bm.to_mesh(n.data); bm.free()
    if k=="walls":                    # hand every wall face to the room it looks into
        me=n.data; owner=[]
        for f in me.polygons:
            c=f.center+f.normal*.02; x,y=c.x,-c.y
            r=next((q for q,rs in ROOMS.items() for t in rs if t[0]-1e-3<=x<=t[2]+1e-3 and t[1]-1e-3<=y<=t[3]+1e-3),None) if f.normal.z<.9 or c.z<H-.1 else None
            if r is None and me.materials[f.material_index].name.startswith("upvc"): r=room_of(x,y)[0]
            owner.append(r)
        for r in set(owner):
            bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i,q in enumerate(owner) if q!=r],context="FACES")
            m2=bpy.data.meshes.new("w"); bm.to_mesh(m2); bm.free(); [m2.materials.append(m) for m in me.materials]
            w=bpy.data.objects.new("w",m2); scene.collection.objects.link(w); put("room|"+r if r else "ext|",w)
        bpy.data.objects.remove(n); continue
    if mats and mats[0] in FX: put("fx|"+rn,n)
    elif k=="mirror": n["room"]=rn; put("mirror|"+rn,n)
    else: put("room|"+rn,n)
col+=[[round(v,3) for v in f] for f in foot.values()]
DOORS=[]
for n,q in LEAF.items():                 # hinge = the end of the open leaf that touches the opening
    o=next(z[2] for z in OPEN if z[1]==n and z[0]=="door"); ax=q[2]-q[0]>q[3]-q[1]; cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2; e=[(q[0],cy),(q[2],cy)] if ax else [(cx,q[1]),(cx,q[3])]; oc=((o[0]+o[2])/2,(o[1]+o[3])/2)
    e.sort(key=lambda p:(p[0]-oc[0])**2+(p[1]-oc[1])**2); hg,far=e; L=((far[0]-hg[0])**2+(far[1]-hg[1])**2)**.5; alx=o[2]-o[0]>o[3]-o[1]
    cl=(1 if oc[0]>hg[0] else -1,0) if alx else (0,1 if oc[1]>hg[1] else -1); s=.25
    side=[room_of(oc[0],oc[1]+k*s) if alx else room_of(oc[0]+k*s,oc[1]) for k in(-1,1)]
    DOORS.append(dict(id=n,hinge=hg,open=[(far[0]-hg[0])/L,(far[1]-hg[1])/L],closed=cl,w=L,rooms=[a if d<.01 else None for a,d in side],alongX=alx))
# the rest of the building, seen only by the light: the floors above, and a block against every side without windows or railings
gl=[d for k,n,q in OPEN if k in("slider","window","vent") for rm,d in sides(q) if rm is None]+[((0,1 if (q[1]+q[3])/2>CY else -1) if q[2]-q[0]>q[3]-q[1] else (1 if (q[0]+q[2])/2>CX else -1,0)) for q in RAIL]
MASS=[SH(m[:4])+tuple(m[4:]) for m in PLAN["mass"]] if "mass" in PLAN else [(X0-6,Y0-6 if (0,-1) not in gl else Y0-.15,X1+6 if (1,0) not in gl else X1+.15,Y1+.15 if (0,1) in gl else Y1+6,3.2,6)]+[m for d,m in(((0,-1),(X0-6,Y0-9,X1+6,Y0-.17,-3,6)),((0,1),(X0-6,Y1+.17,X1+6,Y1+9,-3,6)),((-1,0),(X0-9,Y0-6,X0-.17,Y1+6,-3,6)),((1,0),(X1+.17,Y0-6,X1+9,Y1+6,-3,6))) if d not in gl]
for m in MASS: put("mass|",B("mass",*m,"ext",bevel=0))
# ---------------- where you can stand: a 5 cm grid, walked from the front door
R_=.17; gx,gy=np.meshgrid(np.arange(X0-.2,X1+.2,.05),np.arange(Y0-.2,Y1+.2,.05),indexing="ij"); clear=np.full(gx.shape,9.)
for a,b,c,d in col+[list(q) for q in LEAF.values()]: clear=np.minimum(clear,np.hypot(np.maximum(np.maximum(a-gx,0),gx-c),np.maximum(np.maximum(b-gy,0),gy-d)))
ent=next(o for o in OPEN if o[1]=="Entrance"); er,ed=next(q for q in sides(ent[2]) if q[0]); e0=((ent[2][0]+ent[2][2])/2+ed[0]*.5,(ent[2][1]+ent[2][3])/2+ed[1]*.5)
ok=clear>=R_; seen=np.zeros_like(ok); st=[tuple(np.unravel_index(np.argmin(np.hypot(gx-e0[0],gy-e0[1])+9*~ok),ok.shape))]; seen[st[0]]=True
while st:
    i,j=st.pop()
    for a,b in((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
        if 0<=a<ok.shape[0] and 0<=b<ok.shape[1] and ok[a,b] and not seen[a,b]: seen[a,b]=True; st.append((a,b))
START={}; inr=lambda n,x,y:any(t[0]<=x<=t[2] and t[1]<=y<=t[3] for t in ROOMS[n])
wall=np.zeros_like(ok)
for a,b,c,d in TALL+[r for r in col[:NWALL]]: wall|=(gx>=a-.02)&(gx<=c+.02)&(gy>=b-.02)&(gy<=d+.02)
def view(x,y,f,n):
    """How much of the room you see from here: mean clear depth over a 70 degree fan towards f, up to 4 m."""
    q=math.atan2(f[1]-y,f[0]-x); tot=0
    for k in range(15):
        a=q+math.radians(-35+5*k); g=.1
        while g<4:
            i,j=round((x+g*math.cos(a)-gx[0,0])/.05),round((y+g*math.sin(a)-gy[0,0])/.05)
            if not(0<=i<wall.shape[0] and 0<=j<wall.shape[1]) or wall[i,j]: break
            g+=.04
        tot+=g*(1.6 if 4<k<10 else 1)-(4 if g<.75 else 1.5 if g<1.1 else 0)
    return tot/18
for n,rs in ROOMS.items():
    big=max(rs,key=lambda t:(t[2]-t[0])*(t[3]-t[1])); f=FOCUS.get(n) or ((big[0]+big[2])/2,(big[1]+big[3])/2); best=None
    for i,j in zip(*np.nonzero(seen&(clear>=.21))):
        x,y=float(gx[i,j]),float(gy[i,j])
        if (i+j)%2 or not all(inr(n,x+a,y+b) for a in(-.15,.15) for b in(-.15,.15)): continue
        d=math.hypot(x-f[0],y-f[1]); sc=view(x,y,f,n)+.22*min(d,3.4)+min(float(clear[i,j]),.5)-4*(d<.9)
        if best is None or sc>best[0]: best=(sc,x,y)
    if not best: print("UNREACHABLE",n,"- move the furniture or widen the way in"); continue
    START[n]=[round(best[1],2),round(best[2],2),round(f[0],2),round(f[1],2)]
if "Entrance" in LEAF: START[er]=[round(e0[0],2),round(e0[1],2),round(e0[0]+ed[0]*3,2),round(e0[1]+ed[1]*3,2)] if clear[np.unravel_index(np.argmin(np.hypot(gx-e0[0],gy-e0[1])),ok.shape)]>=.2 else START[er]
for n in ROOMS:                  # with every door standing open, is part of a room cut off?
    m=np.zeros_like(ok)
    for t in ROOMS[n]: m|=(gx>t[0])&(gx<t[2])&(gy>t[1])&(gy<t[3])
    m&=clear>=R_+.03; k=int((m&seen).sum()); t=int(m.sum())
    if t and k/t<.75: print(f"CUT OFF {n}: only {100*k//t}% of its free floor can be reached with the doors open")
START.update({k:[v[0]-G["OX"],v[1]-G["OY"],v[2]-G["OX"],v[3]-G["OY"]] for k,v in PLAN.get("start",{}).items()})
# ---------------- one switch per room: beside a way in, on solid wall, nothing in front of it
def solid(x,y,z=1.22):
    f=lambda v,A:next((i for i in range(len(A)-1) if A[i]<=v<A[i+1]),-1); return C.get((f(x,xs),f(y,ys),f(z,zs)))=="#"
SW={}
for n,rs in ROOMS.items():
    ways=[q for k,_,q in OPEN if k in("door","open","slider") and any(m==n for m,d in sides(q))]; best=None
    for t in rs:
        for f,x_,y_ in(("S",None,t[1]),("N",None,t[3]),("E",t[0],None),("W",t[2],None)):
            lo,hi=(t[0],t[2]) if x_ is None else (t[1],t[3]); d=D[f]
            for i in range(int((hi-lo-.2)/.05)+1):
                v=lo+.1+.05*i; x,y=(v,y_) if x_ is None else (x_,v)
                if not all(solid(x-d[0]*.07+e*(x_ is None),y-d[1]*.07+e*(x_ is not None)) for e in(-.08,0,.08)): continue
                bx=sorted((x-.06*abs(d[1]),x+.06*abs(d[1]),x+d[0]*.08)); by=sorted((y-.06*abs(d[0]),y+.06*abs(d[0]),y+d[1]*.08))
                if any(q[0]<bx[2] and q[2]>bx[0] and q[1]<by[2] and q[3]>by[0] for q in BOXES): continue
                if min(math.hypot(x+d[0]*g-gx[i2],y+d[1]*g-gy[i2]) for g in(.45,) for i2 in[tuple(np.argwhere(seen)[np.argmin(np.hypot(gx[seen]-x-d[0]*g,gy[seen]-y-d[1]*g))])])>.6: continue
                sc=min((abs(math.hypot(max(q[0]-x,0,x-q[2]),max(q[1]-y,0,y-q[3]))-.2) for q in ways),default=0)
                if best is None or sc<best[0]: best=(sc,(round(x,3),round(y,3)),f)
    if best: SW[n]=best[1:]
    else: print("NO WALL FOR A SWITCH",n)
for n,v in PLAN.get("switches",{}).items(): SW[n]=((v[0]-G["OX"],v[1]-G["OY"]),v[2])
sw={}
for r,(at,f) in SW.items():
    a=LB("switch",at,f,.0,.012,-.045,.045,1.15,1.29,"white",bevel=.003); b=LB("switch",at,f,.012,.018,-.018,.018,1.185,1.255,"black",bevel=.002); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    for o in(a,b): n=fresh(o,o.matrix_world,"switch"); put("switch|"+r,n)
    sw[r]=[at[0]+D[f][0]*.02,at[1]+D[f][1]*.02,1.22]; [bpy.data.objects.remove(o) for o in(a,b)]
for o in list(scene.objects):         # the originals have been copied
    if o.type in("MESH","EMPTY") and not any(o is q for g in groups.values() for q in g): bpy.data.objects.remove(o)
def join(obs,name):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=name; return o
def metre_uv(me):
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    uv=me.uv_layers.new(name="uv").data
    for f in me.polygons:
        a=[abs(v) for v in f.normal]; i=a.index(max(a))
        for l in f.loop_indices: c=me.vertices[me.loops[l].vertex_index].co; uv[l].uv=(c.y,c.z) if i==0 else (c.x,c.z) if i==1 else (c.x,c.y)
OB={}
for key,obs in groups.items():
    if not key.startswith("model"): [metre_uv(o.data) for o in obs]
    OB[key]=join(obs,key)
RM=[r for r in ROOMS if "room|"+r in OB]
# Blender unwraps a little differently on every run, so each room's layout is kept beside its maps and used again
import hashlib,shutil
UVH={}
for r in RM:
    o=OB["room|"+r]; me=o.data; lm=me.uv_layers.new(name="lm"); me.uv_layers.active=me.uv_layers["lm"]; fp=f"{W}/{r}.uv.npz"; nl=len(me.loops)
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",co); vi=np.empty(nl,np.int32); me.loops.foreach_get("vertex_index",vi); pt3=co.reshape(-1,3)[vi]; uv=np.empty(nl*2,np.float32); old=np.load(fp) if os.path.exists(fp) else None
    if old is not None and old["at"].shape==pt3.shape and np.allclose(old["at"],pt3,atol=1e-4): uv=old["uv"]; me.uv_layers["lm"].data.foreach_set("uv",uv)
    else:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.0015,area_weight=0,correct_aspect=True,scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT")
        me.uv_layers["lm"].data.foreach_get("uv",uv)
        if "nobake" not in OPT:
            gone=[f for f in os.listdir(W) if f.startswith(r+"__")]
            if gone: q=f"{W}/old-{time.strftime('%Y%m%d-%H%M%S')}"; os.makedirs(q,exist_ok=True); [shutil.move(f"{W}/{f}",q) for f in gone]; print(f"CHANGED {r}: its {len(gone)} maps are set aside in {q} and calculated again")
            np.savez(fp,at=pt3,uv=uv)
    UVH[r]=hashlib.md5(np.round(uv,5).tobytes()).hexdigest()
# ---------------- which circuits reach which room: through openings and shared open borders
nb={r:[] for r in RM}
def pair(a,b):
    if a!=b and b not in nb[a]: nb[a].append(b); nb[b].append(a)
TOUCH=[(a,b) for i,a in enumerate(ROOMS) for b in list(ROOMS)[i+1:] if any(min(p[2],q[2])-max(p[0],q[0])>-.02 and min(p[3],q[3])-max(p[1],q[1])>-.02 and max(min(p[2],q[2])-max(p[0],q[0]),min(p[3],q[3])-max(p[1],q[1]))>.5 for p in ROOMS[a] for q in ROOMS[b])]
for x,y in TOUCH: pair(x,y)      # rooms with no wall between them
for kind,n,r in OPEN:
    if kind=="vent" or n=="Entrance": continue
    ax=r[2]-r[0]>r[3]-r[1]; cx,cy=(r[0]+r[2])/2,(r[1]+r[3])/2; q=[room_of(*( (cx,cy+s*.2) if ax else (cx+s*.2,cy))) for s in(-1,1)]
    if q[0][1]<.01 and q[1][1]<.01: pair(q[0][0],q[1][0])
nb={r:v[:6] for r,v in nb.items()}; print("NEIGHBOURS",nb)
print("FACES",{k:len(o.data.polygons) for k,o in OB.items()})
one=[{r} for r in ROOMS]          # open-plan rooms share one bounce of sunlight, so no seam shows on the floor
for a,b in TOUCH+[tuple(q[0] for q in sides(r)) for k,n,r in OPEN if k=="open"]:
    if a and b: A_,B_=next(g for g in one if a in g),next(g for g in one if b in g); A_ is B_ or (A_.update(B_),one.remove(B_))
GLASS=[]          # openings the sun can reach: room, clear width, depth of the slab outside, head, sill, plan direction it looks to
for k,n,r in OPEN:
    if k not in("slider","window"): continue
    for (rm,d),(o2,d2) in(sides(r),sides(r)[::-1]):
        if rm is None or is_out(rm) or not(o2 is None or is_out(o2)): continue
        z0,z1=G["zspan"](k,n); dp=0 if o2 is None else .15+max((t[3]-t[1]) if d[0]==0 else (t[2]-t[0]) for t in ROOMS[o2]); GLASS.append([rm,round(max(r[2]-r[0],r[3]-r[1]),2),round(dp,2),z1,z0,d2[0],d2[1]])
for r in RAIL:
    ax=r[2]-r[0]>r[3]-r[1]; cx,cy=(r[0]+r[2])/2,(r[1]+r[3])/2; rm=near(cx,cy)[1]; t=ROOMS[rm][0]; d=(0,1 if cy>(t[1]+t[3])/2 else -1) if ax else (1 if cx>(t[0]+t[2])/2 else -1,0); GLASS.append([rm,round(max(r[2]-r[0],r[3]-r[1])-.15,2),0,H,1,*d])
FF=PLAN.get("faces") or {}; fd={"S":0,"W":-90,"N":180,"E":90}[FF.get("side","S")]          # plan["faces"]={"room","side","bearing"}: the way one balcony or window looks
json.dump({"uv":UVH,"title":PLAN.get("title","Flat"),"place":PLAN.get("place"),"types":TYPE,"start":START,"entry":er,"box":[round(v,3) for v in(X0,Y0,X1,Y1)],"glass":GLASS,"one":[sorted(g) for g in one if len(g)>1],
 "faces":dict(room=FF.get("room"),bearing=FF.get("bearing"),off=fd),"doors":DOORS,"openers":OPENERS,"rooms":ROOMS,"nb":nb,"col":[[round(v,3) for v in r] for r in col],"switch":sw,"H":H},open(f"{HERE}/scene.json","w"))
# ---------------- bake
if "nobake" not in OPT:
    cy=scene.cycles; cy.samples=int(OPT.get("spp",64)); cy.use_adaptive_sampling=False; cy.max_bounces=5; cy.diffuse_bounces=4; cy.sample_clamp_indirect=3; scene.render.use_persistent_data=False
    bk=scene.render.bake; bk.use_pass_direct=bk.use_pass_indirect=True; bk.use_pass_color=False; bk.margin=6; bk.use_clear=True
    NIGHT=[o for o in scene.objects if o.type=="LIGHT" and o.name.startswith("night")]; todo=OPT["rooms"].split(",") if "rooms" in OPT else RM
    day=bpy.data.worlds.new("day"); day.use_nodes=True; dn,dl=day.node_tree.nodes,day.node_tree.links; db=next(n for n in dn if n.type=="BACKGROUND"); tc=dn.new("ShaderNodeTexCoord"); sp=dn.new("ShaderNodeSeparateXYZ"); dl.new(tc.outputs["Generated"],sp.inputs[0])
    dl.new(K.ramp(dn,dl,sp.outputs[2],[(0,(.26,.25,.22)),(.001,(.85,.90,1.0)),(1,(.55,.72,1.0))],"LINEAR"),db.inputs["Color"]); dusk=scene.world
    PORTAL=[]                        # tell the sampler where the sky comes in, or deep rooms stay grainy
    HO=[]                       # (rect, z0, z1, plan direction into the flat)
    for k,n,q in OPEN:
        sd=sides(q)
        if k in("slider","window","vent"): HO+=[(q,*G["zspan"](k,n),d) for (rm,d),(o2,_) in(sd,sd[::-1]) if rm and not is_out(rm) and (o2 is None or is_out(o2))]
    for q in RAIL: ax=q[2]-q[0]>q[3]-q[1]; t=ROOMS[near((q[0]+q[2])/2,(q[1]+q[3])/2)[1]][0]; HO.append((q,.1,H,(0,-1 if q[1]>(t[1]+t[3])/2 else 1) if ax else (-1 if q[0]>(t[0]+t[2])/2 else 1,0)))
    for (x0,y0,x1,y1),z0,z1,(nx,ny) in HO:
        w=max(x1-x0,y1-y0); o=K.light("portal","AREA",((x0+x1)/2+nx*.09,-((y0+y1)/2+ny*.09),(z0+z1)/2),1,size=w,size_y=z1-z0); o.rotation_euler=Vector((nx,-ny,0)).to_track_quat("-Z","Y").to_euler(); o.data.cycles.is_portal=True; o.hide_render=True; PORTAL.append(o)
    def state(c):
        scene.world=day if c=="day" else dusk
        for n in ROOMS: switch(n,1.0 if n==c else 0.0)
        for o in NIGHT: o.hide_render=c is not None
        SKY.default_value=0 if c else .38
        for o in OB.values(): o.hide_render=False
        for o in PORTAL: o.hide_render=c!="day"
        cy.samples=int(OPT.get("dayspp",320)) if c=="day" else int(OPT.get("spp",64)); cy.sample_clamp_indirect=0 if c=="day" else 3
        OB["city|"].hide_render=c is not None; OB["mass|"].hide_render=c!="day"
        for k,o in OB.items():
            if k.startswith("door|"): o.hide_render=True      # doors move, so they never leave a shadow in the maps
    for c in [None,"day"]+list(ROOMS):
        state(c)
        for r in todo:
            if c not in (None,"day",r) and c not in nb[r]: continue
            fp=f"{W}/{r}__{c or 'night'}.npy"
            if os.path.exists(fp): continue
            S=2048 if TYPE[r]=="living" and c in(None,r,"day") else 1024; t=time.time(); o=OB["room|"+r]; im=bpy.data.images.new("bk",S,S,float_buffer=True,alpha=True)
            for s in o.material_slots:
                N=s.material.node_tree.nodes; n=N.get("BAKE") or N.new("ShaderNodeTexImage"); n.name="BAKE"; n.image=im; N.active=n
            bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
            bpy.ops.object.bake(type="DIFFUSE",uv_layer="lm"); a=np.empty(S*S*4,np.float32); im.pixels.foreach_get(a); np.save(fp,a.reshape(S,S,4)[::-1].astype(np.float16)); bpy.data.images.remove(im)
            print(f"BAKE {r} <- {c or 'night'} {time.time()-t:.1f}s max {a.reshape(-1,4)[:,:3].max():.2f}",flush=True)
# ---------------- leaves were unwrapped and baked with their room; now cut them free
for r_ in RM:
    o=OB["room|"+r_]; at=o.data.attributes.get("part")
    if not at: continue
    v=[d.value for d in at.data]
    for q in sorted(set(v)-{0}):
        c=o.copy(); c.data=o.data.copy(); scene.collection.objects.link(c); bm=bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i,z in enumerate(v) if z!=q],context="FACES"); bm.to_mesh(c.data); bm.free(); c.name=f"part|{r_}|{q-1}"; OB[c.name]=c
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i,z in enumerate(v) if z],context="FACES"); bm.to_mesh(o.data); bm.free()
# ---------------- export: plain named materials (the page dresses them), small textures on the models
plain={}
for k,o in OB.items():
    if k.startswith("model"): continue
    for s in o.material_slots:
        n=s.material.name.split(".")[0]
        if n not in plain: plain[n]=bpy.data.materials.new("m:"+n); plain[n].use_nodes=True
        s.material=plain[n]
for im in bpy.data.images:
    if im.size[0]>512: im.scale(512,int(512*im.size[1]/im.size[0]))
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in OB.values()]
bpy.ops.export_scene.gltf(filepath=f"{HERE}/flat.glb",use_selection=True,export_format="GLB",export_image_format="JPEG",export_jpeg_quality=80,export_yup=True,export_apply=False,export_animations=False,export_tangents=False)
print("GLB",os.path.getsize(f"{HERE}/flat.glb")//1024,"KB")
