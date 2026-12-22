import pickle, json, subprocess
it=pickle.load(open('v13_items.pkl','rb'))
def R(names_or_filter, views, floorz, tag):
    sel=[(f,c) for g,n,f,c in it if names_or_filter(n,g)]
    pickle.dump(sel,open('/tmp/r13_%s.pkl'%tag,'wb')); json.dump(views,open('/tmp/r13_%s.json'%tag,'w'))
    subprocess.run(['xvfb-run','-a','-s','-screen 0 2100x1500x24','python3','/home/claude/render/rgen.py','/tmp/r13_%s.pkl'%tag,'/tmp/r13_%s.json'%tag,str(floorz)],check=True,capture_output=True)
B='/home/claude/v13/lever/Beelden/'
R(lambda n,g: g[1]!='Voet', [{'f':(20,10,0),'p':(420,-520,330),'fn':B+'v13_overzicht.png'}], -117, 'a')
R(lambda n,g: n in ('hook','pawl','palveer_bladveer_geprint_L','palveer_bladveer_geprint_R','staal_pen_Q_D4x19,4','DIN6799_3,2_pen_Q_1','DIN6799_3,2_pen_Q_2','pen_pawlaanslag_d5','608-2RS_vangrol','staal_vangpen_schouderbout_d8x51_M6'),
  [{'f':(18,0,4),'p':(18-60,-150,70),'fn':B+'v13_pal_bladveren.png'},{'f':(18,0,4),'p':(18,-200,4),'par':26,'fn':B+'v13_pal_bladveren_zijaanzicht.png'}], -60, 'b')
R(lambda n,g: g[1]=='Rope_release' and n!='touwveer_deksel',
  [{'f':(-45,55,55),'p':(-45+120,55+260,55+110),'fn':B+'v13_touwveer_zigzag.png'}], -30, 'c')
R(lambda n,g: g[1] in ('Arm_block_fork',) and n!='arm_beam',
  [{'f':(0,0,10),'p':(-170,-190,90),'fn':B+'v13_vangpen_schouderbout.png'}], -20, 'd')
print('ok')
