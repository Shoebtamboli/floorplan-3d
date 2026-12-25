"""A flat in Blender, from <project>/plan.json. Plan metres: x right, y down.
FLAT=<project folder> blender -b --factory-startup -P build.py -- [room ...|all|top] [--state on|off|both] [--res 960x540] [--samples 48] [--blend 1]"""
import json,math,os,sys,time
import bpy,bmesh
from mathutils import Vector
ENGINE=os.path.dirname(os.path.abspath(__file__)); HERE=os.path.abspath(os.environ["FLAT"])
sys.path.insert(0,ENGINE)
import bkit as K
argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
OPT={"state":"both","res":"960x540","samples":"48"}; SHOTS=[]; it=iter(argv)
for a in it:
    if a=="--blend": OPT["blend"]=True
    elif a.startswith("--"): OPT[a[2:]]=next(it)
    else: SHOTS.append(a)
scene=K.setup(OPT); scene.render.use_persistent_data=True; C_=scene.cycles; C_.denoising_use_gpu=True; C_.max_bounces=6; C_.diffuse_bounces=3; C_.glossy_bounces=3; C_.adaptive_threshold=.04; C_.sample_clamp_indirect=4; PLAN=json.load(open(f"{HERE}/plan.json")); H=PLAN["height"]
_all=[q for r in PLAN["rooms"].values() for q in r["rects"]]; OX,OY=PLAN.get("origin") or (min(q[0] for q in _all),min(q[1] for q in _all))
SH=lambda r:(r[0]-OX,r[1]-OY,r[2]-OX,r[3]-OY)
ROOMS={n:[SH(q) for q in r["rects"]] for n,r in PLAN["rooms"].items()}; TYPE={n:r["type"] for n,r in PLAN["rooms"].items()}      # living dining kitchen bedroom master study pooja toilet passage lobby utility balcony store
OPEN=[(o["kind"],o["name"],SH(o["rect"])) for o in PLAN["openings"]]; OPT_={o["name"]:o for o in PLAN["openings"]}      # kinds: door open slider window vent
OUT=("balcony","utility"); is_out=lambda n:TYPE.get(n) in OUT; near=lambda x,y:min(((max(r[0]-x,0,x-r[2])**2+max(r[1]-y,0,y-r[3])**2)**.5,n) for n,rs in ROOMS.items() for r in rs)
def sides(r):
    """The two sides of an opening: [(room or None, plan direction pointing into it)]"""
    ax=r[2]-r[0]>r[3]-r[1]; cx,cy=(r[0]+r[2])/2,(r[1]+r[3])/2; t=((r[3]-r[1]) if ax else (r[2]-r[0]))/2+.12; q=[]
    for s in(-1,1): d=(0,s) if ax else (s,0); a,n=near(cx+d[0]*t,cy+d[1]*t); q.append((n if a<.01 else None,d))
    return q
X0,Y0,X1,Y1=[f(SH(q)[i] for q in _all) for i,f in enumerate((min,min,max,max))]; CX,CY=(X0+X1)/2,(Y0+Y1)/2
CEIL=bpy.data.collections.new("CEILING"); scene.collection.children.link(CEIL)

# ------------------------------------------------ materials
def tile(name,w,h,c1,c2,grout,rough,offset=0.0,vertical=False,vein=0.0):
    m,N,L,b=K.new_mat(name); g=N.new("ShaderNodeNewGeometry"); v=g.outputs["Position"]
    if vertical:   # run along the wall, whichever way it faces
        s=N.new("ShaderNodeSeparateXYZ"); L.new(v,s.inputs[0]); c=N.new("ShaderNodeCombineXYZ")
        L.new(K.math_node(N,L,"ADD",s.outputs[0],s.outputs[1]),c.inputs[0]); L.new(s.outputs[2],c.inputs[1]); u=c.outputs[0]
    else: u=v
    br=N.new("ShaderNodeTexBrick"); br.offset=offset; L.new(u,br.inputs["Vector"])
    for k,val in (("Scale",1.0),("Brick Width",w),("Row Height",h),("Mortar Size",.0015),("Color1",(*c1,1)),("Color2",(*c2,1)),("Mortar",(*grout,1))): br.inputs[k].default_value=val
    col=br.outputs["Color"]
    if vein: col=K.mix_rgb(N,L,1.0,col,K.ramp(N,L,K.noise_tex(N,L,v,1.7,7,.62),[(.3,(1-vein,)*3),(.7,(1,1,1))]),"MULTIPLY")
    L.new(col,b.inputs["Base Color"]); K.inp(b,"Roughness",rough); return m
PR,FB=K.principled,K.fabric
M=dict(
 paint=PR("paint",(.82,.775,.695),.85), ceil=PR("ceil",(.86,.85,.83),.8), ext=PR("ext",(.60,.57,.54),.85),
 floor=tile("floor",.8,.8,(.66,.59,.49),(.63,.56,.465),(.42,.37,.31),.13,vein=.12),
 bfloor=tile("bfloor",.3,.3,(.25,.255,.26),(.28,.285,.29),(.16,.16,.16),.4),
 bwall=tile("bwall",.6,.3,(.60,.61,.60),(.56,.57,.565),(.38,.39,.39),.2,vertical=True,vein=.18),
 kwall=tile("kwall",.2,.075,(.62,.55,.46),(.56,.49,.41),(.4,.36,.31),.3,offset=.5,vertical=True),
 deck=K.boards(K.textured("deck","wood_floor_deck",1.8,value=.8),.195,1.2),
 wood=K.boards(K.textured("wood","oak_veneer_01",1.83,value=.80,sat=.72,rough=(.6,.05)),.14,1.4),
 oak=K.textured("oak","oak_veneer_01",1.83,value=.80,sat=.72), oakd=K.textured("oakd","oak_veneer_01",1.83,value=.40,sat=.75),
 granite=K.textured("granite","marble_01",1.2,value=.16,sat=.4,rough=(.4,.05)), marble=K.textured("marble","marble_01",1.5),
 white=PR("white",(.82,.81,.79),.3), upvc=PR("upvc",(.85,.85,.85),.35), black=PR("black",(.02,.02,.022),.4),
 steel=PR("steel",(.6,.6,.6),.25,1.0), ceramic=PR("ceramic",(.88,.88,.87),.08), mirror=PR("mirror",(.9,.9,.9),.02,1.0),
 tv=PR("tv",(.006,.006,.008),.08), glass=K.glass("glass"), frost=PR("frost",(.55,.62,.66),.5),
 rail=K.glass("rail",(.80,.93,.90)), linen=FB("linen",(.80,.77,.72)), sofa=FB("sofa",(.23,.225,.22)), blue=FB("blue",(.055,.11,.21)),
 taupe=FB("taupe",(.36,.31,.26)), brown=FB("brown",(.10,.06,.04)), mustard=FB("mustard",(.55,.32,.06)), burg=FB("burg",(.22,.035,.045)),
 grey=FB("grey",(.42,.40,.37)), rug=FB("rug",(.20,.19,.18),nmap="curly_teddy_natural",bump=1.0), cream=FB("cream",(.72,.66,.56)),
 art=PR("art",(.45,.16,.07),.6), art2=PR("art2",(.08,.17,.24),.6), art3=PR("art3",(.72,.55,.28),.6))
FLOOR={n:PLAN["rooms"][n].get("floor") or {"master":"wood","balcony":"deck","utility":"bfloor","toilet":"bfloor"}.get(t,"floor") for n,t in TYPE.items()}

# ------------------------------------------------ the shell: one mesh, cut on every plan line
RAIL=[SH(r) for r in PLAN.get("rails",[])]
def zspan(k,n): a,b={"open":(0,2.35),"door":(0,2.12),"vent":(1.65,2.25),"window":(.45,2.35),"slider":(0,2.35)}[k]; o=OPT_[n]; return o.get("sill",a),o.get("head",b)
HOLES=[(r,*zspan(k,n)) for k,n,r in OPEN]+[(r,0,9) for r in RAIL]
allr=[(n,r) for n,rs in ROOMS.items() for r in rs]; W=.15
cuts=lambda i:sorted({round(v,4) for _,r in allr for v in (r[i]-W,r[i],r[i+2],r[i+2]+W)}|{round(h[0][j],4) for h in HOLES for j in (i,i+2)})
xs,ys=cuts(0),cuts(1); zs=sorted({0,H}|{z for h in HOLES for z in h[1:] if z<H})
inside=lambda r,x,y,g=0:r[0]-g<x<r[2]+g and r[1]-g<y<r[3]+g
def cell(i,j,k):
    """None = outside, str = room, '#' = solid, '=' = opening"""
    if not(0<=i<len(xs)-1 and 0<=j<len(ys)-1): return None
    x,y=(xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2
    if not 0<=k<len(zs)-1: return "zz"
    z=(zs[k]+zs[k+1])/2
    for n,r in allr:
        if inside(r,x,y): return n
    for r,a,b in HOLES:
        if inside(r,x,y): return "=" if a<z<b else "#"
    return "#" if any(inside(r,x,y,W) for _,r in allr) else None
MATS=["paint","bwall","ext","upvc"]; bm=bmesh.new(); C={(i,j,k):cell(i,j,k) for i in range(-1,len(xs)) for j in range(-1,len(ys)) for k in range(-1,len(zs))}
def mat_of(c): return 2 if c is None or is_out(c) else 1 if TYPE.get(c)=="toilet" else 3 if c=="=" else 0
for (i,j,k),c in C.items():
    if c!="#": continue
    x0,x1,y0,y1,z0,z1=xs[i],xs[i+1],-ys[j+1],-ys[j],zs[k],zs[k+1]
    for d,q in (((1,0,0),[(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)]),((-1,0,0),[(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)]),
                ((0,-1,0),[(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)]),((0,1,0),[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)]),
                ((0,0,1),[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]),((0,0,-1),[(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)])):
        n=C.get((i+d[0],j+d[1],k+d[2]))
        if n=="#": continue
        f=bm.faces.new([bm.verts.new(p) for p in q]); f.material_index=0 if n=="zz" else mat_of(n)
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); K.STAGE[0]="shell"
SHELL=K._obj("walls",bm,[M[m] for m in MATS])
def B(name,x0,y0,x1,y1,z0,z1,mat,**kw): return K.box(name,x0,x1,-y1,-y0,z0,z1,M[mat] if isinstance(mat,str) else mat,**kw)
for n,rs in ROOMS.items():
    for r in rs: B("floor "+n,r[0]-.075,r[1]-.075,r[2]+.075,r[3]+.075,-.22 if is_out(n) else -.2,-.02 if is_out(n) else 0,FLOOR.get(n,"floor"),bevel=0)
    for r in rs: B("ceil "+n,r[0]-.149,r[1]-.149,r[2]+.149,r[3]+.149,H,H+.15,"ceil",bevel=0,coll=CEIL)

# ------------------------------------------------ joinery: frames, glass, leaves, rails
K.STAGE[0]="joinery"
def frame(r,z0,z1,mat,t,glass=None,mull=0,leafs=True):
    alongx=r[2]-r[0]>r[3]-r[1]; a0,a1=(r[0],r[2]) if alongx else (r[1],r[3]); c=((r[1]+r[3]) if alongx else (r[0]+r[2]))/2; d=.035 if glass else .085
    def bar(p,q,za,zb,mt,dd=d): B("frame",*((p,c-dd,q,c+dd) if alongx else (c-dd,p,c+dd,q)),za,zb,mt,bevel=.003 if mt!=glass else 0)
    bar(a0,a0+t,z0,z1,mat); bar(a1-t,a1,z0,z1,mat); bar(a0,a1,z1-t,z1,mat)
    if glass:
        bar(a0,a1,z0,z0+(t if z0>0 else .02),mat)
        for i in range(1,mull+1): m=a0+(a1-a0)*i/(mull+1); bar(m-t/2,m+t/2,z0,z1,mat)
        return a0,a1,c,alongx,bar
for k,n,r in OPEN:
    z0,z1=zspan(k,n)
    if k=="door": frame(r,z0,z1,"oakd",.035)
    if k in("slider","window","vent"):
        door=k=="slider"; g="frost" if k=="vent" else "glass"; a0,a1,c,ax,bar=frame(r,z0,z1,"upvc",.05,g,1 if k=="window" else 0)
        if door:   # sliding panels parked at both ends: the way through stays open
            w=(a1-a0)*.27
            for p,q in ((a0+.05,a0+w),(a1-w,a1-.05))[:1 if OPT_[n].get("park")=="one" else 2]:   # "park": "one" stacks both leaves at one end
                bar(p,p+.05,.02,z1-.05,"upvc",.02); bar(q-.05,q,.02,z1-.05,"upvc",.02); bar(p,q,.02,.09,"upvc",.02); bar(p,q,z1-.12,z1-.05,"upvc",.02); bar(p+.05,q-.05,.09,z1-.12,"glass",.004)
        else: bar(a0+.05,a1-.05,z0+.05,z1-.05,g,.004)
def open_leaf(o,r):
    """Where the leaf rests when open: square to its wall, hinged at the end nearest a side wall, inside the more private room."""
    ax=r[2]-r[0]>r[3]-r[1]; sd=sides(r); rank=dict(passage=0,lobby=1,living=1,dining=1,kitchen=2,master=3,bedroom=3,study=3,pooja=3,store=3,utility=4,balcony=4,toilet=5)
    room,d=next((q for q in sd if q[0]==o["into"]),None) if "into" in o else max((q for q in sd if q[0]),key=lambda q:rank[TYPE[q[0]]])
    q=next(t for t in ROOMS[room] if t[0]-.01<=(r[0]+r[2])/2+d[0]*.2<=t[2]+.01 and t[1]-.01<=(r[1]+r[3])/2+d[1]*.2<=t[3]+.01); i=0 if ax else 1; lo,hi=r[i]-q[i],q[i+2]-r[i+2]
    w=r[i+2]-r[i]-.05; j=1-i; f=r[j+2] if d[j]>0 else r[j]-w
    def rest(end): h=r[i]+.01 if end=="low" else r[i+2]-.05; b=[0,0,0,0]; b[i],b[i+2],b[j],b[j+2]=h,h+.04,f,f+w; return tuple(b)
    blocks=lambda b:any(q!=r and k in("door","open","slider") and q[0]-.25<b[2] and b[0]<q[2]+.25 and q[1]-.25<b[3] and b[1]<q[3]+.25 for k,_,q in OPEN)      # never rest across another way through
    return rest(o.get("hinge") or min(("low","high"),key=lambda e:(blocks(rest(e)),lo if e=="low" else hi)))
LEAF={n:SH(OPT_[n]["leaf"]) if "leaf" in OPT_[n] else open_leaf(OPT_[n],r) for k,n,r in OPEN if k=="door"}
for n,r in LEAF.items():
    B("door "+n,*r,.01,2.08,"oak",bevel=.003); ax=r[2]-r[0]>.1; o=next(z[2] for z in OPEN if z[1]==n); i=0 if ax else 1; far=r[i+2]-.07 if abs(r[i+2]-(o[i]+o[i+2])/2)>abs(r[i]-(o[i]+o[i+2])/2) else r[i]+.07
    hx,hy=(far,(r[1]+r[3])/2) if ax else ((r[0]+r[2])/2,far)
    B("door "+n,hx-(.055 if ax else .05),hy-(.05 if ax else .055),hx+(.055 if ax else .05),hy+(.05 if ax else .055),.99,1.01,"steel",bevel=.004)
for r in RAIL:
    ax=r[2]-r[0]>r[3]-r[1]; c=(r[1]+r[3])/2 if ax else (r[0]+r[2])/2
    B("curb",*r,-.2,.10,"ext",bevel=0)
    B("rail",*((r[0],c-.006,r[2],c+.006) if ax else (c-.006,r[1],c+.006,r[3])),.10,1.05,"rail",bevel=0)
    B("handrail",*((r[0],c-.025,r[2],c+.025) if ax else (c-.025,r[1],c+.025,r[3])),1.05,1.09,"steel",bevel=.004)

# ------------------------------------------------ furniture, in the frame of whatever it faces
D={"E":(1,0),"W":(-1,0),"S":(0,1),"N":(0,-1)}; YAW={"S":0,"E":90,"N":180,"W":-90}
def LB(name,at,face,f0,f1,s0,s1,z0,z1,mat,**kw):
    d=D[face]; pts=[(at[0]+d[0]*f-d[1]*s,at[1]+d[1]*f+d[0]*s) for f in(f0,f1) for s in(s0,s1)]
    return B(name,min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts),z0,z1,mat,**kw)
soft=lambda b:dict(bevel=b,seg=5)
OPENERS=[]
def part(o,k): o["part"]=k; return o
def wardrobe(at,face,Lg,Dp,n,h=2.4,room="",slide=False,mat="oak",pull="steel"):
    for a,b in((-Lg/2,-Lg/2+.02),(Lg/2-.02,Lg/2)): LB("wardrobe",at,face,0,Dp-.024,a,b,.06,h,mat,bevel=0)
    LB("wardrobe",at,face,0,Dp-.024,-Lg/2+.02,Lg/2-.02,h-.02,h,"oak",bevel=0); LB("plinth",at,face,0,Dp-.04,-Lg/2,Lg/2,0,.06,"black",bevel=0)
    LB("inside",at,face,.005,.015,-Lg/2+.02,Lg/2-.02,.06,h-.02,"linen",bevel=0); LB("inside",at,face,.015,Dp-.10,-Lg/2+.02,Lg/2-.02,.06,.08,"oak",bevel=0)
    cols=["blue","cream","burg","grey","mustard","taupe","linen","brown"]; w=Lg/n
    for i in range(n):
        a=-Lg/2+w*i; b=a+w
        if i: LB("inside",at,face,.015,Dp-.10,a-.009,a+.009,.08,h-.02,"oak",bevel=0)
        LB("inside",at,face,.015,Dp-.10,a+.01,b-.01,1.95,1.97,"oak",bevel=0); LB("inside",at,face,.10,Dp-.16,a+.08,b-.10,1.97,2.16,cols[(i+3)%8],**soft(.03))
        if i%3==2: [(LB("inside",at,face,.015,Dp-.10,a+.01,b-.01,z,z+.018,"oak",bevel=0),LB("inside",at,face,.10,Dp-.18,a+.07,b-.09,z+.018,z+.17,cols[(i+q)%8],**soft(.025))) for q,z in enumerate((.45,.82,1.19,1.56))]
        else:
            LB("inside",at,face,Dp*.42,Dp*.42+.025,a+.01,b-.01,1.84,1.865,"steel",bevel=0)
            for q in range(int((w-.16)/.075)): c=a+.08+q*.075; LB("inside",at,face,Dp*.42-.19,Dp*.42+.17,c,c+.045,.80+.13*((q*5+i)%3),1.80,cols[(q*3+i)%8],**soft(.015))
        k=f"{room} wardrobe {i+1}"; f1=Dp+(.022 if slide and i%2 else 0); left=i%2==0
        part(LB("leaf",at,face,f1-.022,f1,a+.0015,b-.0015,.07,h-.005,mat,bevel=0),k); c=(b-.035) if left else (a+.035); part(LB("pull",at,face,f1,f1+.025,c-.006,c+.006,.95,1.35,pull),k)
        d=D[face]; hs=a if left else b; hinge=[at[0]+d[0]*(f1-.011)-d[1]*hs,at[1]+d[1]*(f1-.011)+d[0]*hs]
        OPENERS.append(dict(id=k,room=room,kind="slide" if slide else "hinge",hinge=hinge,out=list(d),along=[-d[1]*(1 if left else -1),d[0]*(1 if left else -1)],w=w))
def wc(at,face):
    LB("wc",at,face,.0,.17,-.18,.18,.40,.80,"ceramic",**soft(.03)); LB("wc",at,face,.05,.60,-.18,.18,.12,.40,"ceramic",**soft(.08)); LB("wc",at,face,.15,.62,-.185,.185,.40,.435,"ceramic",**soft(.015)); LB("flush",at,face,.17,.176,-.05,.05,.72,.77,"steel")
def plant(m,x,y,h,z=0): K.place(m,x,-y,z=z,yaw=(x*37+y*53)%360,height=h)
SHEER=K.paper("sheer",(.78,.74,.67),translucent=.45)

# ------------------------------------------------ one circuit per room: LIGHTS[room] = [(light data, watts)], GLOW[room] = [(node input, strength)]
LIGHTS={n:[] for n in ROOMS}; GLOW={n:[] for n in ROOMS}; _g={}; WARM=(1.0,.84,.66)
GS={"disc":14.0,"shade":2.6,"strip":9.0}
def glow(room,kind):
    if (room,kind) not in _g:
        m=PR(f"glow {kind} {room}",(.85,.80,.72),.6,emission=WARM,estr=GS[kind]); _g[room,kind]=m
        GLOW[room].append((m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"],GS[kind]))
    return _g[room,kind]
def add_light(room,kind,p,w,size=.1,spot=None,coll=None):
    o=K.light(f"{room} {kind}",kind,(p[0],-p[1],p[2]),w,color=WARM,size=size,spot=spot); o.visible_camera=False; LIGHTS[room].append((o.data,w)); return o
def up(o): scene.collection.objects.unlink(o); CEIL.objects.link(o)
def downlights(room,pts,w=26):
    for x,y in pts:
        q=H-.20 if any(r[0]<=x<=r[2] and r[1]<=y<=r[3] for r in SOFFIT.get(room,())) else H
        up(K.cyl("trim",x,-y,.050,q-.010,q+.001,M["white"],bevel=.002)); up(K.cyl("disc",x,-y,.036,q-.012,q-.009,glow(room,"disc"),bevel=0))
        add_light(room,"SPOT",(x,y,q-.03),w,size=.05,spot=(125,.85))

SPOTS={}; FOCUS={}
for f in("pieces","furnish"): exec(compile(open(f"{ENGINE}/{f}.py").read(),f+".py","exec"))
K.STAGE[0]="furniture"
if os.path.exists(f"{HERE}/interior.py"): exec(compile(open(f"{HERE}/interior.py").read(),"interior.py","exec"))      # your own layout; furnish(room) is there to call
else: [furnish(n) for n in ROOMS]
report()

# ------------------------------------------------ ceiling lights
K.STAGE[0]="lights"
for n in ROOMS: downlights(n,*(SPOTS.get(n) or auto_spots(n)))
for n,rs in ROOMS.items():      # always on: a faint blue fill so a dark room still reads
    for r in rs:
        w,h=r[2]-r[0],r[3]-r[1]; o=K.light("night "+n,"AREA",((r[0]+r[2])/2,-(r[1]+r[3])/2,H-.24),.75*w*h,color=(.36,.52,1.0),size=w*.6,size_y=h*.6); o.visible_camera=False; o.visible_glossy=False
def switch(room,v,frame=None):
    """Set a room's circuit to v (0..1), keyed when a frame is given."""
    for d,w in LIGHTS[room]:
        d.energy=w*v
        if frame is not None: d.keyframe_insert("energy",frame=frame)
    for s,w in GLOW[room]:
        s.default_value=w*v
        if frame is not None: s.keyframe_insert("default_value",frame=frame)

# ------------------------------------------------ dusk: a graded sky and a lit skyline
wd=bpy.data.worlds.new("dusk"); scene.world=wd; wd.use_nodes=True; N,L=wd.node_tree.nodes,wd.node_tree.links; bg=next(n for n in N if n.type=="BACKGROUND")
tc=N.new("ShaderNodeTexCoord"); sp=N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"],sp.inputs[0])
L.new(K.ramp(N,L,sp.outputs[2],[(0,(.62,.30,.20)),(.06,(.50,.29,.30)),(.22,(.15,.19,.36)),(1,(.03,.06,.17))]),bg.inputs["Color"]); bg.inputs["Strength"].default_value=.38; SKY=bg.inputs["Strength"]
import random; rnd=random.Random(4)
cm,CN,CL,cb=K.new_mat("city"); g=CN.new("ShaderNodeNewGeometry"); s=CN.new("ShaderNodeSeparateXYZ"); CL.new(g.outputs["Position"],s.inputs[0]); cc=CN.new("ShaderNodeCombineXYZ"); CL.new(K.math_node(CN,CL,"ADD",s.outputs[0],s.outputs[1]),cc.inputs[0]); CL.new(s.outputs[2],cc.inputs[1])
sc=CN.new("ShaderNodeVectorMath"); sc.operation="MULTIPLY"; sc.inputs[1].default_value=(.62,.40,1); CL.new(cc.outputs[0],sc.inputs[0]); fl=CN.new("ShaderNodeVectorMath"); fl.operation="FLOOR"; CL.new(sc.outputs[0],fl.inputs[0]); wn=CN.new("ShaderNodeTexWhiteNoise"); CL.new(fl.outputs[0],wn.inputs["Vector"])
fr=CN.new("ShaderNodeVectorMath"); fr.operation="FRACTION"; CL.new(sc.outputs[0],fr.inputs[0]); fs=CN.new("ShaderNodeSeparateXYZ"); CL.new(fr.outputs[0],fs.inputs[0]); lt=lambda a,b:K.math_node(CN,CL,"GREATER_THAN",a,b)
e=lt(wn.outputs["Value"],.86)
for q in(fs.outputs[0],fs.outputs[1]): e=K.math_node(CN,CL,"MULTIPLY",e,lt(q,.45))
K.inp(cb,"Base Color",(.06,.06,.08,1)); K.inp(cb,"Emission Color",(1,.68,.36,1)); CL.new(K.math_node(CN,CL,"MULTIPLY",e,1.1),cb.inputs["Emission Strength"])
CITY=[]
for i in range(64):
    x=rnd.uniform(-260,280)+CX-6.065; y=rnd.uniform(120,430)+CY-2.45; h=rnd.uniform(-16,4)+(rnd.random()<.25)*rnd.uniform(4,20); w=rnd.uniform(12,26); CITY.append(B("city",x,y,x+w,y+rnd.uniform(10,18),-30,h,cm,bevel=0))
gm=PR("trees",(.018,.03,.016),1); CITY.append(B("ground",-500,-300,500,600,-31,-30,gm,bevel=0))
tb=bmesh.new(); bmesh.ops.create_icosphere(tb,subdivisions=1,radius=1); tv_=[v.co.copy() for v in tb.verts]; tf=[[v.index for v in f.verts] for f in tb.faces]; tb.free(); V_=[];F_=[]
for i in range(620):                # the green canopy between the buildings
    y=14+230*rnd.random()**1.5; x=rnd.uniform(-1,1)*(45+y*.95)+6+CX-6.065; y+=CY-2.45; r=rnd.uniform(2.6,5.2); n0=len(V_); z=-30+r*rnd.uniform(.8,1.5); V_+=[(x+c.x*r*rnd.uniform(.8,1.15),-y+c.y*r*rnd.uniform(.8,1.15),z+c.z*r*rnd.uniform(.7,1.0)) for c in tv_]; F_+=[[n0+k for k in f] for f in tf]
me_=bpy.data.meshes.new("canopy"); me_.from_pydata(V_,[],F_); me_.materials.append(gm); co=bpy.data.objects.new("ground",me_); scene.collection.objects.link(co); K.PARTS.append((co,"misc")); CITY.append(co)
for p in me_.polygons: p.use_smooth=True

# ------------------------------------------------ views: eye (plan x, y, z), look-at, lens
SJ=f"{HERE}/scene.json"; VIEW={"top":((CX,CY+5.1,27*max(1,(Y1-Y0)/11,(X1-X0)/16)),(CX,CY,0),40)}
if os.path.exists(SJ): VIEW.update({n:((v[0],v[1],1.5),(v[2],v[3],.95),17) for n,v in json.load(open(SJ))["start"].items()})      # the same spots you land on in the page
VIEW.update(globals().get("VIEWS",{}))
def look(o,p,t,lens):
    o.data.lens=lens; o.location=(p[0],-p[1],p[2]); o.rotation_euler=(Vector((t[0],-t[1],t[2]))-o.location).to_track_quat("-Z","Y").to_euler()
CAM=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); scene.collection.objects.link(CAM); CAM.data.clip_start=.03; CAM.data.clip_end=1000; scene.camera=CAM
def ceiling(on): CEIL.hide_render=not on
if __name__=="__main__":
    DIR=OPT.get("out",f"{HERE}/stills"); os.makedirs(DIR,exist_ok=True)
    if OPT.get("blend"): bpy.ops.wm.save_as_mainfile(filepath=f"{HERE}/flat.blend")
    for sh in (list(VIEW) if SHOTS==["all"] else SHOTS):
        look(CAM,*VIEW[sh]); ceiling(sh!="top")
        for st in ("on","off") if OPT["state"]=="both" else (OPT["state"],):
            for n in ROOMS: switch(n,1.0 if st=="on" else 0.0)
            scene.view_settings.exposure=float(OPT.get("exposure",.55)); scene.render.filepath=f"{DIR}/{sh}_{st}.png"; t=time.time(); bpy.ops.render.render(write_still=True); print(f"SHOT {sh} {st} {time.time()-t:.1f}s",flush=True)
