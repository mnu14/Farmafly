# -*- coding: utf-8 -*-
"""Basisplaat (3 lagen MDF 6 mm): DXF-bestanden voor de lasersnijder + een controleblad (PDF) per laag.
Bron: de BREP-bestanden in /home/claude/plaat2/out (alleen lezen). Controle tegen /home/claude/plaat2/build_plaat.py.
DXF: R2000, mm ($INSUNITS = 4), nulpunt linksonder (0,0), laag SNIJDEN (rood) en GRAVEREN (blauw), alles gesloten."""
import os, sys, math, ast, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tekenlib import *
import ezdxf
from ezdxf import path as ezpath
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepTools import BRepTools, BRepTools_WireExplorer
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer, TopExp
from OCP.TopAbs import TopAbs_FACE, TopAbs_WIRE, TopAbs_REVERSED
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Line, GeomAbs_Circle
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

BRON = '/home/claude/plaat2/out/'; BOUW = '/home/claude/plaat2/build_plaat.py'
UIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LAS = os.path.join(UIT, 'Laser_MDF'); PNG = os.path.join(UIT, 'PNG')
DATUM = '14-12-2026'; PROJECT = 'Farmafly, GIP 6TWE 2026-2027'; ONTWERP = 'Manu Crets'
LAGEN = [('basisplaat_L1_boven', 'L1 boven', 'FF-BP-01', 'Basisplaat laag 1 (boven)'),
         ('basisplaat_L2', 'L2', 'FF-BP-02', 'Basisplaat laag 2 (midden)'),
         ('basisplaat_L3_onder', 'L3 onder', 'FF-BP-03', 'Basisplaat laag 3 (onder)')]

# ------------------------------------------------------------------ waarden uit build_plaat.py (alleen lezen, niet uitvoeren)
def lees_bouw():
    d = {}
    for regel in open(BOUW, encoding='utf-8'):
        m = re.match(r'^(VLOER, T|A|B|R|SLEUF|M8|M4|HOEK|M6|EXTRA)\s*=\s*([^#]+)', regel)
        if m: d[m.group(1)] = ast.literal_eval(m.group(2).strip())
    d['VLOER'], d['T'] = d.pop('VLOER, T')
    return d
P = lees_bouw()
OX, OY = P['B'][0], P['B'][2]                       # linkeronderhoek van de omhullende = nulpunt van de DXF
def lok(p): return (p[0] - OX, p[1] - OY)
GROEPEN = [('M8', [lok(p) for p in P['M8']], (8.5, 20.0, 20.0)), ('M4', [lok(p) for p in P['M4']], (4.5, 12.0, 12.0)),
           ('bodem', [lok(p) for p in P['HOEK'] + P['EXTRA']], (5.5, 5.5, 5.5)), ('M6', [lok(p) for p in P['M6']], (6.6, 6.6, None))]
GATEN = []                                          # (nr, x, y, groep, (d_L1, d_L2, d_L3))
for g, pts, dia in GROEPEN:
    for x, y in sorted(pts): GATEN.append((len(GATEN) + 1, x, y, g, dia))
SW = 10.4
XB = P['B'][1] - OX      # rechterrand van het liergedeelte = linkerrand van het slotgedeelte (116)

# ------------------------------------------------------------------ BREP lezen: bovenvlak, buitencontour, gaten
def laad(pad):
    s = TopoDS_Shape(); assert BRepTools.Read_s(s, pad, BRep_Builder()), pad; return s

def bovenvlak(s):
    b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, False, False); bb = b.Get()
    e = TopExp_Explorer(s, TopAbs_FACE); beste = None
    while e.More():
        f = TopoDS.Face_s(e.Current()); a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Plane and abs(abs(a.Plane().Axis().Direction().Z()) - 1) < 1e-9 and abs(a.Plane().Location().Z() - bb[5]) < 1e-6:
            assert beste is None; beste = f
        e.Next()
    g = GProp_GProps(); BRepGProp.SurfaceProperties_s(beste, g)
    return beste, bb, g.Mass()

def draad_segmenten(w, f, bb):
    """geordende segmenten van een draad: (start, eind, bulge), lokaal assenstelsel (nulpunt linksonder)"""
    seg = []; ex = BRepTools_WireExplorer(w, f)
    while ex.More():
        e = ex.Current(); c = BRepAdaptor_Curve(e); u0, u1 = c.FirstParameter(), c.LastParameter()
        if e.Orientation() == TopAbs_REVERSED: ua, ub = u1, u0
        else: ua, ub = u0, u1
        pa, pb, pm = c.Value(ua), c.Value(ub), c.Value((ua + ub) / 2)
        A = np.array([pa.X() - bb[0], pa.Y() - bb[1]]); B = np.array([pb.X() - bb[0], pb.Y() - bb[1]]); M = np.array([pm.X() - bb[0], pm.Y() - bb[1]])
        if c.GetType() == GeomAbs_Line: seg.append({'a': A, 'b': B, 'bulge': 0.0, 'soort': 'lijn'})
        elif c.GetType() == GeomAbs_Circle:
            ci = c.Circle(); hoek = abs(u1 - u0)
            mid = np.array([ci.Location().X() - bb[0], ci.Location().Y() - bb[1]])
            if abs(hoek - 2 * math.pi) < 1e-9: seg.append({'soort': 'cirkel', 'm': mid, 'r': ci.Radius()})
            else:
                kr = (B - A)[0] * (M - A)[1] - (B - A)[1] * (M - A)[0]          # midden links van de koorde = boog met de klok mee
                seg.append({'a': A, 'b': B, 'bulge': math.tan(hoek / 4) * (-1 if kr > 0 else 1), 'soort': 'boog', 'm': mid, 'r': ci.Radius()})
        else: raise ValueError('onbekende kromme')
        ex.Next()
    return seg

def lees_laag(naam):
    s = laad(BRON + naam + '.brep'); f, bb, opp = bovenvlak(s)
    buiten = BRepTools.OuterWire_s(f); res = {'bb': bb, 'opp': opp, 'cirkels': [], 'zeskanten': []}
    e = TopExp_Explorer(f, TopAbs_WIRE)
    while e.More():
        w = TopoDS.Wire_s(e.Current()); seg = draad_segmenten(w, f, bb)
        if w.IsSame(buiten): res['buiten'] = seg
        elif len(seg) == 1 and seg[0]['soort'] == 'cirkel': res['cirkels'].append((seg[0]['m'][0], seg[0]['m'][1], 2 * seg[0]['r']))
        elif len(seg) == 6 and all(q['soort'] == 'lijn' for q in seg): res['zeskanten'].append([tuple(q['a']) for q in seg])
        else: raise ValueError('onverwachte binnencontour met %d segmenten' % len(seg))
        e.Next()
    return res

def opp_polyline(pts):
    """oppervlakte van een gesloten polyline met bulges (x, y, bulge), exact"""
    n = len(pts); a = 0.0
    for i in range(n):
        x0, y0, b = pts[i]; x1, y1, _ = pts[(i + 1) % n]
        a += (x0 * y1 - x1 * y0) / 2
        if b:
            k = math.hypot(x1 - x0, y1 - y0); th = 4 * math.atan(abs(b)); r = k / (2 * math.sin(th / 2))
            a += math.copysign(r * r * (th - math.sin(th)) / 2, b)
    return a

# ------------------------------------------------------------------ DXF schrijven
def tekst_contouren(s, x, y, hoogte):
    """tekst als gesloten omtreklijnen (de laser kan die graveren), hoofdletterhoogte = hoogte mm"""
    tp = TextPath((0, 0), s, size=hoogte / 0.729, prop=FontProperties(family='DejaVu Sans'))
    return [[(x + px, y + py) for px, py in pol[:-1]] for pol in tp.to_polygons(closed_only=True) if len(pol) > 3]

def schrijf_dxf(naam, label, L, i):
    doc = ezdxf.new('R2000'); doc.header['$INSUNITS'] = 4; doc.header['$MEASUREMENT'] = 1
    doc.layers.add('SNIJDEN', color=1); doc.layers.add('GRAVEREN', color=5)
    msp = doc.modelspace()
    pts = [(round(q['a'][0], 6), round(q['a'][1], 6), q['bulge']) for q in L['buiten']]
    if opp_polyline(pts) < 0:                       # tegen de klok in zetten
        oud = pts; n = len(oud); pts = [(oud[(-j) % n][0], oud[(-j) % n][1], -oud[(-j - 1) % n][2]) for j in range(n)]
    k = min(range(len(pts)), key=lambda j: (pts[j][1], pts[j][0])); pts = pts[k:] + pts[:k]
    msp.add_lwpolyline(pts, format='xyb', close=True, dxfattribs={'layer': 'SNIJDEN'})
    for x, y, d in sorted(L['cirkels']):
        msp.add_circle((round(x, 6), round(y, 6)), round(d / 2, 6), dxfattribs={'layer': 'SNIJDEN'})
    for hx in sorted(L['zeskanten']):
        msp.add_lwpolyline([(round(a, 6), round(b, 6)) for a, b in hx], format='xy', close=True, dxfattribs={'layer': 'SNIJDEN'})
    for pol in tekst_contouren(label, 338.0, 134.0, 5.0):
        msp.add_lwpolyline(pol, format='xy', close=True, dxfattribs={'layer': 'GRAVEREN'})
    pad = os.path.join(LAS, naam + '.dxf'); doc.saveas(pad); return pad

# ------------------------------------------------------------------ DXF teruglezen en controleren
def controleer_dxf(pad, naam, i):
    doc = ezdxf.readfile(pad); msp = doc.modelspace(); deel = naam + '.dxf'
    assert doc.dxfversion == 'AC1015' and doc.header['$INSUNITS'] == 4
    assert doc.layers.get('SNIJDEN').color == 1 and doc.layers.get('GRAVEREN').color == 5
    soorten = sorted(set(e.dxftype() for e in msp)); assert soorten in (['CIRCLE', 'LWPOLYLINE'],), soorten
    assert all(e.dxf.layer in ('SNIJDEN', 'GRAVEREN') for e in msp)
    pl = [e for e in msp if e.dxftype() == 'LWPOLYLINE']
    assert all(e.closed for e in pl), 'open polyline'
    assert all(abs(e.dxf.elevation) < 1e-9 for e in pl) and all(abs(e.dxf.center.z) < 1e-9 for e in msp if e.dxftype() == 'CIRCLE')
    snij = [e for e in pl if e.dxf.layer == 'SNIJDEN']
    opp = [(abs(opp_polyline([(p[0], p[1], p[4]) for p in e.get_points('xyseb')])), e) for e in snij]
    opp.sort(key=lambda t: -t[0]); buiten = opp[0][1]; zesk = [e for _, e in opp[1:]]
    bp = [(p[0], p[1], p[4]) for p in buiten.get_points('xyseb')]
    xs = [p[0] for p in bp]; ys = [p[1] for p in bp]
    A, B, R, S, T = P['A'], P['B'], P['R'], P['SLEUF'], P['T']
    controle(deel, 'nulpunt: x min van de buitencontour', min(xs), 0.0, 1e-6); controle(deel, 'nulpunt: y min van de buitencontour', min(ys), 0.0, 1e-6)
    controle(deel, 'totale lengte (x)', max(xs), A[1] - B[0], 1e-6); controle(deel, 'totale breedte (y)', max(ys), A[3] - B[2], 1e-6)
    # rechte zijden: x van de verticale en y van de horizontale lijnen
    n = len(bp); vx, hy, bogen = set(), set(), []
    for j in range(n):
        a, b = bp[j], bp[(j + 1) % n]
        if a[2]:
            k = math.hypot(b[0] - a[0], b[1] - a[1]); th = 4 * math.atan(abs(a[2])); bogen.append((k / (2 * math.sin(th / 2)), math.degrees(th)))
        elif abs(a[0] - b[0]) < 1e-6: vx.add(round(a[0], 4))
        elif abs(a[1] - b[1]) < 1e-6: hy.add(round(a[1], 4))
        else: raise AssertionError('schuine lijn in de buitencontour')
    vx_v = {0.0, A[0] - OX, XB, A[1] - OX, S[1] - OX}; hy_v = {0.0, A[2] - OY, B[3] - OY, A[3] - OY, S[2] - OY, S[3] - OY}
    assert vx == {round(v, 4) for v in vx_v}, (vx, vx_v); assert hy == {round(v, 4) for v in hy_v}, (hy, hy_v)
    for nm, v in (('linkerrand slotgedeelte (x)', A[0] - OX), ('rechterrand liergedeelte onderaan (x)', XB), ('einde van de sleuf (x)', S[1] - OX), ('onderrand slotgedeelte (y)', A[2] - OY),
                  ('bovenrand liergedeelte (y)', B[3] - OY), ('sleuf onderkant (y)', S[2] - OY), ('sleuf bovenkant (y)', S[3] - OY)):
        controle(deel, nm + ': aanwezig als rechte zijde', min(abs(v - q) for q in (vx | hy)), 0.0, 1e-6)
    controle(deel, 'sleuf: lengte', (S[1] - OX) - (A[0] - OX), 64.0); controle(deel, 'sleuf: breedte', S[3] - S[2], 17.0)
    controle(deel, 'sleuf: afstand tot de bovenrand', A[3] - S[3], 25.5)
    controle(deel, 'aantal afrondingen in de buitencontour', len(bogen), 6, 0)
    for r, th in bogen:
        controle(deel, 'afronding: straal', r, R, 1e-5); controle(deel, 'afronding: hoek', th, 90.0, 1e-4)
    # gaten
    cirkels = sorted((round(e.dxf.center.x, 4), round(e.dxf.center.y, 4), round(2 * e.dxf.radius, 4)) for e in msp if e.dxftype() == 'CIRCLE')
    verwacht = sorted((x, y, dia[i]) for _, x, y, g, dia in GATEN if dia[i] is not None)
    controle(deel, 'aantal ronde gaten', len(cirkels), len(verwacht), 0)
    for (x, y, d), (vx_, vy_, vd) in zip(cirkels, verwacht):
        controle(deel, 'gat op (%s; %s): x' % (kom(vx_), kom(vy_)), x, vx_, 1e-4); controle(deel, 'gat op (%s; %s): y' % (kom(vx_), kom(vy_)), y, vy_, 1e-4)
        controle(deel, 'gat op (%s; %s): diameter' % (kom(vx_), kom(vy_)), d, vd, 1e-4)
    assert len(set(cirkels)) == len(cirkels), 'dubbele cirkel'
    vz = sorted((x, y) for _, x, y, g, dia in GATEN if dia[i] is None)
    controle(deel, 'aantal zeskanten', len(zesk), len(vz), 0)
    zk = []
    for e in zesk:
        q = np.array([(p[0], p[1]) for p in e.get_points('xy')]); assert len(q) == 6
        c = q.mean(0); ap = []
        for j in range(6):
            a, b = q[j], q[(j + 1) % 6]; t = (b - a) / np.linalg.norm(b - a); ap.append(abs((c - a)[0] * t[1] - (c - a)[1] * t[0]))
        zk.append((round(c[0], 4), round(c[1], 4), 2 * min(ap), 2 * max(ap), max(np.linalg.norm(q - c, axis=1)) * 2))
    for (x, y, s0, s1, e_), (vx_, vy_) in zip(sorted(zk), vz):
        controle(deel, 'zeskant op (%s; %s): x' % (kom(vx_), kom(vy_)), x, vx_, 1e-4); controle(deel, 'zeskant op (%s; %s): y' % (kom(vx_), kom(vy_)), y, vy_, 1e-4)
        controle(deel, 'zeskant: sleutelwijdte (kleinste)', s0, SW, 1e-4); controle(deel, 'zeskant: sleutelwijdte (grootste)', s1, SW, 1e-4)
    # oppervlakte: DXF tegenover BREP en tegenover de formule uit build_plaat.py
    netto = opp[0][0] - sum(math.pi * d * d / 4 for _, _, d in cirkels) - sum(a for a, _ in opp[1:])
    formule = (A[1] - A[0]) * (A[3] - A[2]) + (B[1] - B[0]) * (B[3] - B[2]) + (XB - (A[0] - OX)) * (A[2] - B[2]) - 6 * (1 - math.pi / 4) * R * R - (S[1] - A[0]) * (S[3] - S[2]) \
        - sum(math.pi * dia[i] ** 2 / 4 for _, _, _, g, dia in GATEN if dia[i] is not None) - len(vz) * (math.sqrt(3) / 2 * SW * SW)
    controle(deel, 'netto oppervlakte DXF tegenover formule build_plaat.py (mm2)', netto, formule, 0.01)
    # graveerlaag binnen de plaat en vrij van gaten
    gp = np.array([(p[0], p[1]) for e in pl if e.dxf.layer == 'GRAVEREN' for p in e.get_points('xy')])
    gx0, gy0, gx1, gy1 = gp[:, 0].min(), gp[:, 1].min(), gp[:, 0].max(), gp[:, 1].max()
    assert gx0 > A[0] - OX + 5 and gx1 < A[1] - OX - 5 and gy0 > A[2] - OY + 5 and gy1 < A[3] - OY - 5
    for _, x, y, g, dia in GATEN:
        r = (dia[i] or SW / math.cos(math.pi / 6)) / 2 + 3
        assert not (gx0 - r < x < gx1 + r and gy0 - r < y < gy1 + r), 'graveertekst te dicht bij een gat'
    return doc, netto, (gx0, gy0, gx1, gy1)

# ------------------------------------------------------------------ controleblad
def controleblad(doc, naam, label, nr, benaming, i, netto, L):
    fig, ax = blad('A4'); x0, y0, x1, y1 = ax.kader; msp = doc.modelspace(); deel = naam + ' controleblad'
    S = 0.5; X0, Y0 = 44.0, 103.0
    A, B, SL, T = P['A'], P['B'], P['SLEUF'], P['T']
    LX, LY = A[1] - B[0], A[3] - B[2]; xt, yb, ys0, ys1, xs1, yl = A[0] - OX, A[2] - OY, SL[2] - OY, SL[3] - OY, SL[1] - OX, B[3] - OY
    def px(x): return X0 + x * S
    def py(y): return Y0 + y * S
    for e in msp:                                    # het blad tekent wat in de DXF staat
        dun = e.dxf.layer == 'GRAVEREN'
        if e.dxftype() == 'CIRCLE': cirkel(ax, px(e.dxf.center.x), py(e.dxf.center.y), e.dxf.radius * S, 'thin' if dun else 'vis')
        else:
            q = [(v.x, v.y) for v in ezpath.make_path(e).flattening(0.02)]
            lijn(ax, [px(a) for a, b in q], [py(b) for a, b in q], 'thin' if dun else 'vis')
    for nrg, x, y, g, dia in GATEN:
        r = ((dia[i] or SW / math.cos(math.pi / 6)) / 2) * S
        lijn(ax, [px(x) - r - 1.2, px(x) + r + 1.2], [py(y), py(y)], 'thin'); lijn(ax, [px(x), px(x)], [py(y) - r - 1.2, py(y) + r + 1.2], 'thin')
        links = x > LX - 20 or (x, y) in ((105.0, 19.0), (106.0, 7.0))
        tekst(ax, px(x) + (-(r + 1.6) if links else r + 1.6), py(y) - 1.35, str(nrg), 10.5, ha='right' if links else 'left')
    # maten van de contour (waarden uit build_plaat.py, hierboven gecontroleerd tegen de DXF)
    maat_h(ax, px(0), px(LX), 187.0, kom(LX), van=(py(yl), py(LY)))
    maat_h(ax, px(0), px(XB), 92.0, kom(XB), van=(py(0), py(0)))
    maat_h(ax, px(0), px(xt), py(yl) + 4.0, kom(xt), van=(py(yl), None))
    maat_v(ax, py(0), py(yl), 37.0, kom(yl), van=(px(0), px(0)))
    maat_v(ax, py(0), py(LY), 28.5, kom(LY), van=(px(0), px(xt)))
    maat_v(ax, py(ys0), py(ys1), 93.0, kom(ys1 - ys0), van=(px(xt), px(xt)))
    maat_v(ax, py(ys1), py(LY), 93.0, kom(LY - ys1))
    maat_v(ax, py(0), py(yb), 119.0, kom(yb), van=(px(XB), None))
    maat_h(ax, px(xt), px(xs1), py((ys0 + ys1) / 2) - 2.3, kom(xs1 - xt))
    R = P['R']; c = (XB - R + R * math.cos(math.radians(-45)), R + R * math.sin(math.radians(-45)))
    verwijs(ax, px(c[0]), py(c[1]), px(XB) + 6, 96.5, '6× R%s' % kom(R), 'R')
    cirkel(ax, px(0), py(0), 1.0, 'thin'); tekst(ax, px(0) - 5.2, py(0) - 5.6, '0', FS)
    # zijaanzicht (van links gezien, rechts geplaatst): dikte
    zx = 262.0
    lijn(ax, [zx, zx + T * S, zx + T * S, zx, zx], [py(0), py(0), py(LY), py(LY), py(0)])
    for yy in (yl, ys0, ys1): lijn(ax, [zx, zx + T * S], [py(yy), py(yy)])
    lijn(ax, [zx, zx + T * S], [py(yb), py(yb)], 'hidden')
    maat_h(ax, zx, zx + T * S, 187.0, kom(T), van=(py(LY), py(LY)))
    tekst(ax, x0 + 2, y1 - 5.5, 'Controleblad bij %s.dxf. Gezien van boven. Maten in mm. Nulpunt 0 = linkeronderhoek.' % naam, 8.5)
    # gatentabel
    kol = (9.5, 12.5, 12.5, 19.5); rh = 5.7; tx, ty = 21.5, 11.5 + 10 * rh
    def cel(s, x, y, b, fs=FS): tekst(ax, x + b / 2, y + 1.15, s, fs, ha='center')
    for blok in range(2):
        bx = tx + blok * (sum(kol) + 1.0); rijen = GATEN[blok * 10:(blok + 1) * 10]
        x = bx
        for k_, s in zip(kol, ('Nr.', 'X', 'Y', 'Ø')):
            lijn(ax, [x, x + k_, x + k_, x, x], [ty, ty, ty + rh, ty + rh, ty], 'thin'); cel(s, x, ty + 0.4, k_, 10.5); x += k_
        for j, (nrg, gx, gy, g, dia) in enumerate(rijen):
            yy = ty - (j + 1) * rh; x = bx
            for k_, s in zip(kol, (str(nrg), kom(gx), kom(gy), kom(dia[i]) if dia[i] is not None else 'SW ' + kom(SW))):
                lijn(ax, [x, x + k_, x + k_, x, x], [yy, yy, yy + rh, yy + rh, yy], 'thin'); cel(s, x, yy, k_, past_fs(s, k_ - 1.2, FS)); x += k_
    # notities
    anders = {0: ['Laag 1 ligt bovenaan. Gaten 1-4: Ø8,5 voor M8.',
                  'Gaten 5-8: Ø4,5 voor M4. Gaten 16-19: Ø6,6 voor M6.'],
              1: ['Zoals laag 1, maar gaten 1-4 zijn Ø20 en gaten 5-8',
                  'zijn Ø12 (ruimte voor koppen, moeren en ringen).'],
              2: ['Zoals laag 2, maar gaten 16-19 zijn zeskanten',
                  'SW 10,4 voor de M6-moeren van de motorbok.']}[i]
    regels = anders + ['Gaten 9-15: Ø5,5, bevestiging op de bodemplaat.',
                       'Rev. B: gaten 9, 10, 11 verschoven (vrij van de motorbok).',
                       'Alle gaten en de sleuf gaan door de hele laag (6 mm).',
                       'DXF: rood (SNIJDEN) = snijden, blauw (GRAVEREN) = naam.',
                       '3 lagen lijmen. Gaten uitlijnen met bouten als paspen.']
    def c_proj(ax, x, y, b, h): projectie(ax, x + 15, y + 4.6, k=0.85)
    rijen = [
        (14.0, [('Benaming', benaming, 75, 12), ('Tekeningnummer', nr, 36, 12.5), ('Rev.', 'B', 10, 11), ('Blad', '1/1', 14, 10.5), ('Formaat', 'A4', 20, 10.5)]),
        (10.5, [('Getekend', ONTWERP, 35, 9.5), ('Nagezien', '', 25, 9.5), ('Datum van uitgave', DATUM, 30, 9.5), ('Project / eigenaar', PROJECT, 65, 9.5)]),
        (12.0, [('Materiaal', 'MDF %s mm' % kom(T), 30, 10.5), ('Aantal', '1', 14, 10.5), ('Schaal', '1:2', 16, 11), ('Algemene toleranties', 'ISO 2768-m', 34, 10), ('Opp. netto', '%s cm²' % kom(netto / 100, 1), 26, 9.5), ('Projectie (Europees)', c_proj, 35, 9)]),
        (10.0, [('Bewerking', 'lasersnijden (of CNC-frezen), randen licht schuren', 95, 9), ('Snijbestand', naam + '.dxf', 60, 9)]),
    ]
    xtb, ytb = titelblok(ax, x1, y0, rijen)
    xn1 = 238.0 if i == 2 else x1
    notities(ax, xtb, ytb, xn1, 100.0, regels, fs=9.0, steek=5.0)
    if i == 2:                                       # detail van het zeskant, 2:1
        k = 2.0; hx, hy = 269.0, 79.0; e = SW / math.cos(math.pi / 6) / 2 * k
        zk = [e_ for e_ in msp if e_.dxftype() == 'LWPOLYLINE' and e_.dxf.layer == 'SNIJDEN' and len(e_) == 6][0]
        q = np.array([(p[0], p[1]) for p in zk.get_points('xy')]); cq_ = q.mean(0); q = (q - cq_) * k
        lijn(ax, list(hx + q[:, 0]) + [hx + q[0, 0]], list(hy + q[:, 1]) + [hy + q[0, 1]])
        lijn(ax, [hx - e - 2.5, hx + e + 2.5], [hy, hy], 'center'); lijn(ax, [hx, hx], [hy - e, hy + e], 'center')
        controle(deel, 'detail: zeskant heeft vlakke zijden boven en onder (y max - y min = SW)', (q[:, 1].max() - q[:, 1].min()) / k, SW, 1e-4)
        maat_v(ax, hy - SW / 2 * k, hy + SW / 2 * k, hx - e - 6, kom(SW), van=(hx - e / 2, hx - e / 2))
        tekst(ax, 263.0, 95.0, 'Zeskant 4× (2:1)', 9.0, ha='center')
    bewaar(fig, os.path.join(LAS, nr + '_controleblad_' + naam + '.pdf'), os.path.join(PNG, nr + '_controleblad_' + naam + '.png'))
    print('geschreven', naam)

if __name__ == '__main__':
    os.makedirs(LAS, exist_ok=True)
    for i, (naam, label, nr, ben) in enumerate(LAGEN):
        L = lees_laag(naam); deel = naam + '.brep'
        controle(deel, 'nulpunt BREP x min = B[0] uit build_plaat.py', L['bb'][0], OX, 1e-6); controle(deel, 'nulpunt BREP y min = B[2]', L['bb'][1], OY, 1e-6)
        controle(deel, 'dikte', L['bb'][5] - L['bb'][2], P['T'], 1e-6)
        pad = schrijf_dxf(naam, label, L, i)
        doc, netto, _ = controleer_dxf(pad, naam, i)
        controle(naam + '.dxf', 'netto oppervlakte DXF tegenover bovenvlak BREP (mm2)', netto, L['opp'], 0.01)
        controleblad(doc, naam, label, nr, ben, i, netto, L)
    schrijf_controle(os.path.join(LAS, 'controle_maten_laser.txt'), 'Controle van de DXF-bestanden tegen build_plaat.py en tegen de BREP-geometrie (mm)')
    print(len(CONTROLE), 'controles, alle ok')
