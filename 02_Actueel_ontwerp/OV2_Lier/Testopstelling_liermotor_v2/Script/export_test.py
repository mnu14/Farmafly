import pickle, cadquery as cq, csv
from collections import OrderedDict
M=pickle.load(open('out/test_meta.pkl','rb'))
METAAL=(0.70,0.72,0.75); PRINTPEN=(0.93,0.91,0.84)
def metaal(n): return any(k in n for k in ('ISO','DIN','608','staal','stelring','sluitring','moer_','motor_Bosch','motoras','S_haak','hengsel','gewicht'))
for m in M:
    if metaal(m['name']): m['col']=METAAL
    elif m['name'].startswith('spacer'): m['col']=PRINTPEN
tree=OrderedDict()
for m in M:
    p=tuple(m['grp'].split('/'))
    for k in range(1,len(p)+1): tree.setdefault(p[:k],[])
    tree[p].append(m)
def build(key):
    a=cq.Assembly(name=key[-1])
    for m in tree[key]: a.add(cq.Shape.importBrep(m['file']),name=m['name'],color=cq.Color(*m['col'],1.0))
    for k in tree:
        if len(k)==len(key)+1 and k[:len(key)]==key: a.add(build(k))
    return a
top=cq.Assembly(name='Testopstelling_liermotor_v2')
for k in tree:
    if len(k)==1: top.add(build(k))
top.save('out/Testopstelling_liermotor_v2.step')
with open('out/Onderdelenlijst_testopstelling.csv','w',newline='') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['groep','onderdeel','maakwijze'])
    for m in M: w.writerow([m['grp'],m['name'],m['maak']])
print('ok')
