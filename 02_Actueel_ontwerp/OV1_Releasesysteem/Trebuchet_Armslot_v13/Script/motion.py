import cadquery as cq, pickle
items={n:cq.Shape.importBrep(f) for g,n,f,c in pickle.load(open('v13_items.pkl','rb'))}
Y=cq.Vector(0,1,0)
def hits(mov, fixed, ang, c, axis=Y):
    out=[]
    for a in ang:
        for mn in mov:
            m=items[mn].rotate(c,c+axis,a)
            for fn in fixed:
                v=m.intersect(items[fn]).Volume()
                if v>0.05: out.append((a,mn,fn,round(v,2)))
    return out
# 1 pal klapt weg (staart omhoog = negatieve hoek rond +y)
Q=cq.Vector(18,0,16)
r=hits(['pawl'],['hook','staal_pen_Q_D4x19,4','frame','DIN6799_3,2_pen_Q_1','DIN6799_3,2_pen_Q_2','608-2RS_vangrol','staal_vangpen_schouderbout_d8x51_M6'],[-10,-25,-40,-55,-70,-75],Q)
print('pal:',[x for x in r if x[2]!='staal_pen_Q_D4x19,4'][:12])
# nok en bladveer: hoek waar de nok de lat raakt (vervormd model, enkel ter info)
# 2 haak opent 0..31 graden rond P1 met alles wat erop zit
P1=cq.Vector(8,0,-30)
mov=['hook','pawl','staal_pen_Q_D4x19,4','DIN6799_3,2_pen_Q_1','DIN6799_3,2_pen_Q_2','palveer_bladveer_geprint_L','palveer_bladveer_geprint_R']
r=hits(mov,['frame'],[5,10,15,20,25,30,31],P1)
print('haak:',r[:20])
# 3 touw-sear + hefboom draaien 0..19 graden (tab omhoog = negatieve hoek rond +y)
T=cq.Vector(-38.5,0,60)
r=hits(['touwveer_hefboom','rope_sear'],['touwveer_huls','touwveer_deksel','rope_housing','borgclip_touwsear_as','pen_touwsear_aanslag_d4','borgclip_touwsear_aanslag'],[-5,-10,-15,-19],T)
print('touw-sear:',r[:20])
