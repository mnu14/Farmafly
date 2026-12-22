# voert alleen de wijziging van rev. B uit (zelfde code als in build_v13.py), zonder de rest opnieuw te bouwen
import cadquery as cq, pickle
V=cq.Vector
K=pickle.load(open('/home/claude/lier3/lockmeta.pkl','rb'))
def S(i): return cq.Shape.importBrep('/home/claude/lier3/'+K[i]['file'])
def box(x0,x1,y0,y1,z0,z1): return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
old=S(3); tp=old.cut(box(-12.0,-9.5,37.0,51.0,17.0,31.0)).clean()
assert tp.isValid() and len(tp.Solids())==1
print('trip_post oud V=%.1f nieuw V=%.1f weg %.1f mm3'%(old.Volume(),tp.Volume(),old.Volume()-tp.Volume()))
b=tp.BoundingBox(); print('bb',round(b.xmin,2),round(b.xmax,2),round(b.ymin,2),round(b.ymax,2),round(b.zmin,2),round(b.zmax,2))
tp.exportBrep('out/trip_post.brep')
M=pickle.load(open('out_meta.pkl','rb')); M['NEW']['trip_post']=('Lock_frame',K[3]['col'][:3]); pickle.dump(M,open('out_meta.pkl','wb'))
# controle: vork zakt
rh=cq.Shape.importBrep('out/rope_housing.brep')
for dz in range(0,152,2):
    v=rh.translate(V(0,0,dz)).intersect(tp).Volume()
    if v>0.001: print('BOTSING',dz,v)
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
dm=min(BRepExtrema_DistShapeShape(rh.translate(V(0,0,dz)).wrapped,tp.wrapped).Value() for dz in range(10,44,2))
print('kleinste afstand touwhuis-trip_post tijdens het zakken: %.2f mm'%dm)
