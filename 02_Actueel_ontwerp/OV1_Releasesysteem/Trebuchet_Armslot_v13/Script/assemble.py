import cadquery as cq, pickle
K=pickle.load(open('/home/claude/lier3/lockmeta.pkl','rb')); M=pickle.load(open('out_meta.pkl','rb'))
NEW=M['NEW']
REMOVE={'pawl_spring_printed_L','pawl_spring_printed_R','rope_spring_printed','pen_pawlas_d4','staal_vangpen_8x60'}
METAAL=(0.70,0.72,0.75); PRINTPEN=(0.93,0.91,0.84)
def is_metal(n):
    return any(n.startswith(p) for p in ('ISO','DIN','608','staal','striker','plunger','inzetmoer')) or n=='solenoid'
items=[]   # (groeppad, naam, brep, kleur)
done=set()
for m in K:
    segs=m['path'].strip('/').split('/'); n=segs[-1]
    if n in REMOVE: continue
    if '/Voet/' in m['path']: grp=segs[:-1]
    else: grp=segs[:-1]
    if n in NEW:
        f='/home/claude/v13/out/%s.brep'%n; c=NEW[n][1]; done.add(n)
    else:
        f='/home/claude/lier3/'+m['file']; c=(m['col'] or (0.5,0.5,0.5,1))[:3]
    if is_metal(n): c=METAAL
    elif n.startswith('pen_') or n.startswith('spacer'): c=PRINTPEN
    items.append((['Trebuchet_arm_lock']+grp[1:],n,f,tuple(c)))
for n,(g,c) in NEW.items():
    if n in done: continue
    items.append((['Trebuchet_arm_lock',g],n,'/home/claude/v13/out/%s.brep'%n,METAAL if is_metal(n) else tuple(c)))
pickle.dump(items,open('v13_items.pkl','wb'))
print(len(items),'onderdelen')
