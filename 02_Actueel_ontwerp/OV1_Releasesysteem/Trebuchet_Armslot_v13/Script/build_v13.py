# Armslot v13 = v12 + bladveren pal, zigzagveer touw-sear, schouderbout vangpen, pen Q met 2 borgringen DIN 6799
import cadquery as cq, pickle, numpy as np, math, os, json
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from zz import centerline, frame_k
from palsim2 import sim
V=cq.Vector
K=pickle.load(open('/home/claude/lier3/lockmeta.pkl','rb'))
def S(i): return cq.Shape.importBrep('/home/claude/lier3/'+K[i]['file'])
def box(x0,x1,y0,y1,z0,z1): return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyly(r,x,z,y0,y1): return cq.Solid.makeCylinder(r,y1-y0,V(x,y0,z),V(0,1,0))
def cylx(r,y,z,x0,x1): return cq.Solid.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
METAAL=(0.70,0.72,0.75); PRINTPEN=(0.93,0.91,0.84); VEER=(0.86,0.16,0.24)
NEW={}   # naam -> (groep, shape, kleur)
P={}     # parameters voor het verslag
# ---------------------------------------------------------------- pal + bladveren
Q=(18.0,16.0); A0=245; RN=1.0; TB=1.25; LH=6.0; ZTIP=13.4; BW=(2.45,4.35)
s=sim(TB,A0,Lh=LH,ztip=ZTIP); P['palveer']=dict(t=TB,b=1.9,a0=A0,r=4.0,Lh=LH,F0=round(s['F0'],3),d0=round(s['d0'],2),eps_max=round(s['epsmax'],4),eps_rust=round(s['eps0'],4),M_eind_per_veer=round(s['Mend'],2),dmax=round(s['dmax'],2))
nx,nz=s['o'][0,5],s['o'][0,6]; XREL=s['xrel']
pawl=S(73)
pawl=pawl.fuse(cyly(0.95,26.0,16.0,-2.2,2.2))                      # gaatjes van de oude spiraalveren dicht
pawl=pawl.fuse(cyly(RN,nx,nz,-4.45,4.45)).clean()                  # nok Ø2 aan beide kanten
NEW['pawl']=('Pawl',pawl,K[73]['col'][:3])
# bladveer: L-vorm (verticale lat + liggende lat) + blok achteraan onder de aanslagpen
E=2050.; I=1.9*TB**3/12; F0=s['F0']; h0=nz-(-13.9+TB/2)
def defl(zp):   # doorbuiging (mm) op hoogte zp boven de liggende lat, vergrendeld
    h=h0; th=F0*h*LH/(E*I)
    w=th*zp+(F0*(3*h*zp**2-zp**3)/(6*E*I) if zp<=h else F0*(3*h*h*zp-h**3)/(6*E*I)*1.0)
    if zp>h: w=th*zp+F0*h*h*(3*zp-h)/(6*E*I)
    return w
def palveer(side, vervormd=True):
    y0,y1=(BW if side>0 else (-BW[1],-BW[0]))
    zb=-13.9; ztop=ZTIP
    zs=np.linspace(zb+TB,ztop,30)
    xl=[XREL+(defl(z-(zb+TB/2)) if vervormd else 0) for z in zs]
    pts=[(XREL,zb),(XREL+LH+TB/2,zb),(XREL+LH+TB/2,zb+TB)]
    # rechterkant omhoog, linkerkant omlaag
    right=[(x+TB,z) for x,z in zip(xl,zs)]
    left=[(x,z) for x,z in zip(xl,zs)]
    poly=[(XREL,zb),(XREL+LH+TB/2,zb),(XREL+LH+TB/2,zb+TB),(right[0][0],zb+TB)]+right[1:]+[(left[-1][0]+0.0,ztop)]+left[::-1][1:]
    w=cq.Wire.makePolygon([V(x,y0,z) for x,z in poly],close=True)
    leg=cq.Solid.extrudeLinear(cq.Face.makeFromWires(w),V(0,y1-y0,0))
    cy0,cy1=((0.05,4.35) if side>0 else (-4.35,-0.05))
    col=box(XREL+LH+TB/2,24.8,cy0,cy1,zb,-0.7)
    return leg.fuse(col).clean()
NEW['palveer_bladveer_geprint_L']=('Hook',palveer(+1),VEER)
NEW['palveer_bladveer_geprint_R']=('Hook',palveer(-1),VEER)
PRINT={'palveer_bladveer_geprint_L':palveer(+1,False),'palveer_bladveer_geprint_R':palveer(-1,False)}
# ---------------------------------------------------------------- pen Q met groeven + 2 borgringen DIN 6799-3,2
YQ=9.7; G0,G1=8.0,8.64
def penQ():
    c=cyly(2.0,Q[0],Q[1],-YQ,YQ)
    c=c.cut(box(Q[0]-3,Q[0]+3,-YQ-1,YQ+1,Q[1]+1.5,Q[1]+3))          # afvlakking 3,5
    for a,b in ((G0,G1),(-G1,-G0)):
        ring=cyly(2.5,Q[0],Q[1],a,b).cut(cyly(1.6,Q[0],Q[1],a,b))
        c=c.cut(ring)
    c=cq.Workplane(obj=c).faces('>Y or <Y').chamfer(0.3).val()
    return c.clean()
NEW['staal_pen_Q_D4x19,4']=('Hook',penQ(),METAAL)
def eclip(y0):
    r=cyly(3.65,Q[0],Q[1],y0,y0+0.6).cut(cyly(1.6,Q[0],Q[1],y0-1,y0+2))
    r=r.cut(box(Q[0]-1.6,Q[0]+1.6,y0-1,y0+2,Q[1],Q[1]+4))           # opening naar de afvlakking
    return r.clean()
NEW['DIN6799_3,2_pen_Q_1']=('Hook',eclip(G0),METAAL)
NEW['DIN6799_3,2_pen_Q_2']=('Hook',eclip(-G0-0.6),METAAL)
# ---------------------------------------------------------------- frame: vrijloop voor de penuiteinden (haak draait 0..31° rond P1)
P1=V(8,0,-30); RQ=math.hypot(Q[0]-8,Q[1]+30); a_q=math.atan2(Q[1]+30,Q[0]-8)
def sweep(y0,y1,rr=2.6):
    s=None
    for a in np.arange(-2,33.1,1.0):
        t=math.radians(a); ang=a_q-t
        x=8+RQ*math.cos(ang); z=-30+RQ*math.sin(ang)
        c=cyly(rr,x,z,y0,y1); s=c if s is None else s.fuse(c)
    return s.clean()
frame=S(0)
v_before=frame.Volume()
frame=frame.cut(sweep(9.0-0.01,10.2)).cut(sweep(-10.2,-9.0+0.01)).clean()
P['frame_vrijloop_mm3']=round(v_before-frame.Volume(),1)
NEW['frame']=('Lock_frame',frame,K[0]['col'][:3])
# ---------------------------------------------------------------- vangpen als schouderbout + borgmoer
fR=S(84); fR=fR.cut(box(-13,13,-38.5,-28.5,-13,5)).clean()          # oud half blokje weg (de kop komt hier)
fR=fR.cut(cyly(4.0,0,0,-29,-22)).clean()
NEW['fork_R']=('Arm_block_fork',fR,K[84]['col'][:3])
fL=S(83); fL=fL.fuse(cyly(4.2,0,0,22.5,28.5).intersect(box(-20,20,22.5,28.5,-20,20))).clean()
fL=fL.cut(cyly(3.2,0,0,22,29)).clean()
NEW['fork_L']=('Arm_block_fork',fL,K[83]['col'][:3])
def vangpen():
    k=cyly(6.5,0,0,-34.0,-28.5)
    k=cq.Workplane(obj=k).faces('<Y').chamfer(0.5).val()
    k=k.cut(box(-7,7,-34.1,-31.5,-0.8,0.8))                              # sleuf 1,6 x 2,5
    sh=cyly(4.0,0,0,-28.5,22.5)
    dr=cyly(3.0,0,0,22.5,33.5).cut(cyly(3.5,0,0,22.5,24.0).cut(cyly(2.45,0,0,22.5,24.0)))  # draaduitloop Ø4,9
    p=k.fuse(sh).fuse(dr).clean()
    p=cq.Workplane(obj=p).faces('>Y').chamfer(0.5).val()
    return p.clean()
NEW['staal_vangpen_schouderbout_d8x51_M6']=('Arm_block_fork',vangpen(),METAAL)
def hexnut(s,m,d,y0,x=0,z=0):
    n=cq.Workplane('XZ').polygon(6,s/math.cos(math.pi/6)).extrude(-m).translate((x,y0,z)).val()
    return n.cut(cyly(d/2,x,z,y0-1,y0+m+1)).clean()
NEW['ISO10511_M6_borgmoer_vangpen']=('Arm_block_fork',hexnut(10,4.0,6.0,28.5),METAAL)
# ---------------------------------------------------------------- touwveer: hefboom + zigzagveer in huls
TX,TZ=-38.5,60.0; RL=12.0; ZC=TZ+RL                 # contactpunt stoter op de hefboom
F0T=16.0/RL; TRAV=4.5
TV,GVT,WZT,BT,NFT=0.8,0.5,14.0,8.0,12
YS0,YS1=59.6,67.6
pts,_=centerline(2.0,NFT,t=TV,gv=GVT,Wz=WZT); kT,MT,_=frame_k(pts,b=BT,t=TV)
for it in range(5):
    d0=F0T/kT
    E0=TV/2+(TV+GVT)/2+0.10; PMIN=(2*TV+GVT+0.35)/2
    HMIN=2*E0+NFT*PMIN; H0=HMIN+TRAV; L0=H0+d0
    pts,Lc=centerline((L0-2*E0)/NFT,NFT,t=TV,gv=GVT,Wz=WZT,e0=E0); kT,MT,_=frame_k(pts,b=BT,t=TV)
sigT=MT*6/(BT*TV*TV)
P['touwveer']=dict(t=TV,gv=GVT,Wz=WZT,b=BT,n_poten=NFT,k=round(float(kT),4),L0=round(float(L0),2),H_rust=round(float(H0),2),H_min=round(float(HMIN),2),F_rust=round(F0T,3),F_max=round(float(F0T+kT*TRAV),3),M_rust=16.0,M_max_ca=round(float((F0T+kT*TRAV)*RL),1),sigma_rust=round(float(sigT*d0),1),sigma_max=round(float(sigT*(d0+TRAV)),1),r_hefboom=RL)
def zigzag(H, x_floor, free=False):
    P_=(H-2*E0)/NFT; c,Hc=centerline(P_,NFT,t=TV,gv=GVT,Wz=WZT,e0=E0,ds=50)
    c=c.copy(); c[0,1]=TV/2; c[-1,1]=H-TV/2
    poly=LineString(c).buffer(TV/2,resolution=6,join_style=1,cap_style=1)
    poly=unary_union([poly,Point(0,1.0).buffer(1.0,resolution=8),Point(0,H-1.0).buffer(1.0,resolution=8)])
    # lokale (lat, as) -> wereld: as langs +x vanaf x_floor, lat langs z rond ZC
    if free: f=lambda a,b:V(b,0,a)
    else: f=lambda a,b:V(x_floor+b,YS0,ZC+a)
    w=lambda ring: cq.Wire.makePolygon([f(a,b) for a,b in list(ring.coords)[:-1]],close=True)
    face=cq.Face.makeFromWires(w(poly.exterior),[w(r) for r in poly.interiors])
    return cq.Solid.extrudeLinear(face,V(0,BT,0))
# stoter: plaat + pen Ø6 naar de hefboom; tip raakt de hefboom op x = TX-3
XLEV=TX-3.0; XPL1=-49.8; XPL0=XPL1-1.5; XFLOOR=XPL0-H0
st=box(XPL0,XPL1,YS0-0.1,YS1+0.1,ZC-6.6,ZC+6.6)
post=cylx(3.0,(YS0+YS1)/2,ZC,XPL1,XLEV-1.5).fuse(cq.Solid.makeSphere(1.5,V(XLEV-1.5,(YS0+YS1)/2,ZC)) if False else cylx(3.0,(YS0+YS1)/2,ZC,XPL1,XLEV-1.5))
post=cq.Workplane(obj=cylx(3.0,(YS0+YS1)/2,ZC,XPL1,XLEV)).faces('>X').fillet(1.5).val()
NEW['touwveer_stoter']=('Rope_release',st.fuse(post).clean(),(0.93,0.63,0.12))
NEW['touwveer_zigzag_geprint']=('Rope_release',zigzag(H0,XFLOOR),VEER)
PRINT['touwveer_zigzag_geprint']=zigzag(L0,0,free=True)
# huls: U-kanaal (achterwand tegen het touwhuis), open aan de voorkant, deksel apart
HX0,HX1=XFLOOR-1.6,-47.0; HZ0,HZ1=ZC-8.6,ZC+8.6; HY0,HY1=58.05,67.8
huls=box(HX0,HX1,HY0,HY1,HZ0,HZ1)
huls=huls.cut(box(XFLOOR,-49.0,59.3,HY1+1,ZC-7.4,ZC+7.4))           # kamer
huls=huls.cut(cylx(3.3,(YS0+YS1)/2,ZC,-49.5,-46))                    # gat Ø6,6 voor de stoter
ear=box(-60.0,-47.0,HY0,HY1,56.4,HZ0+0.01)
huls=huls.fuse(ear).clean()
SCR=[(-56.5,59.6),(-50.5,59.6)]
for x,z in SCR: huls=huls.cut(cyly(1.7,x,z,HY0-1,HY1+1))
NEW['touwveer_huls']=('Rope_release',huls.clean(),(0.30,0.60,0.42))
dek=box(HX0,HX1,HY1,HY1+1.6,HZ0,HZ1).fuse(box(-60.0,-47.0,HY1,HY1+1.6,56.4,HZ0+0.01)).clean()
for x,z in SCR: dek=dek.cut(cyly(1.7,x,z,HY1-1,HY1+3))
NEW['touwveer_deksel']=('Rope_release',dek.clean(),(0.30,0.60,0.42))
def iso4762(x,z,y_head,L,d=3.0,dk=5.5,k=3.0):
    h=cyly(dk/2,x,z,y_head,y_head+k).cut(cq.Workplane('XZ').polygon(6,2.5/math.cos(math.pi/6)).extrude(-2.0).translate((x,y_head+k,z)).val() if False else cyly(1.2,x,z,y_head+k-1.8,y_head+k+0.1))
    s=cyly(d/2,x,z,y_head-L,y_head)
    return h.fuse(s).clean()
for i,(x,z) in enumerate(SCR,1):
    NEW['ISO4762_M3x16_touwveer_%d'%i]=('Rope_release',iso4762(x,z,HY1+1.6,16).mirror('XZ',V(x,HY1+1.6,z)) if False else None,METAAL)
# schroefkop op het deksel (+y), schacht naar -y in het touwhuis
for i,(x,z) in enumerate(SCR,1):
    yk=HY1+1.6
    head=cyly(2.75,x,z,yk,yk+3.0).cut(cyly(1.25,x,z,yk+1.2,yk+3.1))
    shaft=cyly(1.5,x,z,yk-16,yk)
    NEW['ISO4762_M3x16_touwveer_%d'%i]=('Rope_release',head.fuse(shaft).clean(),METAAL)
    ins=cyly(2.0,x,z,58.0-4.5,58.0).cut(cyly(1.5,x,z,53,59))
    NEW['inzetmoer_M3x4,5_touwveer_%d'%i]=('Rope_release',ins.clean(),METAAL)
# touwhuis: gaten voor de inzetmoeren
rh=S(100)
for x,z in SCR: rh=rh.cut(cyly(2.0,x,z,52.9,58.1))
NEW['rope_housing']=('Rope_release',rh.clean(),K[100]['col'][:3])
# hefboom met D-gat op de as
lev=cyly(7.0,TX,TZ,58.4,67.4).fuse(box(TX-3.0,TX+3.0,58.4,67.4,TZ,ZC+3.0)).fuse(cyly(3.0,TX,ZC+3.0,58.4,67.4)).clean()
lev=lev.cut(S(105)).clean()
NEW['touwveer_hefboom']=('Rope_release',lev,(0.85,0.51,0.17))
P['touwveer'].update(dict(H_huls_kamer=round(float(-49.0-XFLOOR),2),x_stoter_tip=XLEV))
# ---------------------------------------------------------------- rev. B (14-12-2026): trip-paaltje vrij van het touwhuis
# De kop rond de aanslagstaaf (R9 rond x=-2, y=44, z 18..30) stak 1 mm in de baan van de dwarswand van het touwhuis (vlak x=-10)
# als de vork zakt. Vlak op x=-9,5: 1,5 mm weg, 0,5 mm speling, nog 3,25 mm wand rond het gat van 8,5.
tp=S(3).cut(box(-12.0,-9.5,37.0,51.0,17.0,31.0)).clean()
NEW['trip_post']=('Lock_frame',tp,K[3]['col'][:3])
pickle.dump(dict(NEW={k:(g,c) for k,(g,s_,c) in NEW.items()},P=P),open('out_meta.pkl','wb'))
os.makedirs('out',exist_ok=True)
for k,(g,s_,c) in NEW.items():
    assert s_.isValid(),k
    s_.exportBrep('out/%s.brep'%k)
for k,s_ in PRINT.items(): s_.exportBrep('out/PRINT_%s.brep'%k)
json.dump(P,open('out/parameters_v13.json','w'),indent=1)
print(json.dumps(P,indent=1))
