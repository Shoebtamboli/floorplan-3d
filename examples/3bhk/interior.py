"""The worked example: every position chosen by hand for one 3 BHK. Runs inside build.py after pieces.py and furnish.py."""
K.STAGE[0]="furniture"
# ================================================ lobby: a walnut and cane shoe cabinet under a carved jaali
SH_=(-.91,0); LB("shoe",SH_,"S",0,.34,-.76,.76,.08,.90,"walnut",bevel=.004); LB("shoe",SH_,"S",0,.35,-.76,.76,.90,.925,"trav",bevel=.004); LB("plinth",SH_,"S",0,.28,-.72,.72,0,.08,"black",bevel=0)
for i in range(4): a=-.76+.38*i; LB("shoe",SH_,"S",.34,.345,a+.03,a+.35,.13,.85,"cane",bevel=0)
jz,jw,jh=1.16,1.12,.92; LB("jaali",SH_,"S",.0,.012,-jw/2,jw/2,jz,jz+jh,"clay",bevel=0)
for i in range(6):                 # the basket weave from the building's own facade
    for j in range(5):
        s0,s1,z0,z1=-jw/2+jw*i/6,-jw/2+jw*(i+1)/6,jz+jh*j/5,jz+jh*(j+1)/5
        for k in range(4):
            if (i+j)%2==0: q=s0+(s1-s0)*k/3; LB("jaali",SH_,"S",.012,.04,q-.007,q+.007,z0,z1,"walnut",bevel=0)
            else: q=z0+(z1-z0)*k/3; LB("jaali",SH_,"S",.012,.04,s0,s1,q-.007,q+.007,"walnut",bevel=0)
for a in((-jw/2-.02,-jw/2,jz-.02,jz+jh+.02),(jw/2,jw/2+.02,jz-.02,jz+jh+.02),(-jw/2,jw/2,jz-.02,jz),(-jw/2,jw/2,jz+jh,jz+jh+.02)): LB("jaali",SH_,"S",0,.045,*a,"walnut",bevel=0)
vase(-.42,.18,.925,.30,"clayp",1); stems(-.42,.18,1.18,7,.34); lathe("bowl",-1.28,.17,[(.05,.925),(.12,.95),(.145,.985),(.14,.985),(.11,.955),(.03,.94)],"brass"); globe("Lobby",-.91,.86,2.22,.10,10)
# ================================================ living
LV="Living"; B("rug",.35,2.72,2.72,5.12,.004,.020,"rugc"); sofa2((.04,3.92),"E",2.30,.94,"cream",[(-.80,.46,"olive",.10),(-.46,.40,"flax",-.12),(.82,.46,"terra",-.10)])
disc("coffee",1.78,3.70,.40,.29,.335,"trav",.014); lathe("coffee",1.78,3.70,[(.17,.0),(.17,.29)],"trav"); disc("coffee",1.66,4.44,.27,.40,.425,"walnut",.010); lathe("coffee",1.66,4.44,[(.13,.0),(.045,.10),(.045,.40)],"walnut")
books(1.70,3.60,.335,("terra","linen","olive")); vase(1.95,3.80,.335,.15,"chalk",2); lathe("bowl",1.66,4.42,[(.04,.425),(.09,.44),(.11,.475),(.105,.475),(.08,.448),(.02,.435)],"clayp")
tub(1.50,2.33,8,"mush"); tub(.62,5.36,148,"mush")
B("wallpanel",3.325,2.76,3.35,5.66,0,H-.20,"flute",bevel=0); B("wallpanel",3.312,3.20,3.352,5.20,.485,1.98,"slab",bevel=.002); tv2((3.315,4.20),"W",2.60,1.42)
for y0,k in((3.175,-1),(5.215,1)): B("strip",3.318,y0-.006,3.328,y0+.006,.49,1.98,glow(LV,"halo"),bevel=0); add_light(LV,"POINT",(3.24,y0+.04*k,1.3),3,size=.05)
vase(3.13,3.10,.485,.30,"clayp",0); stems(3.13,3.10,.74,6,.36,"olive"); books(3.13,5.28,.485,("ochre","char")); vase(3.13,5.28,.541,.13,"chalk",2)
picture((0,3.92),"E",1.50,.95,1.62,"pic1"); disc("lamp",.30,2.52,.14,0,.025,"brass",.006); K.cyl("lamp",.30,-2.52,.011,.02,1.42,M["brass"],bevel=0); K.cyl("lamp_shade",.30,-2.52,.21,1.36,1.62,glow(LV,"shade"),r2=.17,bevel=.002); add_light(LV,"POINT",(.30,2.52,1.70),12,size=.06)
bigplant("potted_plant_01",.42,.42,1.55); CN=(1.78,0); LB("console",CN,"S",.02,.32,-.60,.60,.70,.74,"walnut",bevel=.004); [LB("console",CN,"S",.04,.30,s-.02,s+.02,0,.70,"walnut",bevel=.003) for s in(-.56,.56)]
picture(CN,"S",.74,1.0,1.55,"pic2","walnut"); vase(1.40,.17,.74,.26,"chalk",1); books(2.10,.17,.74,("olive","flax","terra")); puff("pouf",(1.78,.18),"S",0,0,.20,(.42,.30,.38),"terra",.10,.02)
soffit(LV,(0,0,3.35,5.80)); rod(.04,3.31,5.64,2.60); drape(.06,.44,5.66,z1=2.60); drape(2.90,3.29,5.66,z1=2.60); drape(.46,.95,5.725,"sheer",z1=2.60)
# ================================================ dining
DN="Dining"; B("wallpanel",4.50,0,6.55,.008,0,H,"clay",bevel=0); disc("table",5.05,1.20,.5,.725,.76,"walnut",.012,(1.86,.90),72); [lathe("table",x,1.20,[(.20,0),(.17,.10),(.17,.60),(.22,.725)],"flute") for x in(4.66,5.44)]
for x in(4.48,5.05,5.62): dchair(x,.56,"S"); dchair(x,1.84,"N")
for x in(4.50,5.05,5.60):
    for y in(.96,1.44): lathe("plate",x,y,[(.05,.76),(.125,.772),(.13,.776),(.08,.768),(.02,.767)],"chalk"); lathe("plate",x,y,[(.03,.768),(.055,.785),(.075,.815),(.071,.815),(.05,.788),(.01,.778)],"clayp",28)
B("runner",4.25,1.12,5.85,1.28,.7605,.763,"linen",bevel=0); vase(5.05,1.20,.763,.24,"clayp",0); stems(5.05,1.20,.96,9,.36,"olive",.2)
SB=(6.55,.95); LB("sideboard",SB,"W",.0,.38,-.75,.75,.16,.80,"walnut",bevel=.005); LB("sideboard",SB,"W",.0,.39,-.755,.755,.80,.825,"trav",bevel=.004); [LB("sideboard",SB,"W",.38,.386,-.75+.5*i+.03,-.75+.5*(i+1)-.03,.20,.76,"cane",bevel=0) for i in range(3)]; [LB("leg",SB,"W",.05,.09,s-.02,s+.02,0,.16,"brass",bevel=0) for s in(-.68,.68)]
picture(SB,"W",1.10,.80,1.58,"pic3","walnut",.05); reading_lamp(DN,6.36,.38,.825,"clayp",7); vase(6.36,1.50,.825,.22,"chalk",0)
B("pend",4.35,1.19,5.75,1.21,1.90,1.92,"brass",bevel=0); [K.cyl("cord",x,-1.20,.004,1.92,H,M["brass"],bevel=0) for x in(4.6,5.5)]; [globe(DN,4.41+.32*i,1.20,1.80,.075,5.5,False) for i in range(5)]
picture((4.55,2.75),"N",1.15,.78,1.52,"pic9","oakl",.04)
# ================================================ kitchen: olive below, marble slab, open walnut shelves
KT="Kitchen"
for r in((1.95,-2.90,5.15,-2.30),(1.95,-2.30,2.55,-.88)): B("base",*r,.10,.86,"lacq",bevel=.002); B("plinth",*r,0,.10,"black",bevel=0)
B("top",1.95,-2.90,5.15,-2.27,.86,.90,"slab"); B("top",1.95,-2.27,2.58,-.88,.86,.90,"slab"); B("splash",1.95,-2.90,5.15,-2.885,.90,1.50,"slab",bevel=0); B("splash",1.95,-2.885,1.965,-.88,.90,2.30,"slab",bevel=0)
B("upper",2.62,-2.90,5.15,-2.55,1.50,2.28,"shell",bevel=.002); [B("seam",x-.002,-2.551,x+.002,-2.548,1.51,2.27,"black",bevel=0) for x in(3.125,3.63,4.135,4.64)]; [B("pull",x-.004,-2.55,x+.004,-2.53,1.54,1.74,"brass",bevel=0) for x in(3.08,3.17,4.09,4.18,5.10)]
[B("seam",x-.002,-2.301,x+.002,-2.298,.12,.85,"black",bevel=0) for x in(3.05,3.57,4.09,4.61)]; [B("pull",a,-2.30,a+.26,-2.28,.795,.805,"brass",bevel=0) for a in(2.70,3.18,3.70,4.22,4.75)]; [B("seam",2.549,y-.002,2.552,y+.002,.12,.85,"black",bevel=0) for y in(-1.82,-1.35)]; [B("pull",2.55,a,2.57,a+.24,.795,.805,"brass",bevel=0) for a in(-2.18,-1.71,-1.24)]
B("hood",1.965,-2.10,2.40,-1.44,1.62,2.30,"chalk",bevel=.03); B("hood",1.97,-2.06,2.39,-1.48,1.60,1.625,"steel",bevel=0)
for z in(1.50,1.86): B("shelf",1.965,-2.89,2.24,-2.14,z,z+.035,"walnut",bevel=.002); B("shelf",1.965,-1.40,2.24,-.90,z,z+.035,"walnut",bevel=.002)
for x,y,z,h,m,k in((2.10,-2.36,1.535,.20,"chalk",2),(2.10,-2.62,1.535,.14,"clayp",2),(2.10,-2.40,1.895,.24,"clayp",0),(2.10,-2.66,1.895,.16,"chalk",2),(2.10,-1.05,1.535,.16,"chalk",2),(2.10,-1.27,1.535,.22,"lacq",1),(2.10,-1.12,1.895,.20,"clayp",2)): vase(x,y,z,h,m,k)
B("strip",2.66,-2.62,5.12,-2.605,1.485,1.498,glow(KT,"strip"),bevel=0); [add_light(KT,"POINT",(x,-2.66,1.44),3.5,size=.04) for x in(3.0,3.8,4.6)]; [add_light(KT,"POINT",(2.12,y,1.47),1.6,size=.04) for y in(-2.5,-1.14)]
B("hob",2.02,-2.07,2.50,-1.47,.90,.906,"tv"); [K.cyl("burner",x,-y,.065,.906,.922,M["black"]) for x,y in((2.15,-1.92),(2.37,-1.92),(2.15,-1.62),(2.37,-1.62))]; lathe("pot",2.15,-1.62,[(.09,.925),(.11,.94),(.112,1.04),(.105,1.045),(.10,1.06),(.02,1.075)],"clayp")
B("sink",4.15,-2.78,4.80,-2.38,.892,.903,"steel"); B("bowl",4.19,-2.74,4.76,-2.42,.898,.9045,"char",bevel=0); K.cyl("tap",4.47,2.83,.013,.90,1.20,M["brass"]); B("tap",4.459,-2.83,4.481,-2.60,1.185,1.205,"brass"); B("tap",4.462,-2.612,4.478,-2.596,1.12,1.19,"brass")
B("board",3.25,-2.876,3.55,-2.855,.90,1.30,"oakl",bevel=.006); lathe("bowl",3.05,-2.60,[(.06,.90),(.13,.93),(.16,.985),(.155,.985),(.12,.938),(.03,.915)],"trav"); [puff("fruit",(3.05+dx,-2.60+dy),"S",0,0,.985,(.07,.07,.07),m,.034,0,cuts=5) for dx,dy,m in((-.05,0,"ochre"),(.04,.04,"terra"),(.03,-.05,"ochre"))]
K.place("potted_plant_04",3.78,2.62,z=.90,height=.27); B("rug",2.95,-2.10,4.75,-1.45,.004,.016,"jute")
for a in((1.97,-.84,2.56,-.82),(1.97,-.22,2.56,-.20),(1.97,-.82,1.99,-.22)): B("fridge",*a,.02,1.80,"steel",bevel=0)
B("fridge",1.99,-.82,2.56,-.22,1.78,1.80,"steel",bevel=0); B("fridge",1.99,-.82,2.56,-.22,.02,.06,"steel",bevel=0)
B("inside",1.991,-.819,2.0,-.221,.06,1.78,"ceramic",bevel=0); B("inside",1.991,-.82,2.55,-.81,.06,1.78,"ceramic",bevel=0); B("inside",1.991,-.23,2.55,-.22,.06,1.78,"ceramic",bevel=0); B("inside",1.991,-.82,2.55,-.22,1.12,1.16,"ceramic",bevel=0)
for z in(.10,.42,.74,1.45): B("inside",2.0,-.81,2.48,-.23,z,z+.012,"glass",bevel=0)
for x,y,z,w,h,m in((2.1,-.72,.112,.16,.20,"ochre"),(2.3,-.45,.112,.14,.16,"burg"),(2.12,-.68,.432,.10,.24,"linen"),(2.27,-.52,.432,.09,.26,"olive"),(2.2,-.36,.432,.12,.12,"cream"),(2.15,-.62,.752,.22,.10,"terra"),(2.3,-.38,.752,.12,.18,"ochre"),(2.15,-.6,1.17,.22,.16,"flax"),(2.2,-.4,1.462,.18,.14,"cream")): B("inside",x,y,x+w,y+w*.8,z,z+h,m,bevel=.015,seg=3)
for k,z0,z1,p0,p1 in(("Fridge",.02,1.135,.75,1.08),("Freezer",1.145,1.80,1.20,1.45)):
    part(B("leaf",2.562,-.84,2.60,-.20,z0,z1,"steel",bevel=.006),k); part(B("pull",2.60,-.80,2.63,-.78,p0,p1,"black"),k); OPENERS.append(dict(id=k,room="Kitchen",kind="hinge",hinge=[2.581,-.20],out=[1,0],along=[0,-1],w=.64))
soffit(KT,(1.95,-2.90,5.15,-.15),band=.36,sides="ESW",w=6)
# ================================================ dry balcony
B("washer",5.33,-2.05,5.93,-1.45,-.02,.85,"ceramic",bevel=.02); o=K.cyl("washer_door",5.93,1.75,.20,-.012,.012,M["tv"]); o.rotation_euler=(0,math.pi/2,0); o.location.z=.45
bigplant("potted_plant_02",6.25,-2.55,.75,-.02)
# ================================================ toilets: stone-look tile, one zellige wall, brass, a lit mirror
bath("Toilet 1",(8.20,1.22),"W",(8.20,.05),"W",(7.45,-.85),"S",(8.192,-.85,8.20,.72)); bath("Master toilet",(8.35,1.22),"E",(8.35,.05),"E",(9.10,-.85),"S",(8.35,-.85,8.358,.72)); bath("Toilet 2",(11.70,3.35),"W",(11.70,4.45),"W",(10.95,5.35),"N",(11.692,3.85,11.70,5.35))
for x,y,f in((6.70,.15,"E"),(9.85,.15,"W"),(10.20,4.45,"E")): LB("towel",(x,y),f,.045,.06,-.28,.28,1.20,1.215,"brass",bevel=0); LB("towel",(x,y),f,.035,.07,-.20,.12,.78,1.22,"linen",**soft(.012)); LB("towel",(x,y),f,.03,.075,.14,.24,.90,1.22,"terra",**soft(.012))
for x,y in((7.05,-.62),(9.62,-.62),(10.42,5.10)): K.place("potted_plant_04",x,-y,z=0,height=.42)
# ================================================ bedroom 1: terracotta wainscot, cane, a writing desk
B1="Bedroom 1"; wardrobe((4.56,2.90),"S",2.12,.56,4,room=B1,mat="flutel",pull="brass"); B("wallpanel",3.50,3.47,3.508,6.55,0,1.30,"clay",bevel=0); B("wallpanel",3.50,3.47,3.515,6.55,1.30,1.32,"walnut",bevel=0)
bed2(B1,(3.51,5.05),"E",1.50,2.0,"linen","terra",("terra","ochre"),"mush","cane"); picture((3.50,4.78),"E",.44,.58,1.72,"pic4","walnut",.04); picture((3.50,5.32),"E",.44,.58,1.72,"pic5","walnut",.04); B("rug",4.25,3.95,6.0,6.1,.004,.020,"rugc"); tv2((6.55,5.05),"W",1.30,1.0)
B("desk",5.12,6.52,6.55,7.03,.72,.755,"walnut"); B("desk_side",5.12,6.55,5.15,7.03,0,.72,"walnut"); dchair(5.66,6.40,"S","mush"); B("laptop",5.52,6.68,5.84,6.90,.755,.768,"steel",bevel=.003); B("laptop",5.52,6.895,5.84,6.905,.765,.975,"black",bevel=.003); reading_lamp(B1,6.32,6.82,.755,"clayp",5,.16,.10); picture((5.95,7.03),"N",.70,.50,1.55,"pic8","walnut",.03)
rod(3.52,5.02,6.46); drape(3.54,3.84,6.47,"flax",.02); drape(4.72,5.00,6.47,"flax",.02); drape(3.86,4.18,6.515,"sheer",.02); soffit(B1,(3.50,3.47,6.55,6.55),band=.34,w=6)
# ================================================ bedroom 2: sage limewash, channelled headboard
B2="Bedroom 2"; wardrobe((7.555,7.03),"N",1.70,.55,3,room=B2,mat="flutel",pull="brass"); B("wallpanel",10.042,3.72,10.05,6.55,0,H,"sage",bevel=0)
bed2(B2,(10.04,5.15),"W",1.50,2.0,"linen","olive",("olive","flax"),"flax","channel"); picture((10.04,5.15),"W",1.10,.70,1.66,"pic6","oakl",.03); B("rug",7.35,4.10,9.15,6.2,.004,.020,"rugc"); tv2((6.70,5.05),"E",1.30,1.0)
BN=(8.55,2.90); LB("bench",BN,"S",.03,.36,-.50,.50,.40,.45,"walnut"); puff("bench",BN,"S",.20,0,.475,(.98,.32,.07),"olive",.03,.01); [LB("bench",BN,"S",.06,.33,s-.02,s+.02,0,.40,"walnut") for s in(-.46,.46)]
rod(8.55,10.03,6.46); drape(8.57,8.86,6.47,"flax",.02); drape(9.74,10.02,6.47,"flax",.02); drape(9.40,9.72,6.515,"sheer",.02); soffit(B2,(6.70,2.90,10.05,6.46),band=.36,w=6)
# ================================================ master: fluted walnut head wall, wide panels, hanging globes
MB="Master bedroom"; wardrobe((11.975,-.85),"S",3.94,.60,4,room=MB,slide=True,mat="flutel",pull="brass"); B("wallpanel",13.92,-.24,13.95,2.75,0,H-.20,"flute",bevel=0)
bed2(MB,(13.915,1.22),"W",1.70,2.02,"linen","char",("mush","terra"),"flax","wide",lamps=False,standoff=.30)
for y,q in((.07,.04),(2.37,-.04)): globe(MB,13.67,y,1.12,.085,9,top=H-.20); vase(13.60,y+q,.468,.12,"clayp",2)
picture((13.92,1.22),"W",1.55,.72,1.86,"pic7","walnut"); B("rug",11.35,-.10,13.10,2.55,.004,.020,"rugc"); puff("bench",(11.62,1.22),"W",0,0,.40,(1.30,.40,.16),"cream",.06,.015); [B("leg",11.62-.14,y-.02,11.62+.14,y+.02,0,.32,"walnut") for y in(.75,1.69)]
B("wallpanel",10.0,-.24,10.008,1.72,0,H,"sand",bevel=0); tv2((10.01,.72),"E",1.70,1.25); vase(10.20,.10,.485,.28,"clayp",1); stems(10.20,.10,.72,6,.34)
rod(11.86,13.93,2.62,2.60); drape(11.88,12.10,2.63,z1=2.60); drape(13.66,13.91,2.63,z1=2.60); soffit(MB,(10.0,-.25,13.95,2.75),band=.38,w=6)
# ================================================ balconies: teak, stone, green
def planter(x0,y0,x1,y1,z,h): B("planter",x0,y0,x1,y1,z,z+h,"chalk",bevel=.01)
planter(.10,7.42,2.95,7.72,-.02,.34)
for i,(m,h) in enumerate((("potted_plant_02",.62),("potted_plant_01",.95),("potted_plant_02",.55),("potted_plant_01",.80),("potted_plant_02",.66))): plant(m,.40+.58*i,7.57,h*.86,.32)
K.place("mid_century_lounge_chair",.78,-6.72,z=-.02,yaw=48); disc("side",1.48,6.62,.22,.38,.405,"trav"); lathe("side",1.48,6.62,[(.10,-.02),(.03,.06),(.03,.38)],"brass"); vase(1.48,6.62,.405,.14,"clayp",2)
for x,y,r in((.22,7.18,.09),(3.05,6.22,.10)): globe("Living balcony",x,y,r-.02,r,3,False)
B("rug",.25,6.10,1.85,7.30,-.018,-.008,"jute"); planter(12.0,4.38,13.75,4.66,-.02,.34); [plant(m,12.25+.42*i,4.52,h*.8,.32) for i,(m,h) in enumerate((("potted_plant_02",.55),("potted_plant_01",.85),("potted_plant_02",.62),("potted_plant_01",.75)))]
tub(12.32,3.55,150,"mush"); globe("Master balcony",13.72,3.15,.08,.10,3,False)

SPOTS={n:(p,w) for n,p,w in (("Lobby",[(-1.35,.95),(-.45,.95)],16),("Living",[(.21,1.2),(.21,3.3),(.21,4.6),(3.14,1.2),(3.14,3.4),(3.14,5.0),(1.0,.21),(2.4,.21)],15),("Dining",[(3.9,2.2),(6.2,2.2),(6.2,.35)],13),
 ("Kitchen",[(3.0,-.33),(4.2,-.33),(4.97,-1.5),(2.13,-1.75)],17),("Dry balcony",[(5.95,-1.0)],20),("Passage",[(7.45,2.25)],20),("Toilet 1",[(7.45,-.2),(7.45,1.0)],24),("Master toilet",[(9.1,-.2),(9.1,1.0)],24),
 ("Toilet 2",[(10.95,3.5),(10.95,4.7)],24),("Bedroom 1",[(3.67,4.0),(6.38,4.4),(6.38,5.8),(5.0,6.38)],13),("Bedroom 2",[(6.88,3.7),(6.88,5.6),(9.87,4.0),(8.3,3.08)],13),
 ("Master bedroom",[(9.2,2.25),(10.19,.3),(10.19,2.0),(12.0,2.56),(12.0,-.06)],14),("Living balcony",[(1.0,6.9),(2.4,6.9)],24),("Master balcony",[(12.4,3.8),(13.4,3.8)],24))}
