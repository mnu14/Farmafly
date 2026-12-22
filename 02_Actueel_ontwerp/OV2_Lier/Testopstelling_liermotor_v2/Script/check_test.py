import pickle, cadquery as cq, itertools
M=pickle.load(open('out/test_meta.pkl','rb'))
S=[(m['grp']+'/'+m['name'],cq.Shape.importBrep(m['file'])) for m in M]
for n,s in S:
    if not s.isValid() or s.Volume()<=0: print('ONGELDIG',n)
for (n1,s1),(n2,s2) in itertools.combinations(S,2):
    A=s1.BoundingBox();B=s2.BoundingBox()
    if A.xmin<B.xmax-0.01 and B.xmin<A.xmax-0.01 and A.ymin<B.ymax-0.01 and B.ymin<A.ymax-0.01 and A.zmin<B.zmax-0.01 and B.zmin<A.zmax-0.01:
        v=s1.intersect(s2).Volume()
        if v>0.01: print('OVERLAP',n1,n2,round(v,2))
print('klaar',len(S))
