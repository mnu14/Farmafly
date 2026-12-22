# Lier v4 (= v3 met geprinte schroefveer, penhuis 10 mm langer, boring 12,4). Armslot: v13. Assenstelsel = dat van Trebuchet_Armslot_v12_Assemblage.step (mm).
# X = naar het slot toe, Y = dwars, Z = omhoog. Vloer (onderkant voet) Z = -134.
# Trommeldelen = Liertrommel v2 (zelfde maten), nu met motor, motorbok, lierplaat, bouten, veer en hijstouw.
import math, os, sys, pickle, csv
import cadquery as cq

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
os.makedirs(OUT, exist_ok=True)

# ================= Liertrommel (maten van v2, ongewijzigd) =================
KEGEL_ONDER, KEGEL_BOVEN, KEGEL_H, PERS = 8.0, 7.0, 10.0, 0.2   # NOG TE METEN
DRAAD_GAT, MOER_ZIT, UITSPARING = 6.5, 3.0, 15.0
NAAF_D, SCHOUDER_D, SCHOUDER_T = 24.0, 30.0, 4.0
TROM_KERN_D, FLENS_D, FLENS_T, KERN_L = 40.0, 56.0, 3.0, 30.0
SPELING_AX = 0.5
BORING = NAAF_D + 0.5
PCD_R, PEN_D, GAT_D, GAT_DIEP = 16.0, 5.0, 5.6, 7.0
SCHIJF_D, SCHIJF_T = 56.0, 6.0
HUIS_D, HUIS_BI, HUIS_L, KOP_T = 18.0, 12.4, 45.0, 11.0   # v4: langer en wijder voor de geprinte veer   # v3: kop 11 dik (v2: 28 / 4), zodat de dwarspen niet in de veer zit
SLEUF_B, SLEUF_D = 2.4, 9.0
PEN_HOEK = 60.0
SCHR_R, SCHR_N = 9.75, 3

# ================= plaats van de lier tegenover het slot =================
XD, YF, ZS = -170.0, 21.0, -76.0     # as van de motor; YF = begin van de kegel (voorkant naaf)
VLOER = -134.0
ROPE_Y = 44.0                         # vlak van de grondkatrol
ROPE_R = 1.5                          # hijstouw Ø3
WAND = 8.0                            # dikte van de staande wand van de motorbok
VOET_T = 8.0                          # dikte van de voet van de motorbok
PLAAT_T = 18.0                        # lierplaat: 3 lagen MDF van 6 mm (zoals de voet van het slot)

x0 = 0.0
x_trom0 = SCHOUDER_T + SPELING_AX
x_trom1 = x_trom0 + 2 * FLENS_T + KERN_L
x_naaf1 = x_trom1 + SPELING_AX
x_schijf1 = x_naaf1 + SCHIJF_T
x_kop1 = x_schijf1 + HUIS_L
pa = math.radians(PEN_HOEK); PY, PZ = PCD_R * math.cos(pa), PCD_R * math.sin(pa)

def cylX(d, xa, xb, y=0.0, z=0.0):
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, xb - xa, cq.Vector(xa, y, z), cq.Vector(1, 0, 0)))
def cylY(d, ya, yb, x=0.0, z=0.0):
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, yb - ya, cq.Vector(x, ya, z), cq.Vector(0, 1, 0)))
def cylZ(d, za, zb, x=0.0, y=0.0):
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, zb - za, cq.Vector(x, y, za), cq.Vector(0, 0, 1)))
def box(x0_, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0_, y1 - y0, z1 - z0, centered=False).translate((x0_, y0, z0))
def hexZ(s, za, zb, x, y):   # zeskant (sleutelwijdte s) langs Z
    return cq.Workplane("XY").polygon(6, s / math.cos(math.pi / 6)).extrude(zb - za).translate((x, y, za))
def hexX(s, xa, xb):
    return cq.Workplane("YZ").polygon(6, s / math.cos(math.pi / 6)).extrude(xb - xa).translate((xa, 0, 0))

def T(w):  # asstelsel van de motoras (X langs de as) -> assenstelsel van het slot
    return w.rotate((0, 0, 0), (0, 0, 1), 90).translate((XD, YF, ZS))

# ---------- naaf ----------
naaf = cylX(SCHOUDER_D, x0, SCHOUDER_T).union(cylX(NAAF_D, SCHOUDER_T, x_naaf1))
kegel = cq.Workplane(obj=cq.Solid.makeCone((KEGEL_ONDER - PERS) / 2, (KEGEL_BOVEN - PERS) / 2, KEGEL_H, cq.Vector(x0 - 0.01, 0, 0), cq.Vector(1, 0, 0)))
naaf = naaf.cut(kegel).cut(cylX(DRAAD_GAT, x0, x_naaf1 + 1)).cut(cylX(UITSPARING, KEGEL_H + MOER_ZIT, x_naaf1 + 1))
for k in range(SCHR_N):
    a = math.radians(360 / SCHR_N * k)
    naaf = naaf.cut(cylX(2.5, x_naaf1 - 10, x_naaf1 + 1, SCHR_R * math.cos(a), SCHR_R * math.sin(a)))
# ---------- trommel ----------
trom = (cylX(FLENS_D, x_trom0, x_trom0 + FLENS_T).union(cylX(TROM_KERN_D, x_trom0 + FLENS_T, x_trom1 - FLENS_T))
        .union(cylX(FLENS_D, x_trom1 - FLENS_T, x_trom1)))
trom = trom.cut(cylX(BORING, x_trom0 - 1, x_trom1 + 1))
for k in range(6):
    a = pa + math.radians(60 * k)
    trom = trom.cut(cylX(GAT_D, x_trom1 - GAT_DIEP, x_trom1 + 1, PCD_R * math.cos(a), PCD_R * math.sin(a)))
trom = trom.cut(cylX(3.5, x_trom0 - 1, x_trom0 + FLENS_T + 1, 0, TROM_KERN_D / 2 + 2.2))
# ---------- koppelschijf met penhuis ----------
schijf = cylX(SCHIJF_D, x_naaf1, x_schijf1).union(cylX(HUIS_D, x_schijf1, x_schijf1 + HUIS_L, PY, PZ))
schijf = schijf.cut(cylX(HUIS_BI, x_schijf1, x_schijf1 + HUIS_L - KOP_T, PY, PZ))
schijf = schijf.cut(cylX(PEN_D + 0.4, x_naaf1 - 1, x_kop1 + 1, PY, PZ))
schijf = schijf.cut(cq.Workplane("XY").box(SLEUF_D * 2, HUIS_D + 2, SLEUF_B).translate((x_kop1, PY, PZ)))
for k in range(SCHR_N):
    a = math.radians(360 / SCHR_N * k)
    schijf = schijf.cut(cylX(3.4, x_naaf1 - 1, x_schijf1 + 1, SCHR_R * math.cos(a), SCHR_R * math.sin(a)))
schijf = schijf.cut(cylX(UITSPARING, x_naaf1 - 1, x_schijf1 + 1))
# ---------- pen, stelring, dwarspen, knop ----------
tip = x_trom1 - GAT_DIEP + 1.0
pen_eind = x_kop1 + 12.0
x_dwars = x_kop1 - SLEUF_D + 1.0
dwars = cq.Workplane(obj=cq.Solid.makeCylinder(1.0, 12.0, cq.Vector(x_dwars, PY - 6.0, PZ), cq.Vector(0, 1, 0)))
pen = cylX(PEN_D, tip, pen_eind, PY, PZ).cut(dwars)
stelring = cylX(10.0, x_schijf1 + 0.5, x_schijf1 + 6.5, PY, PZ).cut(cylX(PEN_D, x_schijf1, x_schijf1 + 7, PY, PZ))
knop = cylX(16.0, x_kop1 + 2.0, pen_eind, PY, PZ).cut(cylX(PEN_D, x_kop1 + 1, pen_eind + 1, PY, PZ))
# ---------- v4: geprinte schroefveer (rechthoekige draad 2,5 x 1,2, 10 windingen, gesloten einden) ----------
v0, v1 = x_schijf1 + 6.5, x_kop1 - KOP_T
VRI, VRU, VC, VN = 3.5, 6.0, 1.2, 10
VRING = 1.6
def schroefveer(L):
    h = L - 3 * VC
    hel = cq.Wire.makeHelix(h / VN, h, (VRI + VRU) / 2)
    prof = cq.Wire.makePolygon([cq.Vector(VRI, 0, -VC / 2), cq.Vector(VRU, 0, -VC / 2), cq.Vector(VRU, 0, VC / 2), cq.Vector(VRI, 0, VC / 2)], close=True)
    sp = cq.Solid.sweep(prof, [], hel, isFrenet=True).translate(cq.Vector(0, 0, 1.5 * VC))
    # rev. B: eindringen VRING = 1,6 mm (was 1,2). Ze zitten 0,4 mm in de eerste en de laatste winding, zodat ring en veer
    # echt aan elkaar vastzitten (bij 1,2 mm raakten ze elkaar alleen op een lijn). De windingen zelf zijn niet veranderd.
    # de naad van de ring 90 graden gedraaid: anders valt ze samen met het begin van de winding en mislukt de samenvoeging
    ring = lambda z0: cq.Solid.makeCylinder(VRU, VRING, cq.Vector(0, 0, z0)).cut(cq.Solid.makeCylinder(VRI, VRING, cq.Vector(0, 0, z0))).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90)
    r0, r1 = ring(0), ring(L - VRING)
    verwacht = sp.Volume() + r0.Volume() + r1.Volume() - sp.intersect(r0).Volume() - sp.intersect(r1).Volume()
    res = sp.fuse(r0).fuse(r1).clean()
    if not res.isValid(): res = res.fix()
    assert len(res.Solids()) == 1 and abs(res.Volume() - verwacht) < 0.5, (len(res.Solids()), res.Volume(), verwacht)
    return res
veer_s = schroefveer(v1 - v0)
veer = cq.Workplane(obj=veer_s).rotate((0, 0, 0), (0, 1, 0), 90).translate((v0, PY, PZ))
# ---------- NIEUW: moer M6 + sluitring op de kegel, 3 x M3 x 12 bolkop ----------
ring_m6 = cylX(12.0, KEGEL_H + MOER_ZIT, KEGEL_H + MOER_ZIT + 1.6).cut(cylX(6.4, 0, 30))
moer_m6 = hexX(10.0, KEGEL_H + MOER_ZIT + 1.6, KEGEL_H + MOER_ZIT + 1.6 + 5.2).cut(cylX(6.0, 0, 40))
m3 = []
for k in range(SCHR_N):
    a = math.radians(360 / SCHR_N * k); y, z = SCHR_R * math.cos(a), SCHR_R * math.sin(a)
    m3.append(cylX(5.5, x_schijf1, x_schijf1 + 3.0, y, z).union(cylX(2.5, x_schijf1 - 12.0, x_schijf1, y, z)))

# ================= motor (plaatshouder) =================
# kegelas + draad M6 (deel van de motor), naaf zit erop geperst
as_kegel = cq.Workplane(obj=cq.Solid.makeCone(KEGEL_ONDER / 2, KEGEL_BOVEN / 2, KEGEL_H, cq.Vector(0, 0, 0), cq.Vector(1, 0, 0)))
as_draad = cylX(6.0, KEGEL_H, KEGEL_H + MOER_ZIT + 1.6 + 5.2 + 1.2)
naafbus = cylX(24.0, -WAND - 1.0, 0.0)            # lagerbus van het wormwiel, door de wand
motoras = T(as_kegel.union(as_draad))
y_huis1 = YF - 1.0 - WAND                         # voorkant van de tandwielkast = achterkant van de wand
huis = box(XD - 28, XD + 28, y_huis1 - 55, y_huis1, ZS - 30, ZS + 40).edges("|Y").fillet(8)
huis = huis.union(T(naafbus))
BOUT_R, BOUT_HOEK = 22.0, (90, 210, 330)
def bout_pos(h):
    a = math.radians(h); return XD + BOUT_R * math.cos(a), ZS + BOUT_R * math.sin(a)
for h in BOUT_HOEK:
    bx, bz = bout_pos(h); huis = huis.cut(cylY(6.0, y_huis1 - 10, y_huis1 + 1, bx, bz))
spoel = cylZ(58.0, ZS + 40, ZS + 145, XD, y_huis1 - 30.0).union(cylZ(46.0, ZS + 145, ZS + 155, XD, y_huis1 - 30.0))
stekker = box(XD - 40, XD - 28, y_huis1 - 40, y_huis1 - 15, ZS + 10, ZS + 34)
motor = huis.union(spoel).union(stekker)

# ================= motorbok (geprint) =================
XB0, XB1 = -240.0, -137.0
y_w0, y_w1 = y_huis1, y_huis1 + WAND
z_v0, z_v1 = VLOER + PLAAT_T, VLOER + PLAAT_T + VOET_T
wand = box(XB0, XB1, y_w0, y_w1, z_v0, ZS + 45)
voet = box(XB0, XB1, -62.0, y_w1, z_v0, z_v1)
rib = (cq.Workplane("YZ").polyline([(y_w0, z_v1), (y_w0, ZS + 45), (-62.0, z_v1)]).close().extrude(7.0).translate((XB0, 0, 0)))
bok = wand.union(voet).union(rib)
bok = bok.cut(cylY(28.0, y_w0 - 1, y_w1 + 1, XD, ZS))                  # doorgang van de lagerbus
for h in BOUT_HOEK:                                                      # 3 radiale sleuven (gatenpatroon van de motor nog te meten)
    a = math.radians(h)
    for r in (18.0, 26.0):
        bok = bok.cut(cylY(6.5, y_w0 - 1, y_w1 + 1, XD + r * math.cos(a), ZS + r * math.sin(a)))
    sl = (cq.Workplane("XZ").rect(8.0, 6.5).extrude(-(WAND + 2)).translate((XD + 22 * math.cos(a), y_w0 - 1, ZS + 22 * math.sin(a)))
          .rotate((XD + 22 * math.cos(a), 0, ZS + 22 * math.sin(a)), (XD + 22 * math.cos(a), 1, ZS + 22 * math.sin(a)), -h))
    bok = bok.cut(sl)
VOETBOUT = [(-226.0, -53.0), (-226.0, 4.0), (-190.0, -53.0), (-145.0, -53.0)]
for bx, by in VOETBOUT:
    bok = bok.cut(cylZ(6.5, z_v0 - 1, z_v1 + 1, bx, by))
# bouten motor: DIN 7984 M6 x 16 (lage kop, past tussen wand en trommel)
mbouten = []
for h in BOUT_HOEK:
    bx, bz = bout_pos(h)
    mbouten.append(cylY(10.0, y_w1, y_w1 + 3.5, bx, bz).union(cylY(6.0, y_w1 - 16.0, y_w1, bx, bz)))

# ================= lierplaat (3 lagen MDF, gelaserd) =================
LP = (-250.0, -137.0, -72.0, 24.0)
lagen = []
for i, (za, naam) in enumerate(((VLOER + 12, 'lierplaat_L1_boven'), (VLOER + 6, 'lierplaat_L2'), (VLOER, 'lierplaat_L3_onder'))):
    l = box(LP[0], LP[1], LP[2], LP[3], za, za + 6).edges("|Z").fillet(8)
    for bx, by in VOETBOUT:
        l = l.cut(cylZ(6.6, za - 1, za + 7, bx, by))
        if i == 2:
            l = l.cut(hexZ(10.4, za - 1, za + 7, bx, by))       # zeskant voor de moer onderaan
    for cx, cy in ((-243, -65), (-243, 17), (-144, -65), (-144, 17)):   # 4 gaten om de plaat vast te schroeven
        l = l.cut(cylZ(5.0, za - 1, za + 7, cx, cy))
    lagen.append((naam, l))
vbouten, vmoeren = [], []
for bx, by in VOETBOUT:
    vbouten.append(cylZ(10.0, z_v1, z_v1 + 6.0, bx, by).union(cylZ(6.0, z_v1 - 25.0, z_v1, bx, by)))
    vmoeren.append(hexZ(10.0, VLOER + 0.2, VLOER + 5.4, bx, by).cut(cylZ(6.0, VLOER - 1, VLOER + 7, bx, by)))

# ================= hijstouw (Ø3) =================
cD = (XD, ZS); rD = TROM_KERN_D / 2 + ROPE_R + 0.05
cP = (-98.0, -95.0); rP = 19.6 + ROPE_R
def ext_tangent_below(c1, r1, c2, r2):
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]; L = math.hypot(dx, dz)
    phi = math.atan2(dz, dx); a = math.acos((r1 - r2) / L)
    ang = phi - a                    # normaal naar de raakpunten (onder de lijn tussen de middelpunten)
    n = (math.cos(ang), math.sin(ang))
    return (c1[0] + r1 * n[0], c1[1] + r1 * n[1]), (c2[0] + r2 * n[0], c2[1] + r2 * n[1]), ang
p1, p2, angB = ext_tangent_below(cD, rD, cP, rP)
RING = (-75.0, -26.0)                                    # onder de touwring van het touwlos
dx, dz = RING[0] - cP[0], RING[1] - cP[1]; Lr = math.hypot(dx, dz)
angR = math.atan2(dz, dx) - math.acos(rP / Lr)           # raakpunt rechts op de katrol
q = (cP[0] + rP * math.cos(angR), cP[1] + rP * math.sin(angR))
mid = (angB + angR) / 2 if angR > angB else (angB + angR + 2 * math.pi) / 2
qm = (cP[0] + rP * math.cos(mid), cP[1] + rP * math.sin(mid))
V = lambda p: cq.Vector(p[0], ROPE_Y, p[1])
path = cq.Wire.assembleEdges([cq.Edge.makeLine(V(p1), V(p2)), cq.Edge.makeThreePointArc(V(p2), V(qm), V(q)), cq.Edge.makeLine(V(q), V(RING))])
d0 = (V(p2) - V(p1)).normalized()
prof = cq.Wire.makeCircle(ROPE_R, V(p1), d0)
touw = cq.Workplane(obj=cq.Solid.sweep(prof, [], path, transitionMode='round'))
wikkel = []
for k in range(4):   # 4 windingen naast de vrije tak
    y = ROPE_Y - 3.05 * (k + 1)
    wikkel.append(cq.Workplane(obj=cq.Solid.makeTorus(rD, ROPE_R, cq.Vector(XD, y, ZS), cq.Vector(0, 1, 0))))
touw_op_trommel = wikkel[0]
for w in wikkel[1:]: touw_op_trommel = touw_op_trommel.union(w)

# ================= alles samen =================
GROEN, GRIJS, ROOD, STAAL, MDF = (0.30, 0.65, 0.35), (0.85, 0.85, 0.82), (0.70, 0.20, 0.15), (0.62, 0.64, 0.67), (0.80, 0.66, 0.46)
MOTOR, TOUWK, ORANJE = (0.20, 0.22, 0.26), (0.93, 0.89, 0.72), (0.92, 0.46, 0.07)
parts = [  # (groep, naam, vorm, kleur, maakwijze)
    ('Trommel', 'naaf_kegel_M6_TE_METEN', T(naaf), GROEN, 'gemaakt: 3D-geprint PETG'),
    ('Trommel', 'trommel', T(trom), GRIJS, 'gemaakt: 3D-geprint PETG'),
    ('Trommel', 'koppelschijf_met_penhuis', T(schijf), GROEN, 'gemaakt: 3D-geprint PETG'),
    ('Trommel', 'knop', T(knop), ROOD, 'gemaakt: 3D-geprint PETG'),
    ('Trommel', 'pen_d5x69,5_staal', T(pen), STAAL, 'gemaakt: staal, op school'),
    ('Trommel', 'dwarspen_d2x12_staal', T(dwars), STAAL, 'gemaakt: staal, op school'),
    ('Trommel', 'stelring_d5_DIN705', T(stelring), STAAL, 'gekocht'),
    ('Trommel', 'drukveer_geprint_schroefveer', T(veer), (0.86, 0.16, 0.24), 'gemaakt: 3D-geprint PETG'),
    ('Trommel', 'sluitring_M6', T(ring_m6), STAAL, 'van de motor'),
    ('Trommel', 'moer_M6', T(moer_m6), STAAL, 'van de motor'),
] + [('Trommel', 'ISO7380_M3x12_%d' % (i + 1), T(s), STAAL, 'gekocht') for i, s in enumerate(m3)] + [
    ('Motor', 'motor_Bosch_058DHP_24V_plaatshouder', motor, MOTOR, 'heb je al (vorm is een plaatshouder)'),
    ('Motor', 'motoras_kegel_M6_plaatshouder', motoras, STAAL, 'deel van de motor'),
    ('Motorbok', 'motorbok', bok, ORANJE, 'gemaakt: 3D-geprint PETG'),
] + [('Motorbok', 'DIN7984_M6x16_motor_%d' % (i + 1), s, STAAL, 'gekocht') for i, s in enumerate(mbouten)] + [
    ('Motorbok', 'ISO4762_M6x25_voet_%d' % (i + 1), s, STAAL, 'gekocht') for i, s in enumerate(vbouten)] + [
    ('Motorbok', 'ISO4032_M6_voet_%d' % (i + 1), s, STAAL, 'gekocht') for i, s in enumerate(vmoeren)] + [
    ('Lierplaat', n, s, MDF, 'gemaakt: MDF 6 mm, gelaserd') for n, s in lagen] + [
    ('Hijstouw', 'hijstouw_vrij', touw, TOUWK, 'gekocht: touw Ø3'),
    ('Hijstouw', 'hijstouw_op_trommel', touw_op_trommel, TOUWK, 'gekocht: touw Ø3'),
]
for i, (g, n, s, c, m) in enumerate(parts):
    s.val().exportBrep(os.path.join(OUT, 'p%02d.brep' % i))
meta = [dict(grp=g, name=n, file=os.path.join(OUT, 'p%02d.brep' % i), col=c, maak=m, vol=s.val().Volume()) for i, (g, n, s, c, m) in enumerate(parts)]
pickle.dump(meta, open(os.path.join(OUT, 'lier_meta.pkl'), 'wb'))
# printbestanden (in hun eigen assenstelsel, plat te printen)
veer_vrij = cq.Workplane(obj=schroefveer(v1 - v0 + 6.3))
for n, s in (('naaf_kegel_M6_TE_METEN', naaf), ('trommel', trom), ('koppelschijf_met_penhuis', schijf), ('knop', knop), ('drukveer_geprint_schroefveer', veer_vrij)):
    cq.exporters.export(s, os.path.join(OUT, n + '.stl'), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(s, os.path.join(OUT, n + '.step'))
bok_print = bok.translate((0, 0, -z_v0))
cq.exporters.export(bok_print, os.path.join(OUT, 'motorbok.stl'), tolerance=0.02, angularTolerance=0.1)
cq.exporters.export(bok_print, os.path.join(OUT, 'motorbok.step'))
for n, s in lagen:   # DXF voor de lasersnijder: doorsnede in het midden van de laag
    cq.exporters.export(s.translate((0, 0, -s.val().BoundingBox().zmin)).section(3.0), os.path.join(OUT, n + '.dxf'))
info = dict(p1=p1, p2=p2, q=q, angB=math.degrees(angB), angR=math.degrees(angR), rope_angle=math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0])),
            veer_l=v1 - v0, x_kop1=x_kop1, pen_eind=pen_eind, trommel_y=(YF + x_trom0, YF + x_trom1), knop_y=YF + pen_eind)
print(info)
pickle.dump(info, open(os.path.join(OUT, 'info.pkl'), 'wb'))
