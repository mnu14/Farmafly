import cadquery as cq, numpy as np, json, os, glob
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from zz import centerline, frame_k
V=cq.Vector
SRC='/mnt/user-data/uploads/GIP/05_Kruisboog/Kruisboog_release_v3/CAD_onderdelen/'
OUT='out/'; os.makedirs(OUT+'CAD_onderdelen',exist_ok=True); os.makedirs(OUT+'Printbestanden',exist_ok=True)
# ---------- parameters ----------
XC=-15.5
T=0.8; GV=0.5; WZ=20.2; NF=14; B=15.0
Y0,Y1=-6.6,8.4                    # veer en stoterplaat in y
Z_FLOOR=-48.0; Z_TOP=-6.66; TB=3.2; Z_BR=Z_TOP-TB
S_OPEN=16.32; S_OV=0.64; LP=(-6.0+S_OPEN+0.4)-Z_BR; PL=1.2
H_NOM=(-6.0-LP-PL)-Z_FLOOR        # veerhoogte vergrendeld
E0_OV=T/2+(T+GV)/2+0.10            # eerste bocht blijft bij overslag 0,1 mm boven de bodem
H_OV=H_NOM-S_OV
P_OV=(H_OV-2*E0_OV)/NF
def shape(d1):                     # d1 = doorbuiging per volle poot t.o.v. overslag (negatief = verder open)
    return P_OV-d1, E0_OV-d1/2     # steek, e0
def cl(d1,ds=0.25):
    P,e0=shape(d1); return centerline(P,NF,t=T,gv=GV,Wz=WZ,ds=ds,e0=e0)
k=0.13
for it in range(8):
    dtot=2.4/k+S_OV                # totale indrukking bij overslag
    pts,L0=cl(-dtot/(NF+1)); k,M,_=frame_k(pts,b=B,t=T)
dtot=2.4/k+S_OV; pts,L0=cl(-dtot/(NF+1))
sig=M*6/(B*T*T)
def H_to_d1(H): return -(H-H_OV)/(NF+1)
par=dict(t=T,gv=GV,Wz=WZ,n_poten=NF,b=B,k=round(float(k),4),L0=round(float(L0),2),H_vergrendeld=round(H_NOM,2),H_open=round(H_NOM+S_OPEN,2),H_overslag=round(H_OV,2),
         F_vergrendeld=2.4,F_open=round(float(2.4-S_OPEN*k),2),F_overslag=round(float(2.4+S_OV*k),2),
         sigma_vergrendeld=round(float(sig*2.4/k),1),sigma_open=round(float(sig*(2.4/k-S_OPEN)),1),sigma_overslag=round(float(sig*(2.4/k+S_OV)),1),LP=LP,TB=TB,
         restspleet_overslag=round(2*P_OV-2*T-GV,2),restspleet_vergrendeld=round(2*shape(H_to_d1(H_NOM))[0]-2*T-GV,2),steek_vrij=round(float(shape(-dtot/(NF+1))[0]),3))
print(par); json.dump(par,open(OUT+'veer_parameters.json','w'),indent=1)

def spring_solid(H, x0=XC, z0=0.0, y0=Y0, y1=Y1):
    c,Hc=cl(H_to_d1(H),ds=50)        # alleen knikpunten + bogen
    assert abs(Hc-H)<1e-6,(Hc,H)
    # nokken: hartlijn begint/eindigt 1 mm binnen de uiteinden zodat de afgeronde kop precies op 0 en H ligt
    c=c.copy(); c[0,1]=T/2; c[-1,1]=H-T/2
    poly=LineString(c).buffer(T/2,resolution=6,join_style=1,cap_style=1)
    poly=unary_union([poly,Point(0,1.0).buffer(1.0,resolution=8),Point(0,H-1.0).buffer(1.0,resolution=8)])
    assert poly.geom_type=='Polygon', poly.geom_type
    def wire(ring):
        p=[V(x0+x,y0,z0+z) for x,z in list(ring.coords)[:-1]]
        return cq.Wire.makePolygon(p,close=True)
    f=cq.Face.makeFromWires(wire(poly.exterior),[wire(r) for r in poly.interiors])
    s=cq.Solid.extrudeLinear(f,V(0,y1-y0,0))
    return s, poly
def box(x0,x1,y0,y1,z0,z1):
    return cq.Workplane('XY').box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
# ---------- huis ----------
huis=box(-28,-4,-9,9,-56,Z_TOP)
huis=huis.cut(box(-26,-5,-7,9.01,Z_FLOOR,Z_BR))                       # kamer voor de veer, open naar wand_R
huis=huis.cut(cq.Workplane('XY').center(XC,0).circle(3.5).extrude(TB+0.02).translate((0,0,Z_BR-0.01)))   # rond gat Ø7 voor de stoter
for xb in (-19,-9):
    huis=huis.cut(cq.Workplane('XZ').center(xb,-52).circle(2.2).extrude(-30).translate((0,-15,0)))
huis=huis.cut(cq.Workplane('XZ').circle(12.6).extrude(-30).translate((0,-15,0)))   # vrijloop rond P1 (zoals de oude huls)
huis=huis.val()
# ---------- stoter ----------
zt=-6.0
plate=box(-25.7,-5.3,Y0,Y1,zt-LP-PL,zt-LP)
post=cq.Workplane('XY').center(XC,0).circle(3.25).extrude(LP).translate((0,0,zt-LP)).edges('>Z').fillet(1.5)
stoter=plate.union(post).val()
# ---------- veer ----------
veer_c,_=spring_solid(H_NOM,z0=Z_FLOOR)               # in de assemblage: vergrendeld (samengedrukt)
veer_free,poly=spring_solid(L0,x0=0,z0=0,y0=0,y1=B)    # zoals geprint (vrij)
parts={'klauwveer_huls':huis,'klauwveer_stoter':stoter,'klauwveer_zigzag_geprint':veer_c}
for n,s in parts.items():
    assert s.isValid(), n
    bb=s.BoundingBox(); print(n,'V=%.0f'%s.Volume(),'x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]'%(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax))
    cq.exporters.export(cq.Workplane(obj=s),OUT+'CAD_onderdelen/'+n+'.step')
print('veer vrij',veer_free.isValid(),veer_free.Volume(), veer_free.BoundingBox().xlen, veer_free.BoundingBox().zlen)
cq.exporters.export(cq.Workplane(obj=veer_free),OUT+'CAD_onderdelen/klauwveer_zigzag_geprint_vrij.step')
# printbestanden (STL), in printstand
cq.exporters.export(cq.Workplane(obj=veer_free.rotate(V(0,0,0),V(1,0,0),90)),OUT+'Printbestanden/klauwveer_zigzag_geprint.stl',tolerance=0.01,angularTolerance=0.1)
cq.exporters.export(cq.Workplane(obj=huis.rotate(V(0,0,0),V(1,0,0),90)),OUT+'Printbestanden/klauwveer_huls.stl',tolerance=0.01,angularTolerance=0.1)
cq.exporters.export(cq.Workplane(obj=stoter),OUT+'Printbestanden/klauwveer_stoter.stl',tolerance=0.01,angularTolerance=0.1)
import pickle; pickle.dump(dict(par=par),open(OUT+'par.pkl','wb'))
