"""Materials and furniture pieces: warm contemporary Indian. Lime plaster, walnut and cane, travertine, brass, linen; olive and terracotta.
Runs inside build.py (shares its names). A piece stands at a wall point `at` and looks towards `face` (N E S W on the plan); f = away from the wall, s = along it."""
import random as _r
from mathutils import noise as _n, Euler
SZ=json.load(open(f"{ENGINE}/tex/sizes.json"))
# ------------------------------------------------ materials
def tx(name,tex,rough=.5,tint=(1,1,1),metal=0.0,bump=0.0,sheen=0.0):
    """An image laid in metres on the two axes a face lies in, as the web page does it."""
    m,N,L,b=K.new_mat(name); g=N.new("ShaderNodeNewGeometry"); w,h=SZ[tex]; s=N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"],s.inputs[0])
    na=N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["True Normal"],na.inputs[0]); A=[K.math_node(N,L,"ABSOLUTE",o) for o in na.outputs]
    xz=K.math_node(N,L,"GREATER_THAN",A[0],K.math_node(N,L,"MAXIMUM",A[1],A[2])); zt=K.math_node(N,L,"GREATER_THAN",A[2],K.math_node(N,L,"MAXIMUM",A[0],A[1]))
    u=K.mix_f(N,L,xz,s.outputs[0],s.outputs[1]); v=K.mix_f(N,L,zt,s.outputs[2],s.outputs[1]); c=N.new("ShaderNodeCombineXYZ"); L.new(K.math_node(N,L,"DIVIDE",u,w),c.inputs[0]); L.new(K.math_node(N,L,"DIVIDE",v,h),c.inputs[1])
    im=N.new("ShaderNodeTexImage"); im.image=bpy.data.images.load(f"{ENGINE}/tex/{tex}.jpg",check_existing=True); L.new(c.outputs[0],im.inputs["Vector"]); col=im.outputs["Color"]
    if tint!=(1,1,1): col=K.mix_rgb(N,L,1.0,col,tint,"MULTIPLY")
    L.new(col,b.inputs["Base Color"]); K.inp(b,"Roughness",rough); K.inp(b,"Metallic",metal)
    if bump: K.bump_into(N,L,b,im.outputs["Color"],bump,.004)
    if sheen: K.inp(b,["Sheen Weight","Sheen"],sheen)
    return m
def pic(name):
    m,N,L,b=K.new_mat(name); t=N.new("ShaderNodeTexCoord"); s=N.new("ShaderNodeSeparateXYZ"); L.new(t.outputs["Generated"],s.inputs[0]); c=N.new("ShaderNodeCombineXYZ"); L.new(K.math_node(N,L,"ADD",s.outputs[0],s.outputs[1]),c.inputs[0]); L.new(s.outputs[2],c.inputs[1])
    im=N.new("ShaderNodeTexImage"); im.image=bpy.data.images.load(f"{ENGINE}/tex/{name}.jpg"); L.new(c.outputs[0],im.inputs["Vector"]); L.new(im.outputs["Color"],b.inputs["Base Color"]); K.inp(b,"Roughness",.75); return m
wv=lambda n,c:tx(n,"weave",.95,c,bump=.25,sheen=.3)
bo=lambda n,c:tx(n,"boucle",.98,c,bump=.6,sheen=.4)
M.update(walnut=tx("walnut","walnut",.42),oakl=tx("oakl","oakl",.5),flute=tx("flute","flute",.48),flutel=tx("flutel","flutel",.5),cane=tx("cane","cane",.7),trav=tx("trav","trav",.38),slab=tx("slab","slab",.14),
 terrazzo=tx("terrazzo","terrazzo",.3),floor=tx("floor","floor",.12),btile=tx("btile","btile",.24),zellige=tx("zellige","zellige",.1),wood=tx("wood","wood",.36),deck=tx("deck","deck",.65),rugc=tx("rugc","rugc",1.0,bump=.5),jute=tx("jute","jute",1.0,bump=.6),
 clay=tx("clay","lime",.92,(.60,.40,.29)),sage=tx("sage","lime",.92,(.43,.45,.34)),sand=tx("sand","lime",.92,(.80,.70,.57)),
 linen=wv("linen",(.86,.82,.74)),cream=bo("cream",(.86,.80,.70)),olive=wv("olive",(.17,.175,.085)),terra=wv("terra",(.46,.165,.085)),ochre=wv("ochre",(.55,.34,.12)),flax=wv("flax",(.60,.49,.355)),char=wv("char",(.09,.08,.07)),mush=bo("mush",(.52,.44,.35)),
 brass=PR("brass",(.62,.43,.20),.28,1.0),lacq=PR("lacq",(.155,.17,.095),.38),shell=PR("shell",(.80,.755,.67),.42),clayp=PR("clayp",(.46,.235,.14),.8),chalk=PR("chalk",(.74,.69,.60),.85),**{f"pic{i}":pic(f"pic{i}") for i in range(1,10)})
for f in list(FLOOR): FLOOR[f]={"bfloor":"terrazzo"}.get(FLOOR[f],FLOOR[f])
for o in scene.objects:            # the shell was built before the finishes were chosen
    if o.name.startswith("floor "): o.data.materials.clear(); o.data.materials.append(M[FLOOR.get(o.name[6:].split(".")[0],"floor")])
    elif o.name.startswith(("door ","frame")):
        for s in o.material_slots:
            if s.material and s.material.name in("oak","oakd"): s.material=M["walnut"]
SHELL.data.materials[1]=M["btile"]

# ------------------------------------------------ soft and turned shapes
_rng=_r.Random(5)
def at3(at,face,f,s,z=0): d=D[face]; return Vector((at[0]+d[0]*f-d[1]*s,-(at[1]+d[1]*f+d[0]*s),z))
def yaw_of(face): d=D[face]; return math.atan2(-d[0],-d[1])
def place_mesh(name,bm,mat,loc,rot=(0,0,0)):
    o=K._obj(name,bm,[M[mat] if isinstance(mat,str) else mat]); o.location=loc; o.rotation_euler=rot
    for p in o.data.polygons: p.use_smooth=True
    return o
def puff(name,at,face,f,s,z,size,mat,r=.05,crown=.02,tilt=0,turn=0,ears=0,cuts=9,wob=.004):
    """A cushion: size (across, deep, high), centre at (f, s, z) in the frame of face; tilt leans it back."""
    hx,hy,hz=[v/2 for v in size]; r=min(r,hx*.95,hy*.95,hz*.98); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2.0); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=cuts,use_grid_fill=True); sd=_rng.random()*90; upright=hy<min(hx,hz)
    for v in bm.verts:
        p=Vector((v.co.x*hx,v.co.y*hy,v.co.z*hz)); q=Vector([max(-(h-r),min(h-r,c)) for c,h in zip(p,(hx,hy,hz))]); d=p-q; w=q+(d.normalized()*r if d.length>1e-6 else d); x,y,zz=w.x/hx,w.y/hy,w.z/hz
        if upright: w.y+=(1 if w.y>0 else -1)*crown*(1-x*x)*(1-zz*zz); w.x*=1-ears*(1-zz*zz); w.z*=1-ears*(1-x*x)
        else: w.z+=(1 if w.z>0 else -.3)*crown*(1-x*x)*(1-y*y)
        v.co=w+Vector((_n.noise(w*7+Vector((sd,0,0))),_n.noise(w*7+Vector((0,sd,0))),_n.noise(w*7+Vector((0,0,sd)))))*wob
    return place_mesh(name,bm,mat,at3(at,face,f,s,z),Euler((tilt,0,yaw_of(face)+turn)))
def lathe(name,x,y,prof,mat,seg=40,scale=(1,1)):
    bm=bmesh.new(); rings=[[bm.verts.new((r*math.cos(2*math.pi*i/seg)*scale[0],r*math.sin(2*math.pi*i/seg)*scale[1],z)) for i in range(seg)] for r,z in prof]
    for a,b in zip(rings,rings[1:]):
        for i in range(seg): bm.faces.new((a[i],a[(i+1)%seg],b[(i+1)%seg],b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); o=place_mesh(name,bm,mat,(x,-y,0))
    m=o.modifiers.new("e","EDGE_SPLIT"); m.split_angle=math.radians(38); return o
def disc(name,x,y,r,z0,z1,mat,e=.012,scale=(1,1),seg=48): return lathe(name,x,y,[(r-e,z0),(r,z0+e*.7),(r,z1-e*.7),(r-e*.3,z1-e*.2),(r-e,z1)],mat,seg,scale)
def shell_arc(name,at,face,rad,th,deg,z0,z1,mat,dip=0,seg=26):
    """A curved back: an upright arc open to the front, its top dipping towards the arms."""
    bm=bmesh.new(); rows=[]
    for i in range(seg+1):
        t=2*i/seg-1; a=math.radians(-90+t*deg/2); top=z1-dip*abs(t)**2.2
        rows.append([bm.verts.new((rr*math.cos(a),rr*math.sin(a),zz)) for rr,zz in((rad,z0),(rad+th*.5,z0),(rad+th,z0+th*.4),(rad+th,top-th*.5),(rad+th*.75,top-th*.1),(rad+th*.5,top),(rad+th*.25,top-th*.1),(rad,top-th*.5))])
    for a,b in zip(rows,rows[1:]):
        for j in range(8): bm.faces.new((a[j],b[j],b[(j+1)%8],a[(j+1)%8]))
    bm.faces.new(rows[0]); bm.faces.new(list(reversed(rows[-1]))); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); return place_mesh(name,bm,mat,at3(at,face,0,0,0),(0,0,yaw_of(face)))
def cloth(name,at,face,f0,f1,hw,z,drop,mat,lift=0,seed=1,nu=46,nv=34):
    """A bed cover: flat on top, falling over the sides and the foot in soft folds."""
    bm=bmesh.new(); R_=.07; side=hw+drop; Lf=f1+drop; grid=[]
    def fall(a,edge):
        o=a-edge
        if o<=0: return a,0
        if o<R_*1.57: t=o/R_; return edge+R_*math.sin(t),R_*(1-math.cos(t))
        return edge+R_,R_+(o-R_*1.57)
    for j in range(nv+1):
        v=f0+(Lf-f0)*j/nv; row=[]
        for i in range(nu+1):
            u=-side+2*side*i/nu; a,du=fall(abs(u),hw); b,dv=fall(v,f1); d=max(du,dv); hang=min(1,d/.12)
            p=Vector((u*2.3,v*2.3,seed*7.1)); wr=_n.noise(p)*.016+_n.noise(p*2.7)*.007; fold=(math.sin((v if du>dv else u)*17+seed+2*_n.noise(p))*.016+.012)*hang
            row.append(bm.verts.new(((a+(fold if du>=dv else 0))*(1 if u>0 else -1),b+(fold if dv>du else 0),z+lift-d+wr*(1-hang))))
        grid.append(row)
    for a,b in zip(grid,grid[1:]):
        for i in range(nu): bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
    bm.normal_update()
    if bm.faces[:][nu*2+nu//2].normal.z<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    o=place_mesh(name,bm,mat,at3(at,face,0,0,0),(0,0,yaw_of(face))); m=o.modifiers.new("t","SOLIDIFY"); m.thickness=.014; m.offset=-1; return o
def drape(a0,a1,c,mat="flax",z0=.015,z1=2.66,per=.115,amp=.042,ax="x",inn=(0,-1)):
    """A gathered curtain from a0 to a1 along ax, at depth c. inn = plan direction into the room (the side people see)."""
    bm=bmesh.new(); n=int((a1-a0)/.0125); w=a1-a0
    def P_(i,z): t=a0+w*i/n; q=c+amp*(math.sin(2*math.pi*w*i/n/per)+.25*math.sin(2*math.pi*w*i/n/per*2.3+z))*(1 if z<z1 else .7); return (t,-q,z) if ax=="x" else (q,-t,z)
    rows=[[bm.verts.new(P_(i,z)) for i in range(n+1)] for z in(z0,(z0+z1)/2,z1)]
    for a,b in zip(rows,rows[1:]):
        for i in range(n): bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
    o=K._obj("curtain",bm,[SHEER if mat=="sheer" else M[mat]]); o["inn"]=list(inn)
    for p in o.data.polygons: p.use_smooth=True
    if mat!="sheer": m=o.modifiers.new("t","SOLIDIFY"); m.thickness=.004
    return o
def rod(a0,a1,c,z=2.68,ax="x"): B("cord",*((a0,c-.01,a1,c+.01) if ax=="x" else (c-.01,a0,c+.01,a1)),z,z+.02,"brass",bevel=0)

# ------------------------------------------------ pieces
def picture(at,face,w,h,zc,name,frame_="oakl",mount=0.0):
    LB("art_frame",at,face,.0,.032,-w/2,w/2,zc-h/2,zc+h/2,frame_,bevel=.002)
    if mount: LB("art",at,face,.030,.0335,-w/2+.018,w/2-.018,zc-h/2+.018,zc+h/2-.018,"chalk",bevel=0)
    i=.018+mount; LB("art",at,face,.031,.035,-w/2+i,w/2-i,zc-h/2+i,zc+h/2-i,name,bevel=0)
def sofa2(at,face,Lg,Dp,body,throws,seats=3):
    LB("sofa",at,face,.08,Dp-.06,-Lg/2+.06,Lg/2-.06,.05,.12,"walnut",bevel=.004); puff("sofa",at,face,Dp/2,0,.235,(Lg,Dp,.25),body,.06,.0,wob=.003); puff("sofa",at,face,.13,0,.50,(Lg-.06,.24,.56),body,.10,.0,tilt=.04)
    for s in(-1,1): puff("sofa",at,face,Dp/2,s*(Lg/2-.11),.41,(.22,Dp,.42),body,.10,.01)
    w=(Lg-.46)/seats
    for i in range(seats):
        s=-Lg/2+.23+w*(i+.5); puff("sofa",at,face,Dp/2+.12,s,.415,(w-.008,Dp-.27,.17),body,.055,.022); puff("cushion",at,face,.33,s,.665,(w-.03,.20,.44),body,.085,.03,tilt=.20)
    for s,sz,m,t in throws: puff("cushion",at,face,.50,s,.50+sz/2,(sz,.14,sz),m,.06,.045,tilt=.33,turn=t,ears=.07)
def tub(x,y,deg,mat,pil="terra"):
    """A round lounge chair, turned deg (0 faces plan south)."""
    a=math.radians(deg); D["_"]=(math.sin(a),math.cos(a)); at=(x,y); disc("chair",x,y,.25,.0,.07,"walnut"); lathe("chair",x,y,[(.27,.07),(.355,.12),(.37,.28),(.36,.33)],mat); shell_arc("chair",at,"_",.29,.11,235,.20,.74,mat,dip=.17)
    lathe("cushion",x,y,[(.24,.32),(.292,.34),(.30,.40),(.27,.45),(.15,.472),(.02,.476)],mat); puff("cushion",at,"_",-.15,0,.60,(.42,.13,.30),pil,.06,.04,tilt=.22,ears=.06)
def dchair(x,y,face,mat="olive"):
    for f in(-.17,.17):
        for s in(-.17,.17): K.tube("leg",at3((x,y),face,f*1.12,s*1.12,0),at3((x,y),face,f*.92,s*.92,.42),.014,M["walnut"],verts=12)
    lathe("seat",x,y,[(.20,.41),(.225,.43),(.23,.465),(.205,.492),(.10,.505),(.02,.507)],mat,32); shell_arc("back",(x,y),face,.205,.034,205,.57,.80,mat,dip=.10,seg=22)
    for s in(-1,1): K.tube("leg",at3((x,y),face,-.17,s*.13,.42),at3((x,y),face,-.185,s*.125,.60),.011,M["walnut"],verts=10)
def reading_lamp(room,x,y,z,mat="chalk",power=9,h=.20,r=.13):
    lathe("lamp_base",x,y,[(.05,z),(.075,z+.02),(.085,z+h*.42),(.05,z+h*.82),(.018,z+h),(.012,z+h+.05)],mat,32); K.cyl("lamp_shade",x,-y,r,z+h+.03,z+h+.23,glow(room,"shade"),r2=r*.82,bevel=.002); add_light(room,"POINT",(x,y,z+h+.30),power,size=.05)
def globe(room,x,y,z,r,power,cord=True,top=None):
    K.sphere("pend",x,-y,z,r,glow(room,"globe")); add_light(room,"POINT",(x,y,z-r-.03),power,size=.06)
    if cord: K.cyl("pend_cap",x,-y,.022,z+r-.008,z+r+.05,M["brass"],bevel=.002); K.cyl("cord",x,-y,.003,z+r+.05,top or H,M["black"],bevel=0)
def nightstand(room,at,face,s,lamp_):
    p=at3(at,face,.24,s); x,y=p.x,-p.y; lathe("nightstand",x,y,[(.185,.0),(.185,.03),(.205,.035),(.205,.44),(.185,.445)],"flute"); disc("nightstand",x,y,.215,.445,.468,"trav")
    if lamp_: reading_lamp(room,x,y,.468)
def bed2(room,at,face,W,L,cover,throw,pil,head="flax",kind="channel",lamps=True,f0=.10,standoff=.33):
    LB("bed",at,face,f0+.02,L-.04,-W/2+.05,W/2-.05,.0,.07,"black",bevel=0); puff("bed",at,face,(f0+L)/2,0,.20,(W+.06,L-f0,.26),head,.05,.0,wob=.002); puff("mattress",at,face,(f0+L)/2,0,.44,(W-.02,L-f0-.04,.24),"linen",.06,.01)
    if kind=="channel":
        n=round((W+.16)/.17); w=(W+.16)/n
        for i in range(n): puff("headboard",at,face,f0-.025,-(W+.16)/2+w*(i+.5),.70,(w+.004,.10,.94),head,.042,.012,cuts=6,wob=.001)
    if kind=="cane":
        LB("headboard",at,face,.03,f0-.015,-W/2-.10,W/2+.10,.12,1.18,"walnut",bevel=.012); [LB("headboard",at,face,f0-.02,f0-.008,a,b,.62,1.10,"cane",bevel=0) for a,b in((-W/2-.03,-.03),(.03,W/2+.03))]
    if kind=="wide":
        w=(W+1.25)/6
        for i in range(6):
            for q in range(2): puff("headboard",at,face,f0-.03,-(W+1.25)/2+w*(i+.5),.44+.42*q,(w-.006,.09,.414),head,.03,.012,cuts=6,wob=.001)
    cloth("duvet",at,face,.78,L-.02,W/2-.02,.585,.27,cover,seed=len(room)); puff("duvet",at,face,.82,0,.605,(W+.05,.30,.055),"linen",.026,.004); cloth("throw",at,face,L-.66,L,W/2,.585,.19,throw,lift=.018,seed=len(room),nv=22)
    for s in(-1,1): puff("pillow",at,face,f0+.20,s*W*.245,.72,(W*.44,.17,.44),"linen",.075,.03,tilt=.42,ears=.05); puff("pillow",at,face,f0+.36,s*W*.235,.70,(W*.40,.15,.40),pil[0],.07,.03,tilt=.52,ears=.06)
    puff("pillow",at,face,f0+.50,0,.66,(.52,.12,.27),pil[1],.055,.03,tilt=.55,ears=.06)
    for s in(-1,1): nightstand(room,at,face,s*(W/2+standoff),lamps)
def tv2(at,face,Lg,w):
    LB("console",at,face,.0,.36,-Lg/2,Lg/2,.20,.46,"walnut",bevel=.005); LB("console",at,face,.0,.37,-Lg/2-.005,Lg/2+.005,.46,.485,"trav",bevel=.004); n=max(2,round(Lg/.6))
    for i in range(n): a=-Lg/2+Lg*i/n; LB("console",at,face,.36,.366,a+.012,a+Lg/n-.012,.215,.445,"cane" if i in(0,n-1) else "flute",bevel=0)
    LB("tv",at,face,.05,.085,-w/2,w/2,.80,.80+w*.5625,"tv")
def books(x,y,z,ms,w=.24,d=.17):
    for i,m in enumerate(ms): o=B("book",x-w/2+.006*i,y-d/2,x+w/2-.012*i,y+d/2,z+.028*i,z+.028*i+.026,m,bevel=.002); o.rotation_euler.z=.12*i
def vase(x,y,z,h,mat,kind=0):
    p=[[(.30,0),(.42,.10),(.50,.38),(.36,.70),(.16,.86),(.20,1)],[(.28,0),(.34,.06),(.34,.60),(.14,.80),(.13,.94),(.18,1)],[(.34,0),(.50,.25),(.52,.5),(.40,.80),(.36,1)]][kind]; lathe("vase",x,y,[(r*h*.62,z+q*h) for r,q in p],mat,36)
def stems(x,y,z,n,h,mat="ochre",spread=.16):
    for i in range(n):
        a=6.28*i/n+_rng.random(); q=(x+math.cos(a)*spread*_rng.uniform(.3,1),y+math.sin(a)*spread*_rng.uniform(.3,1)); t=z+h*_rng.uniform(.72,1)
        K.tube("stem",(x,-y,z),(q[0],-q[1],t),.0022,M["flax"],verts=5); puff("stem",q,"S",0,0,t+.05,(.022,.022,.13),mat,.010,0,cuts=2,wob=.002)
def bigplant(m,x,y,h,z=0): plant(m,x,y,h,z)
def soffit(room,r,band=.42,dz=.20,w=9,sides="NESW"):
    """A dropped border with light hidden on its shelf, washing the ceiling."""
    SOFFIT.setdefault(room,[]).append(r); x0,y0,x1,y1=r; z0,z1=H-dz,H-dz+.06; b=band; n0=y0+(b if "N" in sides else 0); s1=y1-(b if "S" in sides else 0)
    S={"N":(x0,y0,x1,y0+b),"S":(x0,y1-b,x1,y1),"W":(x0,n0,x0+b,s1),"E":(x1-b,n0,x1,s1)}; E_={"N":(0,b/2-.07),"S":(0,-b/2+.07),"W":(b/2-.07,0),"E":(-b/2+.07,0)}
    for k in sides:
        q=S[k]; B("soffit",*q,z0,z1,"ceil",bevel=0,coll=CEIL); ax=k in"NS"; Lg=q[2]-q[0]-2*b if ax else q[3]-q[1]; cx,cy=(q[0]+q[2])/2+E_[k][0],(q[1]+q[3])/2+E_[k][1]
        up(B("covestrip",*((cx-Lg/2,cy-.012,cx+Lg/2,cy+.012) if ax else (cx-.012,cy-Lg/2,cx+.012,cy+Lg/2)),z1,z1+.012,glow(room,"cove"),bevel=0))
        o=K.light(f"{room} cove","AREA",(cx,-cy,z1+.02),w*Lg,color=WARM,size=Lg if ax else .03,size_y=.03 if ax else Lg,rot=(math.pi,0,0)); o.visible_camera=False; LIGHTS[room].append((o.data,w*Lg))
SOFFIT={}          # room: rects under a lowered border; its spots sit 20 cm down
GS.update(globe=3.4,cove=5.0,halo=5.0)


def bath(room,at,face,sh,shf,wcat,wcf,acc):
    B("wallpanel",*acc,0,H,"zellige",bevel=0); wc(wcat,wcf); w=.64
    LB("vanity",at,face,0,.45,-w/2,w/2,.40,.78,"flute",bevel=.003); LB("top",at,face,0,.47,-w/2-.005,w/2+.005,.78,.82,"slab"); p=at3(at,face,.255,0); lathe("basin",p.x,-p.y,[(.10,.82),(.17,.84),(.195,.93),(.187,.935),(.16,.855),(.04,.835)],"chalk",40)
    LB("tap",at,face,.035,.055,-.01,.01,.82,1.10,"brass"); LB("tap",at,face,.035,.17,-.01,.01,1.085,1.105,"brass"); LB("mirror_light",at,face,.0,.012,-w/2+.03,w/2-.03,1.13,1.97,glow(room,"halo"),bevel=0); LB("mirror",at,face,.012,.03,-w/2+.055,w/2-.055,1.155,1.945,"mirror"); q=at3(at,face,.20,0); add_light(room,"POINT",(q.x,-q.y,1.6),9,size=.12).visible_glossy=False
    for z0,z1,f0,f1,s0,s1 in((1.0,2.16,.0,.02,-.011,.011),(2.14,2.16,.0,.34,-.011,.011),(1.02,1.07,0,.05,-.10,.10)): LB("shower",sh,shf,f0,f1,s0,s1,z0,z1,"brass")
    q=at3(sh,shf,.34,0); K.cyl("shower",q.x,q.y,.13,2.115,2.132,M["brass"],bevel=.003)
