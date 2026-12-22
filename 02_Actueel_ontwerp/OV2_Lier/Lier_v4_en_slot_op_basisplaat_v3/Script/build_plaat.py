# Eén basisplaat voor armslot v12 + lier v3 (3 lagen MDF 6 mm). Zelfde gaten als voet v12 en lierplaat v3,
# nu met echte cirkels (de oude voet had veelhoeken van 192 zijden).
import cadquery as cq, os, math
os.makedirs('out', exist_ok=True)
VLOER, T = -134.0, 6.0
A = (-134.0, 148.0, -46.0, 78.0)      # deel van het slot (= voet v12)
B = (-250.0, -134.0, -72.0, 24.0)     # deel van de lier
R = 6.0
SLEUF = (-134.0, -70.0, 35.5, 52.5)   # sleuf voor de grondkatrol
M8 = [(-25, 27), (-25, -27), (76, 27), (76, -27)]
M4 = [(-123, 27), (-123, 61), (-72, 28), (-72, 60)]
HOEK = [(-126, 72), (142, -40), (142, 72), (-244.5, -66.5), (-244.5, 17), (-144, -66.5)]   # bevestiging op de bodemplaat (12-14 verschoven, v2: vrij van de motorbok)
M6 = [(-226.0, -53.0), (-226.0, 4.0), (-190.0, -53.0), (-145.0, -53.0)]          # voetbouten van de motorbok
EXTRA = [(-126, -40)]                                                              # oud hoekgat van de voet, blijft
def cyl(d, x, y, z0): return cq.Solid.makeCylinder(d / 2, T + 2, cq.Vector(x, y, z0 - 1))
def laag(i):
    z0 = VLOER + (2 - i) * T
    a = cq.Workplane("XY").box(A[1] - A[0], A[3] - A[2], T, centered=False).translate((A[0], A[2], z0))
    b = cq.Workplane("XY").box(B[1] - B[0], B[3] - B[2], T, centered=False).translate((B[0], B[2], z0))
    p = a.union(b)
    convex = [(A[1], A[2]), (A[1], A[3]), (A[0], A[3]), (B[0], B[2]), (B[0], B[3]), (B[1], B[2])]
    for cx, cy in convex:
        p = p.edges(cq.selectors.NearestToPointSelector((cx, cy, z0 + T / 2))).fillet(R)
    s = p.val()
    s = s.cut(cq.Solid.makeBox(SLEUF[1] - SLEUF[0] + 1, SLEUF[3] - SLEUF[2], T + 2, cq.Vector(SLEUF[0] - 1, SLEUF[2], z0 - 1)))
    for x, y in M8: s = s.cut(cyl(8.5 if i == 0 else 20.0, x, y, z0))
    for x, y in M4: s = s.cut(cyl(4.5 if i == 0 else 12.0, x, y, z0))
    for x, y in HOEK + EXTRA: s = s.cut(cyl(5.5, x, y, z0))
    for x, y in M6:
        s = s.cut(cyl(6.6, x, y, z0))
        if i == 2:
            s = s.cut(cq.Workplane("XY").polygon(6, 10.4 / math.cos(math.pi / 6)).extrude(T + 2).translate((x, y, z0 - 1)).val())
    return s.clean(), z0
for i, naam in enumerate(('basisplaat_L1_boven', 'basisplaat_L2', 'basisplaat_L3_onder')):
    s, z0 = laag(i)
    s.exportBrep('out/%s.brep' % naam)
    bb = s.BoundingBox(); print(naam, round(s.Volume() / 1000, 1), 'cm3', [round(v, 1) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)], s.isValid(), len(s.Faces()), 'vlakken')
    w = cq.Workplane(obj=s).translate((0, 0, -z0))
    cq.exporters.export(w.section(3.0), 'out/%s.dxf' % naam)
    cq.exporters.export(w, 'out/%s.step' % naam)
