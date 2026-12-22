import cadquery as cq, pickle, sys, itertools
items=pickle.load(open(sys.argv[1],'rb')); focus=set(sys.argv[2].split(',')) if len(sys.argv)>2 and sys.argv[2] else None
sh=[(n,cq.Shape.importBrep(f)) for g,n,f,c in items]
bbs=[s.BoundingBox() for n,s in sh]
def ov(a,b,t=0.0): return a.xmin<b.xmax-t and b.xmin<a.xmax-t and a.ymin<b.ymax-t and b.ymin<a.ymax-t and a.zmin<b.zmax-t and b.zmin<a.zmax-t
res=[]
for i,j in itertools.combinations(range(len(sh)),2):
    if focus and not (sh[i][0] in focus or sh[j][0] in focus): continue
    if not ov(bbs[i],bbs[j]): continue
    try: v=sh[i][1].intersect(sh[j][1]).Volume()
    except Exception as e: v=-1
    if v>0.01 or v<0: res.append((round(v,2),sh[i][0],sh[j][0]))
for r in sorted(res,reverse=True): print(r)
print('paren met overlap:',len(res))
