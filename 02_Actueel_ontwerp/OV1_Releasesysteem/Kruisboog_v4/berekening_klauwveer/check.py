import cadquery as cq, glob, os, numpy as np, json
V=cq.Vector
SRC='/mnt/user-data/uploads/GIP/05_Kruisboog/Kruisboog_release_v3/CAD_onderdelen/'
N=lambda n: cq.importers.importStep('out/CAD_onderdelen/'+n+'.step').val()
huis,stoter,veer=N('klauwveer_huls'),N('klauwveer_stoter'),N('klauwveer_zigzag_geprint')
old={os.path.basename(f)[:-5]:cq.importers.importStep(f).val() for f in sorted(glob.glob(SRC+'*.step')) if not os.path.basename(f).startswith('ISO')}
def vol(a,b):
    try: return a.intersect(b).Volume()
    except Exception as e: return -1
print('--- overlap nieuwe delen met de rest (mm3), vergrendeld')
for n,s in old.items():
    if n in ('klauwveer_huls','klauwveer_stoter','drukveer_klauw_6x40'): continue
    bb=s.BoundingBox()
    if bb.xmin>0 or bb.zmax<-60: continue
    v=[vol(x,s) for x in (huis,stoter,veer)]
    print('  %-22s huis %.3f stoter %.3f veer %.3f'%(n,*v))
print('onderling: huis-stoter %.3f huis-veer %.3f stoter-veer %.3f'%(vol(huis,stoter),vol(huis,veer),vol(stoter,veer)))
# oude huls vs nieuwe: is er nieuw volume buiten de oude omhullende?
oh=old['klauwveer_huls']; extra=huis.cut(oh); bb=extra.BoundingBox()
print('nieuw volume buiten oude huls: %.0f mm3, x[%.1f,%.1f] z[%.1f,%.1f]'%(extra.Volume(),bb.xmin,bb.xmax,bb.zmin,bb.zmax))
# kinematica: klauw draait, stoter volgt
kl=old['klauw']; ost=old['klauwveer_stoter']
def follow(st,ang):
    k=kl.rotate(V(0,0,0),V(0,1,0),ang)
    lo,hi=-3.0,22.0
    for i in range(22):
        mid=(lo+hi)/2
        if vol(st.translate(V(0,0,mid)),k)>1e-4: hi=mid   # botst -> lager
        else: lo=mid
    return lo
print('--- stoterhoogte (mm boven rust) waarbij de stoter de hiel net raakt: oud / nieuw; overlap klauw-huis')
for a in (-2.1,0,5,15,30,45,60):
    k=kl.rotate(V(0,0,0),V(0,1,0),a)
    print('  klauw %5.1f gr: oud %6.2f  nieuw %6.2f   klauw-huis oud %.3f nieuw %.3f'%(a,follow(ost,a),follow(stoter,a),vol(k,oh),vol(k,huis)))
