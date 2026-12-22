import cadquery as cq, pickle, os, csv, math
from collections import OrderedDict
V=cq.Vector
METAAL=(0.70,0.72,0.75)
OUT='/home/claude/v13/lever'; os.makedirs(OUT+'/CAD_onderdelen',exist_ok=True); os.makedirs(OUT+'/Printbestanden',exist_ok=True); os.makedirs(OUT+'/Samen',exist_ok=True)
lock=pickle.load(open('v13_items.pkl','rb'))
def build_tree(items, topname):
    tree=OrderedDict()
    for path,n,f,c in items:
        for k in range(1,len(path)+1): tree.setdefault(tuple(path[:k]),[])
        tree[tuple(path)].append((n,f,c))
    def build(key):
        a=cq.Assembly(name=key[-1])
        for n,f,c in tree[key]: a.add(cq.Shape.importBrep(f),name=n,color=cq.Color(*c,1.0))
        for k in tree:
            if len(k)==len(key)+1 and k[:len(key)]==key: a.add(build(k))
        return a
    top=cq.Assembly(name=topname)
    for k in tree:
        if len(k)==1: top.add(build(k))
    return top
# ---- armslot v13 (met de oude voet zoals v12, zodat het los bruikbaar blijft)
a=build_tree(lock,'Trebuchet_Armslot_v13'); a.save(OUT+'/Trebuchet_Armslot_v13_Assemblage.step')
with open(OUT+'/Onderdelen_armslot_v13.csv','w',newline='') as fh:
    w=csv.writer(fh,delimiter=';'); w.writerow(['groep','onderdeel','kleur'])
    for p,n,f,c in lock: w.writerow(['/'.join(p),n,'staal' if tuple(c)==METAAL else ''])
# ---- slot + lier + basisplaat
L=pickle.load(open('/home/claude/lier3/out/lier_meta.pkl','rb'))
def lier_metal(n): return any(s in n for s in ('staal','DIN','ISO','stelring','drukveer','sluitring','moer_','motor_Bosch','motoras'))
items=[(p,n,f,c) for p,n,f,c in lock if p[1]!='Voet']
for m in L:
    if m['grp']=='Lierplaat': continue
    items.append((['Lier_v3',m['grp']],m['name'],'/home/claude/lier3/'+m['file'],METAAL if lier_metal(m['name']) else tuple(m['col'])))
MDF=(0.80,0.66,0.46)
for n in ('basisplaat_L1_boven','basisplaat_L2','basisplaat_L3_onder'):
    items.append((['Basisplaat'],n,'/home/claude/plaat2/out/%s.brep'%n,MDF))
# bevestiging op de bodemplaat van de trebuchet (18 mm): M5 x 45 + 2 sluitringen + moer
HOEK=[(-126,72),(142,-40),(142,72),(-244.5,-66.5),(-244.5,17),(-144,-66.5),(-126,-40)]
os.makedirs('out/bev',exist_ok=True)
ztop=-116.0; zbot=-134.0-18.0
for i,(x,y) in enumerate(HOEK,1):
    ring=lambda z0: cq.Solid.makeCylinder(4.5,1.0,V(x,y,z0)).cut(cq.Solid.makeCylinder(2.65,1.0,V(x,y,z0)))
    head=cq.Solid.makeCylinder(4.25,5.0,V(x,y,ztop+1.0)).cut(cq.Workplane('XY').polygon(6,4.0/math.cos(math.pi/6)).extrude(3.0).translate((x,y,ztop+3.01)).val())
    bolt=head.fuse(cq.Solid.makeCylinder(2.5,45.0,V(x,y,ztop+1.0-45.0))).clean()
    nut=cq.Workplane('XY').polygon(6,8.0/math.cos(math.pi/6)).extrude(4.7).translate((x,y,zbot-1.0-4.7)).val().cut(cq.Solid.makeCylinder(2.5,6,V(x,y,zbot-7)))
    for nm,sh in (('ISO4762_M5x45_bodemplaat_%d'%i,bolt),('ISO7092_5_boven_%d'%i,ring(ztop)),('ISO7092_5_onder_%d'%i,ring(zbot-1.0)),('ISO4032_M5_bodemplaat_%d'%i,nut)):
        f='/home/claude/v13/out/bev/%s.brep'%nm; sh.exportBrep(f); items.append((['Basisplaat','Bevestiging_bodemplaat'],nm,f,METAAL))
pickle.dump(items,open('samen_items.pkl','wb'))
b=build_tree(items,'Slot_v13_en_Lier_v3_op_basisplaat'); b.save(OUT+'/Samen/Slot_v13_en_Lier_v3_op_basisplaat.step')
with open(OUT+'/Samen/Onderdelenlijst_samen.csv','w',newline='') as fh:
    w=csv.writer(fh,delimiter=';'); w.writerow(['groep','onderdeel','staal'])
    for p,n,f,c in items: w.writerow(['/'.join(p),n,'ja' if tuple(c)==METAAL else ''])
print(len(lock),'slot', len(items),'samen')
# ---- losse onderdelen en printbestanden
M=pickle.load(open('out_meta.pkl','rb'))
for n in M['NEW']:
    s=cq.Shape.importBrep('out/%s.brep'%n); cq.exporters.export(cq.Workplane(obj=s),OUT+'/CAD_onderdelen/%s.step'%n)
PR={'pawl':None,'frame':None,'fork_L':None,'fork_R':None,'rope_housing':None,'touwveer_huls':None,'touwveer_deksel':None,'touwveer_stoter':None,'touwveer_hefboom':None}
for n in PR:
    s=cq.Shape.importBrep('out/%s.brep'%n)
    cq.exporters.export(cq.Workplane(obj=s),OUT+'/Printbestanden/%s.stl'%n,tolerance=0.01,angularTolerance=0.1)
    cq.exporters.export(cq.Workplane(obj=s),OUT+'/Printbestanden/%s.step'%n)
for n in ('palveer_bladveer_geprint_L','palveer_bladveer_geprint_R','touwveer_zigzag_geprint'):
    s=cq.Shape.importBrep('out/PRINT_%s.brep'%n)
    if n.startswith('palveer'): s=s.rotate(V(0,0,0),V(1,0,0),90 if n.endswith('L') else -90)   # plat op de zijkant
    else: s=s.rotate(V(0,0,0),V(1,0,0),90)
    bb=s.BoundingBox(); s=s.translate(V(-bb.xmin,-bb.ymin,-bb.zmin))
    cq.exporters.export(cq.Workplane(obj=s),OUT+'/Printbestanden/%s.stl'%n,tolerance=0.005,angularTolerance=0.05)
    cq.exporters.export(cq.Workplane(obj=s),OUT+'/Printbestanden/%s.step'%n)
print('klaar')
