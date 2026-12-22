# Testopstelling voor de liermotor (Bosch 058 DHP 24 V) met de echte lier v3.
# Assenstelsel zoals het slot: X naar de tafelrand, Y dwars, Z omhoog. Bovenkant tafel z = -134.
# De lier (motor, motorbok, trommel) staat op dezelfde plaats als op de basisplaat; het touw loopt naar een
# meetkatrol aan de tafelrand en hangt verticaal naar een emmer met gewichten.
import math, os, pickle, sys
import cadquery as cq
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
L = pickle.load(open('/home/claude/lier4/out/lier_meta.pkl', 'rb'))
K = pickle.load(open('/home/claude/lier3/lockmeta.pkl', 'rb'))
TAFEL = -134.0                      # bovenkant tafel = onderkant testplaat
PT = 18.0                           # testplaat multiplex 18 mm
X_RAND = 40.0                       # tafelrand en einde van de testplaat
VLOER = TAFEL - 750.0
XD, ZS, ROPE_Y = -170.0, -76.0, 44.0
rD = 20.0 + 1.5 + 0.05
PX, rP = 70.0, 19.6 + 1.5           # meetkatrol: as op x = 70
PZ = ZS - rD - rP                   # touw horizontaal: onderkant trommel = bovenkant katrol
DZ_K = PZ - (-95.0); DX_K = PX - (-98.0)   # verplaatsing van de grondkatrol-onderdelen van het slot

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cylY(d, ya, yb, x, z): return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, yb - ya, cq.Vector(x, ya, z), cq.Vector(0, 1, 0)))
def cylZ(d, za, zb, x, y): return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, zb - za, cq.Vector(x, y, za), cq.Vector(0, 0, 1)))
def hexZ(s, za, zb, x, y): return cq.Workplane("XY").polygon(6, s / math.cos(math.pi / 6)).extrude(zb - za).translate((x, y, za))

parts = []   # (groep, naam, workplane of shape, kleur, maakwijze)
def add(g, n, s, c, m): parts.append((g, n, s if isinstance(s, cq.Shape) else s.val(), c, m))
GRIJS, STAAL, MULTI, ORANJE, ZWART, GROEN, ROOD, BLAUW = (0.80, 0.80, 0.78), (0.62, 0.64, 0.67), (0.86, 0.74, 0.55), (0.92, 0.46, 0.07), (0.15, 0.15, 0.17), (0.20, 0.50, 0.25), (0.70, 0.20, 0.15), (0.25, 0.45, 0.75)

# ---- lier (ongewijzigd uit lier v3) ----
for m in L:
    if m['grp'] in ('Trommel', 'Motor', 'Motorbok'):
        add('Lier_v4/' + m['grp'], m['name'], cq.Shape.importBrep('/home/claude/lier4/' + m['file']), m['col'], m['maak'])

# ---- testplaat (multiplex 18 mm) ----
VOETBOUT = [(-226.0, -53.0), (-226.0, 4.0), (-190.0, -53.0), (-145.0, -53.0)]
KBOUT = [(8.0, 44.0), (32.0, 44.0), (20.0, 17.0), (20.0, 71.0)]
plaat = box(-270, X_RAND, -80, 90, TAFEL, TAFEL + PT).edges("|Z").fillet(8)
for x, y in VOETBOUT + KBOUT:
    plaat = plaat.cut(cylZ(6.6, TAFEL - 1, TAFEL + PT + 1, x, y)).cut(hexZ(10.4, TAFEL - 1, TAFEL + 6, x, y))
for x, y in ((-60, -65), (-60, -25), (-15, -65), (-15, -25)):   # schroeven meetbakje
    plaat = plaat.cut(cylZ(3.2, TAFEL - 1, TAFEL + PT + 1, x, y))
add('Testplaat', 'testplaat_multiplex_18', plaat, MULTI, 'gemaakt: multiplex 18 mm, gezaagd en geboord')

# ---- meetkatrol: zelfde katrol, 608 en bout als de grondkatrol van het slot, nieuwe geprinte steun ----
for i in (7, 18, 36, 37, 51, 52):
    m = K[i]; n = m['path'].split('/')[-1].replace('grondkatrol', 'meetkatrol').replace('_katrol', '_meetkatrol').replace('rope_pulley', 'katrolwiel_meetkatrol')
    s = cq.Shape.importBrep('/home/claude/lier3/' + m['file']).translate(cq.Vector(DX_K, 0, DZ_K))
    add('Meetkatrol', n, s, (m['col'] or (0.6, 0.6, 0.6, 1))[:3], 'zoals bij de grondkatrol van het slot')
top = TAFEL + PT
steun = box(0, X_RAND - 1, 10, 78, top, top + 8).edges('|Z').fillet(4)
for ya, yb in ((24.0, 37.0), (51.0, 64.0)):
    wang = (cq.Workplane("XZ").polyline([(0, top), (X_RAND + 0.5, top), (X_RAND + 0.5, PZ - 13), (PX + 14, PZ - 13), (PX + 14, PZ + 15), (0, PZ + 40)]).close()
            .extrude(-(yb - ya)).translate((0, ya, 0)))
    steun = steun.union(wang)
steun = steun.cut(cylY(8.4, 20, 70, PX, PZ))
_b = cq.Shape.importBrep('/home/claude/lier3/' + K[36]['file']).translate(cq.Vector(DX_K, 0, DZ_K))
_n = cq.Shape.importBrep('/home/claude/lier3/' + K[37]['file']).translate(cq.Vector(DX_K, 0, DZ_K))
_kop = _b.intersect(cylY(40, 0, 100, PX, PZ).cut(cylY(8.6, 0, 100, PX, PZ)).val()).BoundingBox()
_nb = _n.BoundingBox()
steun = steun.cut(cylY(16.0, _kop.ymin - 0.3, 70, PX, PZ))                       # verzinking voor de boutkop
steun = steun.cut(cq.Workplane("XZ").polygon(6, 13.4 / math.cos(math.pi / 6)).extrude(-(_nb.ymax + 0.3 - 20)).translate((PX, 20, PZ)))  # zeskant voor de moer
for x, y in KBOUT: steun = steun.cut(cylZ(6.6, top - 1, top + 30, x, y))
add('Meetkatrol', 'katrolsteun', steun, ORANJE, 'gemaakt: 3D-geprint PETG, 100 % rond de as')
for i, (x, y) in enumerate(KBOUT):
    add('Meetkatrol', 'ISO4762_M6x25_steun_%d' % (i + 1), cylZ(10, top + 8, top + 14, x, y).union(cylZ(6, top + 8 - 25, top + 8, x, y)), STAAL, 'gekocht')
    add('Meetkatrol', 'ISO4032_M6_steun_%d' % (i + 1), hexZ(10, TAFEL + 0.2, TAFEL + 5.4, x, y).cut(cylZ(6, TAFEL - 1, TAFEL + 7, x, y)), STAAL, 'gekocht')
for i, (x, y) in enumerate(VOETBOUT):
    pass   # bouten + moeren van de motorbok zitten al in Lier_v4/Motorbok

# ---- touw: windingen + horizontaal + verticaal naar de emmer ----
EMMER_TOP = -560.0
V = lambda x, z: cq.Vector(x, ROPE_Y, z)
xt = PX + rP
path = cq.Wire.assembleEdges([
    cq.Edge.makeLine(V(XD, ZS - rD), V(PX, PZ + rP)),
    cq.Edge.makeThreePointArc(V(PX, PZ + rP), V(PX + rP * math.cos(math.radians(45)), PZ + rP * math.sin(math.radians(45))), V(xt, PZ)),
    cq.Edge.makeLine(V(xt, PZ), V(xt, EMMER_TOP + 95))])
touw = cq.Solid.sweep(cq.Wire.makeCircle(1.5, V(XD, ZS - rD), cq.Vector(1, 0, 0)), [], path, transitionMode='round')
add('Touw_en_last', 'hijstouw_test', touw, (0.93, 0.89, 0.72), 'gekocht: touw Ø3')
w = None
for k in range(4):
    t = cq.Solid.makeTorus(rD, 1.5, cq.Vector(XD, ROPE_Y - 3.05 * (k + 1), ZS), cq.Vector(0, 1, 0))
    w = t if w is None else w.fuse(t)
add('Touw_en_last', 'hijstouw_op_trommel', w, (0.93, 0.89, 0.72), 'gekocht: touw Ø3')

# ---- S-haak, emmer, gewichten ----
haak = cq.Workplane(obj=cq.Solid.makeTorus(9, 2, cq.Vector(xt, ROPE_Y, EMMER_TOP + 86), cq.Vector(0, 1, 0))).union(
    cq.Workplane(obj=cq.Solid.makeTorus(9, 2, cq.Vector(xt, ROPE_Y, EMMER_TOP + 66), cq.Vector(0, 1, 0))))
add('Touw_en_last', 'S_haak', haak, STAAL, 'gekocht')
ED, EH = 150.0, 150.0
emmer = cylZ(ED, EMMER_TOP - EH, EMMER_TOP, xt, ROPE_Y).cut(cylZ(ED - 4, EMMER_TOP - EH + 3, EMMER_TOP + 1, xt, ROPE_Y))
hengsel = cq.Workplane(obj=cq.Solid.makeTorus(ED / 2, 2.0, cq.Vector(xt, ROPE_Y, EMMER_TOP), cq.Vector(1, 0, 0))).intersect(
    box(xt - 10, xt + 10, ROPE_Y - 100, ROPE_Y + 100, EMMER_TOP + 4, EMMER_TOP + 80))
add('Touw_en_last', 'emmer_5l', emmer, BLAUW, 'gekocht (of een emmer van thuis)')
add('Touw_en_last', 'hengsel_emmer', hengsel, STAAL, 'deel van de emmer')
for k in range(3):
    z0 = EMMER_TOP - EH + 3 + 22 * k
    add('Touw_en_last', 'gewicht_%d' % (k + 1), cylZ(120, z0, z0 + 20, xt, ROPE_Y).cut(cylZ(20, z0 - 1, z0 + 21, xt, ROPE_Y)), ZWART, 'gekocht of geleend: gewogen schijf')

# ---- meetlat en vangbak ----
lat_x, lat_y = xt + 220, ROPE_Y
add('Meten', 'meetlat_1m', box(lat_x - 1.5, lat_x + 1.5, lat_y - 15, lat_y + 15, VLOER + 15, VLOER + 1015), (0.95, 0.85, 0.20), 'gekocht: houten of aluminium lat met mm-verdeling')
latvoet = box(lat_x - 60, lat_x + 60, lat_y - 40, lat_y + 40, VLOER, VLOER + 15).cut(box(lat_x - 1.6, lat_x + 1.6, lat_y - 15.1, lat_y + 15.1, VLOER + 5, VLOER + 16))
add('Meten', 'voet_meetlat', latvoet, ORANJE, 'gemaakt: 3D-geprint PETG')
vang = box(xt - 150, xt + 150, ROPE_Y - 150, ROPE_Y + 150, VLOER, VLOER + 120).cut(box(xt - 140, xt + 140, ROPE_Y - 140, ROPE_Y + 140, VLOER + 10, VLOER + 121))
add('Meten', 'vangbak_met_schuim', vang, (0.70, 0.55, 0.35), 'doos met schuim, vangt de emmer op')
add('Meten', 'schuim_in_vangbak', box(xt - 139, xt + 139, ROPE_Y - 139, ROPE_Y + 139, VLOER + 10, VLOER + 80), (0.95, 0.93, 0.60), 'schuimrubber of oude kussens')

# ---- toerentalsensor: magneet op de rand van de koppelschijf, hallsensor eronder ----
y_s = 21.0 + 41.0 + 3.0                    # midden van de koppelschijf (YF + x_naaf1 + 3)
mag = cylZ(6.0, ZS - 28 - 2.0, ZS - 28 + 0.0, XD, y_s)
add('Meten', 'magneet_d6x2_op_koppelschijf', mag, (0.55, 0.55, 0.60), 'gekocht: neodymium, vastlijmen op de rand')
hall_h = box(XD - 12, XD + 12, y_s - 10, y_s + 12, top, top + 6).union(box(XD - 9, XD + 9, y_s - 3, y_s + 3, top + 6, ZS - 28 - 2.0 - 3.5))
hall_h = hall_h.cut(cylZ(3.2, top - 1, top + 7, XD - 8, y_s + 6)).cut(cylZ(3.2, top - 1, top + 7, XD + 8, y_s + 6))
add('Meten', 'houder_hallsensor', hall_h, ORANJE, 'gemaakt: 3D-geprint PETG')
add('Meten', 'hallsensor_A3144_print', box(XD - 7, XD + 7, y_s - 2.5, y_s + 2.5, ZS - 28 - 2.0 - 3.5, ZS - 28 - 2.0 - 2.5), GROEN, 'gekocht: hallsensor-module')

# ---- meetbakje met elektronica (plaatshouders) ----
bak = box(-68, -7, -73, -17, top, top + 25).cut(box(-65, -10, -70, -20, top + 3, top + 26))
for x, y in ((-60, -65), (-60, -25), (-15, -65), (-15, -25)): bak = bak.cut(cylZ(3.2, top - 1, top + 4, x, y))
add('Elektronica', 'meetbakje', bak, ORANJE, 'gemaakt: 3D-geprint PETG')
add('Elektronica', 'Arduino_Nano_33_IoT_plaatshouder', box(-62, -44, -66, -24, top + 4, top + 9), (0.10, 0.40, 0.60), 'heb je al')
add('Elektronica', 'ACS712_20A_plaatshouder', box(-40, -27, -66, -35, top + 4, top + 7), (0.70, 0.10, 0.10), 'gekocht')
add('Elektronica', 'zekeringhouder_5x20_plaatshouder', box(-24, -12, -66, -36, top + 4, top + 14), ZWART, 'gekocht: zekering 5 A traag')
add('Elektronica', 'voeding_24V_plaatshouder', box(-480, -320, 110, 210, TAFEL, TAFEL + 50), (0.55, 0.57, 0.60), 'van school of gekocht: 24 V, minstens 5 A')

# ---- tafel en lijmklemmen ----
add('Omgeving', 'tafelblad', box(-560, X_RAND, -250, 260, TAFEL - 25, TAFEL), (0.82, 0.82, 0.84), 'tafel van de klas')
for i, (x, y) in enumerate(((-540, -230), (X_RAND - 40, -230), (-540, 220), (X_RAND - 40, 220))):
    add('Omgeving', 'tafelpoot_%d' % (i + 1), box(x, x + 40, y, y + 40 - 10, VLOER, TAFEL - 25), (0.40, 0.40, 0.42), 'tafel van de klas')
for i, y in enumerate((-66.0, 85.0)):
    kl = (box(X_RAND + 6, X_RAND + 16, y - 6, y + 6, TAFEL - 45, top + 10)
          .union(box(5, X_RAND + 16, y - 6, y + 6, top, top + 10))
          .union(box(5, X_RAND + 16, y - 6, y + 6, TAFEL - 45, TAFEL - 25)))
    add('Omgeving', 'lijmklem_%d' % (i + 1), kl, (0.85, 0.15, 0.15), 'van school')

# ---- wegschrijven ----
meta = []
for i, (g, n, s, c, m) in enumerate(parts):
    f = os.path.join(OUT, 't%03d.brep' % i); s.exportBrep(f)
    meta.append(dict(grp=g, name=n, file=f, col=c, maak=m, vol=s.Volume()))
pickle.dump(meta, open(os.path.join(OUT, 'test_meta.pkl'), 'wb'))
cq.exporters.export(cq.Workplane(obj=steun.val()).translate((0, 0, -top)), os.path.join(OUT, 'katrolsteun.stl'), tolerance=0.02, angularTolerance=0.1)
cq.exporters.export(cq.Workplane(obj=steun.val()).translate((0, 0, -top)), os.path.join(OUT, 'katrolsteun.step'))
for n, s in (('houder_hallsensor', hall_h), ('meetbakje', bak), ('voet_meetlat', latvoet)):
    z0 = s.val().BoundingBox().zmin
    cq.exporters.export(s.translate((0, 0, -z0)), os.path.join(OUT, n + '.stl'), tolerance=0.02, angularTolerance=0.1)
cq.exporters.export(plaat.translate((0, 0, -TAFEL)).section(9.0), os.path.join(OUT, 'testplaat_boorpatroon.dxf'))
print(len(parts), 'onderdelen; touw horizontaal op z =', round(PZ + rP, 2), 'katrol as', (PX, round(PZ, 2)), 'touw verticaal op x =', round(xt, 1), 'valhoogte tot vangbak', round(EMMER_TOP - EH - (VLOER + 120), 0))
