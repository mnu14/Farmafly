# -*- coding: utf-8 -*-
"""Werkplaatstekeningen van de stalen onderdelen (Farmafly, GIP 6TWE 2026-2027).
Elke maat op de tekening wordt eerst gemeten in het BREP-bestand en vergeleken (functie controle).
Uitvoer: Metaal/*.pdf, Metaal/*.step, PNG/*.png, Metaal/controle_maten_metaal.txt"""
import os, math, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tekenlib import *
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape, TopoDS
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_VERTEX
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Plane, GeomAbs_Cylinder, GeomAbs_Cone
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.gp import gp_Trsf, gp_Ax3, gp_Pnt, gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
import cadquery as cq

BRON_SLOT = '/home/claude/lier3/lockbrep/'
BRON_LIER = '/home/claude/lier4/out/'
UIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
MET = os.path.join(UIT, 'Metaal'); PNG = os.path.join(UIT, 'PNG')
DATUM = '14-12-2026'; PROJECT = 'Farmafly, GIP 6TWE 2026-2027'; ONTWERP = 'Manu Crets'
MATERIAAL = '11SMnPb30+C (EN 10277) of gelijkwaardig'
RHO = 7.85e-3     # g/mm3
MIN = '−'

# ------------------------------------------------------------------ meten in het BREP
def laad(pad):
    s = TopoDS_Shape(); assert BRepTools.Read_s(s, pad, BRep_Builder()), pad; return s

def meet(pad):
    s = laad(pad); b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, False, False); bb = b.Get()
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g)
    m = {'shape': s, 'bb': bb, 'vol': g.Mass(), 'cyl': [], 'kegel': [], 'vlak': [], 'pad': pad}
    e = TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        a = BRepAdaptor_Surface(TopoDS.Face_s(e.Current())); t = a.GetType()
        if t == GeomAbs_Cylinder:
            c = a.Cylinder(); l = c.Axis().Location(); d = c.Axis().Direction()
            m['cyl'].append({'r': c.Radius(), 'p': np.array([l.X(), l.Y(), l.Z()]), 'd': np.array([d.X(), d.Y(), d.Z()]),
                             'v': (a.FirstVParameter(), a.LastVParameter()), 'u': a.LastUParameter() - a.FirstUParameter()})
        elif t == GeomAbs_Cone:
            c = a.Cone(); m['kegel'].append({'hoek': math.degrees(c.SemiAngle()), 'r': c.RefRadius(), 'ax': abs(a.LastVParameter() - a.FirstVParameter()) * math.cos(c.SemiAngle())})
        elif t == GeomAbs_Plane:
            p = a.Plane(); l = p.Location(); d = p.Axis().Direction()
            m['vlak'].append({'p': np.array([l.X(), l.Y(), l.Z()]), 'n': np.array([d.X(), d.Y(), d.Z()])})
        e.Next()
    afm = [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]
    m['as'] = int(np.argmax(afm)); m['L'] = afm[m['as']]
    return m

def hoekpunten(s):
    pts = set(); e = TopExp_Explorer(s, TopAbs_VERTEX)
    while e.More():
        p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(e.Current())); pts.add((round(p.X(), 6), round(p.Y(), 6), round(p.Z(), 6))); e.Next()
    return np.array(sorted(pts))

def controleer_ronde_pen(deel, m, L, D, c):
    """lengte, diameter en afschuiningen van een ronde pen"""
    controle(deel, 'lengte (omhullende langs de as)', m['L'], L)
    einde = [v for v in m['vlak'] if abs(abs(v['n'][m['as']]) - 1) < 1e-6]
    assert len(einde) == 2
    controle(deel, 'afstand tussen de 2 eindvlakken', abs(einde[0]['p'][m['as']] - einde[1]['p'][m['as']]), L)
    hoofd = [k for k in m['cyl'] if abs(abs(k['d'][m['as']]) - 1) < 1e-6]
    assert len(hoofd) == 1 and abs(hoofd[0]['u'] - 2 * math.pi) < 1e-6
    controle(deel, 'diameter (cilindervlak)', 2 * hoofd[0]['r'], D)
    if c:
        assert len(m['kegel']) == 2, 'verwacht 2 afschuiningen'
        for i, k in enumerate(m['kegel']):
            controle(deel, 'afschuining %d: hoek' % (i + 1), k['hoek'], 45.0)
            controle(deel, 'afschuining %d: lengte langs de as' % (i + 1), k['ax'], c)
        controle(deel, 'lengte cilindervlak = L - 2c', abs(hoofd[0]['v'][1] - hoofd[0]['v'][0]), L - 2 * c)
    else:
        assert len(m['kegel']) == 0, 'geen afschuining in het model'
    return hoofd[0]

# ------------------------------------------------------------------ STEP in eigen assenstelsel
def schrijf_step(deel, vorm, oorsprong, as_richting, z_richting, naam, L, D):
    """as van het onderdeel -> X, oorsprong op het eindvlak, z_richting -> Z"""
    bron = gp_Ax3(gp_Pnt(*oorsprong), gp_Dir(*as_richting), gp_Dir(*z_richting))      # hoofdrichting = as, X-richting = z_richting
    doel = gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0), gp_Dir(0, 0, 1))
    t = gp_Trsf(); t.SetDisplacement(bron, doel)
    nieuw = BRepBuilderAPI_Transform(vorm, t, True).Shape()
    pad = os.path.join(MET, naam + '.step')
    cq.exporters.export(cq.Workplane(obj=cq.Shape.cast(nieuw)), pad)
    terug = cq.importers.importStep(pad).val(); bb = terug.BoundingBox()
    controle(deel, 'STEP: x min (eindvlak op 0)', bb.xmin, 0.0, 0.002); controle(deel, 'STEP: x max = lengte', bb.xmax, L, 0.002)
    controle(deel, 'STEP: y-bereik symmetrisch', bb.ymin + bb.ymax, 0.0, 0.01)
    controle(deel, 'STEP: breedte in y', bb.ymax - bb.ymin, D, 0.005)
    return terug

# ------------------------------------------------------------------ blad met titelblok
def maak_blad(nr, benaming, schaal, aantal, massa, notes, ruw_extra=True, materiaal=MATERIAAL, afwerking='blank, ontbraamd, licht geolied', rand=MIN + '0,3', rev='A', revs=None):
    fig, ax = blad('A4'); x0, y0, x1, y1 = ax.kader
    def c_ruw(ax, x, y, b, h):
        xe = ruwheid(ax, x + 6.5, y + 1.4, 'Ra 3,2', k=0.68, fs=12.5)
        if ruw_extra:
            tekst(ax, xe + 1.5, y + 2.6, '(', 12); ruwheid(ax, xe + 6.3, y + 2.6, '', k=0.5, plank=False); tekst(ax, xe + 10.3, y + 2.6, ')', 12)
    def c_rand(ax, x, y, b, h): randsymbool(ax, x + 9, y + 1.0, rand, k=0.82, fs=11.5)
    def c_proj(ax, x, y, b, h): projectie(ax, x + 16, y + 5.0, k=0.9)
    rijen = [
        (15.0, [('Benaming', benaming, 92, 12.5), ('Tekeningnummer', nr, 44, 13.5), ('Rev.', rev, 12, 12), ('Blad', '1/1', 14, 11), ('Formaat', 'A4', 18, 11)]),
        (10.5, [('Getekend', ONTWERP, 40, 9.5), ('Nagezien', '', 30, 9.5), ('Datum van uitgave', DATUM, 32, 9.5), ('Project / eigenaar', PROJECT, 78, 9.5)]),
        (13.0, [('Algemene toleranties', 'ISO 2768-mK', 38, 10.5), ('Ruwheid ISO 21920 (algemeen)', c_ruw, 40, 9), ('Randen ISO 13715', c_rand, 36, 9), ('Schaal', schaal, 20, 12), ('Projectie ISO 5456-2 (Europees)', c_proj, 46, 9)]),
        (11.5, [('Materiaal', materiaal, 82, 9.5), ('Afwerking', afwerking, 52, 9.0), ('Aantal', str(aantal), 16, 11), ('Massa', massa, 30, 10)]),
    ]
    xt, yt = titelblok(ax, x1, y0, rijen)
    revisietabel(ax, x1, yt, revs or [('A', 'Eerste uitgave', DATUM, 'M. Crets')])
    notities(ax, x0, y0, xt, yt, notes)
    tekst(ax, x0 + 2, y1 - 5.5, 'Onderdeeltekening. Maten in mm.', 8.5)
    return fig, ax

def klaar(fig, naam):
    bewaar(fig, os.path.join(MET, naam + '.pdf'), os.path.join(PNG, naam + '.png')); print('geschreven', naam)

def massa_g(vol): return '%s g' % kom(vol * RHO, 1)

ALG = ['Niet-getolereerde maten: ISO 2768-mK.',
       'Niet-bemate randen: ISO 13715, ' + MIN + '0,3 (braamvrij, breken tot 0,3).']
MAT = ['Materiaal: of gelijkwaardig, wat op school beschikbaar is.']

# ------------------------------------------------------------------ gewone ronde pen
def ronde_pen(nr, naam, benaming, pad, L, D, c, s, diatekst, afw, ruw, aantal, notes, cy=142.0, links_onder=True):
    m = meet(pad); deel = nr + ' ' + benaming
    hoofd = controleer_ronde_pen(deel, m, L, D, c)
    fig, ax = maak_blad(nr, benaming, '%d:1' % s, aantal, massa_g(m['vol']), notes, ruw_extra=bool(ruw))
    w, r = L * s, D * s / 2; xa = 20 + (267 - w) / 2 + 6; xb = xa + w; cs = c * s
    if c:
        lijn(ax, [xa, xa + cs, xb - cs, xb, xb, xb - cs, xa + cs, xa, xa], [cy + r - cs, cy + r, cy + r, cy + r - cs, cy - r + cs, cy - r, cy - r, cy - r + cs, cy + r - cs])
        lijn(ax, [xa + cs, xa + cs], [cy - r, cy + r]); lijn(ax, [xb - cs, xb - cs], [cy - r, cy + r])
    else:
        lijn(ax, [xa, xb, xb, xa, xa], [cy + r, cy + r, cy - r, cy - r, cy + r])
    lijn(ax, [xa - 6, xb + 6], [cy, cy], 'center')
    maat_h(ax, xa, xb, cy - r - 13, kom(L), van=(cy - r + cs, cy - r + cs))
    maat_v(ax, cy - r, cy + r, xa - 13, diatekst, van=(xa + cs, xa + cs), afw=afw)
    if c:
        verwijs(ax, xb - cs / 2, cy + r - cs / 2, xb + 7, cy + r + 9, '2× %s × 45°' % kom(c), 'R')
    if ruw:
        ruwheid(ax, xa + w * 0.3, cy + r, ruw)
    # STEP: as langs X, nulpunt op een eindvlak
    asr = [0, 0, 0]; asr[m['as']] = 1; z = [0, 0, 1] if m['as'] != 2 else [1, 0, 0]
    bb = m['bb']; o = [(bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, (bb[2] + bb[5]) / 2]; o[m['as']] = bb[m['as']]
    schrijf_step(deel, m['shape'], o, asr, z, naam, L, D)
    klaar(fig, naam); return m

# ================================================================== FF-ST-01 pen Q (D-pen)
def pen_Q():
    nr, naam, ben = 'FF-ST-01', 'FF-ST-01_pen_Q_D-pen_d4x16', 'Pen Q (as van de pal), D-pen Ø4 × 16'
    m = meet(BRON_SLOT + '066.brep'); deel = nr + ' ' + ben
    L, D, H = 16.0, 4.0, 3.5
    assert m['as'] == 1
    P = hoekpunten(m['shape']); xz = np.unique(np.round(P[:, [0, 2]], 6), axis=0)
    A = np.c_[2 * xz, np.ones(len(xz))]; sol = np.linalg.lstsq(A, (xz ** 2).sum(1), rcond=None)[0]
    cx, cz = sol[0], sol[1]; R = math.sqrt(sol[2] + cx * cx + cz * cz)
    afst = np.hypot(xz[:, 0] - cx, xz[:, 1] - cz)
    controle(deel, 'lengte', P[:, 1].max() - P[:, 1].min(), L)
    controle(deel, 'diameter (cirkel door de hoekpunten van de veelhoek)', 2 * R, D, 0.002)
    controle(deel, 'grootste afwijking van een hoekpunt tot die cirkel', float(abs(afst - R).max()), 0.0, 0.002)
    vl = [v for v in m['vlak'] if abs(v['n'][2] - 1) < 1e-6 and abs(v['n'][0]) < 1e-6]; assert len(vl) == 1
    zf = vl[0]['p'][2]
    controle(deel, 'afvlakking: afstand vlak tot hart', zf - cz, 1.5, 0.002)
    controle(deel, 'afvlakking: hoogte over het vlak (onderkant tot vlak)', zf - (cz - R), H, 0.002)
    xf = xz[np.abs(xz[:, 1] - zf) < 1e-5][:, 0]
    bvlak = xf.max() - xf.min()
    controle(deel, 'afvlakking: breedte', bvlak, 2.65, 0.006)
    controle(deel, 'afvlakking loopt over de volle lengte (vlak = 2 eindvlakken + D-mantel)', len([v for v in m['vlak'] if abs(abs(v['n'][1]) - 1) < 1e-6]), 2, 0)
    # echte D-pen (cilinder met vlak) voor de STEP, want het model is een veelhoek
    echt = cq.Workplane('YZ').circle(D / 2).extrude(L).cut(cq.Workplane('XY').box(L + 2, D + 2, 2).translate((L / 2, 0, 1.5 + 1)))
    vol_echt = echt.val().Volume()
    controle(deel, 'volume echte D-pen tegenover het veelhoekmodel (mm3)', vol_echt, m['vol'], 1.5)
    pad = os.path.join(MET, naam + '.step'); cq.exporters.export(echt, pad)
    bb = cq.importers.importStep(pad).val().BoundingBox()
    controle(deel, 'STEP: lengte langs X', bb.xmax - bb.xmin, L, 0.002); controle(deel, 'STEP: x min', bb.xmin, 0, 0.002)
    controle(deel, 'STEP: z max = vlak op 1,5 boven het hart', bb.zmax, 1.5, 0.002); controle(deel, 'STEP: z min', bb.zmin, -2.0, 0.002)
    notes = ['Functie: as van de pal (pen Q) in de haak.',
             'De pen klemt in het D-gat van de geprinte haak.',
             'De pal draait op de pen. De afvlakking belet meedraaien.',
             'Draaien of blanke staf Ø4 h9 afkorten. Afvlakking frezen.'] + ALG + MAT + ['STEP: echte cilinder met vlak (model is een veelhoek).']
    fig, ax = maak_blad(nr, ben, '5:1', 1, massa_g(vol_echt), notes, ruw_extra=False)
    s = 5; cy = 136.0; xa = 52.0; xb = xa + L * s; r = D / 2 * s; yt = cy + 1.5 * s
    lijn(ax, [xa, xb, xb, xa, xa], [yt, yt, cy - r, cy - r, yt])
    lijn(ax, [xa - 6, xb + 6], [cy, cy], 'center')
    maat_h(ax, xa, xb, cy - r - 21, kom(L), van=(cy - r, cy - r))
    verwijs(ax, xa + 22, yt, xa + 30, yt + 17, 'Afvlakking over de volle lengte', 'R', fs=10.5)
    # snijvlak A-A
    xs = xa + L * s / 2
    lijn(ax, [xs, xs], [cy - r - 6, yt + 8], 'center')
    lijn(ax, [xs, xs], [yt + 4, yt + 9], 'vis'); lijn(ax, [xs, xs], [cy - r - 7, cy - r - 2], 'vis')
    for yy in (yt + 7.5, cy - r - 5.5):
        lijn(ax, [xs, xs + 7], [yy, yy], 'thin'); pijl(ax, xs + 7, yy, 0)
    tekst(ax, xs - 5.5, yt + 5.2, 'A', FS); tekst(ax, xs - 5.5, cy - r - 8.5, 'A', FS)
    # doorsnede A-A (rechts: Europese projectie)
    sx = 188.0; hw = bvlak / 2 * s
    a0 = math.degrees(math.atan2(1.5, bvlak / 2))
    hoeken = np.radians(np.linspace(180 - a0, 360 + a0, 120))
    pts = [(sx + r * math.cos(a), cy + r * math.sin(a)) for a in hoeken]
    lijn(ax, [p[0] for p in pts] + [pts[0][0]], [p[1] for p in pts] + [pts[0][1]])
    arceer(ax, pts, 1.8)
    lijn(ax, [sx - r - 4, sx + r + 4], [cy, cy], 'center'); lijn(ax, [sx, sx], [cy - r - 4, cy + r + 2], 'center')
    tekst(ax, sx, yt + 22, 'A-A', FS, ha='center')
    maat_h(ax, sx - hw, sx + hw, yt + 9, '(%s)' % kom(2.65), van=(yt, yt))
    maat_v(ax, cy - r, yt, sx - r - 12, kom(H), van=(sx, sx - hw), afw=('0', MIN + '0,1'))
    a = math.radians(-35)
    verwijs(ax, sx + r * math.cos(a), cy + r * math.sin(a), sx + r + 9, cy - r - 9, 'Ø4 h9', 'R', afw=('0', MIN + '0,030'))
    klaar(fig, naam)

# ================================================================== FF-ST-05 aanslagstaaf (draadstang M8)
def aanslagstaaf():
    nr, naam, ben = 'FF-ST-05', 'FF-ST-05_aanslagstaaf_draadstang_M8x49,5', 'Aanslagstaaf touwlossing, draadstang M8 × 49,5'
    m = meet(BRON_SLOT + '004.brep'); deel = nr + ' ' + ben; L, D = 49.5, 8.0
    controleer_ronde_pen(deel, m, L, D, 0)
    assert m['as'] == 2
    z0 = m['bb'][2]; pos = []
    for f, verwacht in (('005.brep', 6.0), ('006.brep', 24.0)):
        n = meet(BRON_SLOT + f)
        controle(deel, 'moer %s: onderkant vanaf het onderste eind van de staaf' % f, n['bb'][2] - z0, verwacht)
        controle(deel, 'moer %s: hoogte' % f, n['bb'][5] - n['bb'][2], 6.0)
        controle(deel, 'moer %s: gat = Ø8 (M8), zelfde as als de staaf' % f, 2 * n['cyl'][0]['r'], 8.0)
        controle(deel, 'moer %s: hartafstand tot de staaf' % f, float(np.hypot(*(n['cyl'][0]['p'][:2] - m['cyl'][0]['p'][:2]))), 0.0)
        zijvl = [v for v in n['vlak'] if abs(v['n'][2]) < 1e-6]; assert len(zijvl) == 6
        c = n['cyl'][0]['p'][:2]; sw = sorted(2 * abs(np.dot(v['p'][:2] - c, v['n'][:2])) for v in zijvl)
        controle(deel, 'moer %s: sleutelwijdte in het model' % f, sw[0], 12.817, 0.002)
        pos.append(n['bb'][2] - z0)
    controle(deel, 'afstand tussen de moeren (klemdikte)', pos[1] - pos[0] - 6.0, 12.0)
    notes = ['Functie: aanslagstaaf van de touwlossing (striker_rod).',
             'Staat met 2 moeren M8 vast in de geprinte trip_post.',
             'Draadstang M8 (DIN 976-1), op lengte zagen, ontbramen.',
             'Na het zagen moet een moer vlot op beide einden draaien.',
             'Moeren M8 (ISO 4032): koopdeel, 2 stuks, niet maken.',
             'Maten tussen haakjes: plaats van de moeren in het model.',
             'De staaf is zo in de hoogte regelbaar.', ALG[0], ALG[1]]
    fig, ax = maak_blad(nr, ben, '2:1', 1, '≈ 15 g', notes, ruw_extra=False, materiaal='Draadstang M8, DIN 976-1, staal 4.8 of 8.8', afwerking='verzinkt of blank, ontbraamd')
    s = 2; cy = 136.0; w = L * s; r = D * s / 2; xa = 20 + (267 - w) / 2 + 4; xb = xa + w; rk = 6.647 * s / 2
    lijn(ax, [xa, xb, xb, xa, xa], [cy + r, cy + r, cy - r, cy - r, cy + r])
    lijn(ax, [xa, xb], [cy + rk, cy + rk], 'thin'); lijn(ax, [xa, xb], [cy - rk, cy - rk], 'thin')      # schroefdraad: kerndiameter dun
    lijn(ax, [xa - 6, xb + 6], [cy, cy], 'center')
    e = 14.8 * s / 2
    for p in pos:
        n0 = xa + p * s; n1 = n0 + 6 * s
        lijn(ax, [n0, n1, n1, n0, n0], [cy + e, cy + e, cy - e, cy - e, cy + e], 'phantom')
        for yy in (cy + e / 2, cy - e / 2): lijn(ax, [n0, n1], [yy, yy], 'phantom')
    maat_h(ax, xa, xb, cy - e - 15, kom(L), van=(cy - r, cy - r))
    maat_v(ax, cy - r, cy + r, xa - 13, 'M8', van=(xa, xa))
    maat_h(ax, xa, xa + pos[0] * s, cy + e + 8, '(6)', van=(cy + r, cy + e))
    maat_h(ax, xa, xa + pos[1] * s, cy + e + 17, '(24)', van=(None, cy + e))
    lijn(ax, [xa, xa], [cy + e + 8, cy + e + 19], 'thin')
    maat_h(ax, xa + (pos[0] + 6) * s, xa + pos[1] * s, cy - e - 5.5, '(12)', van=(cy - e, cy - e))
    verwijs(ax, xa + (pos[1] + 6) * s, cy + e * 0.75, xa + (pos[1] + 6) * s + 12, cy + e + 6, 'moer M8, ISO 4032 (2×, koopdeel)', 'R', fs=10.5)
    schrijf_step(deel, m['shape'], [(m['bb'][0] + m['bb'][3]) / 2, (m['bb'][1] + m['bb'][4]) / 2, z0], [0, 0, 1], [1, 0, 0], naam, L, D)
    klaar(fig, naam)

# ================================================================== FF-ST-06 steekpen met dwarsgat
def steekpen():
    nr, naam, ben = 'FF-ST-06', 'FF-ST-06_steekpen_trommel_d5x69,5', 'Steekpen van de trommel Ø5 × 69,5'
    m = meet(BRON_LIER + 'p04.brep'); deel = nr + ' ' + ben; L, D, d, X = 69.5, 5.0, 2.0, 20.0
    assert m['as'] == 1
    controle(deel, 'lengte', m['L'], L)
    hoofd = [k for k in m['cyl'] if abs(abs(k['d'][1]) - 1) < 1e-6]; gat = [k for k in m['cyl'] if abs(k['d'][1]) < 1e-6]
    assert len(hoofd) == 1 and len(gat) == 1 and len(m['kegel']) == 0
    controle(deel, 'diameter pen', 2 * hoofd[0]['r'], D); controle(deel, 'diameter dwarsgat', 2 * gat[0]['r'], d)
    g = gat[0]; yk = m['bb'][4]            # knopeind = y max (knop op y = 115)
    controle(deel, 'knopeind ligt op y = 125 (plaats van de knop)', yk, 125.0)
    controle(deel, 'dwarsgat: afstand tot het knopeind', yk - g['p'][1], X)
    controle(deel, 'dwarsgat: afstand tot het andere eind', g['p'][1] - m['bb'][1], L - X)
    dp = g['p'] - hoofd[0]['p']; kruis = np.cross(hoofd[0]['d'], g['d'])
    controle(deel, 'dwarsgat: afstand tussen as van het gat en as van de pen', abs(np.dot(dp, kruis)) / np.linalg.norm(kruis), 0.0)
    controle(deel, 'dwarsgat: hoek met de as van de pen', math.degrees(math.acos(abs(np.dot(hoofd[0]['d'], g['d'])))), 90.0)
    controle(deel, 'dwarsgat loopt helemaal door (lengte van het gatvlak >= diameter pen)', min(abs(g['v'][1] - g['v'][0]), D), D)
    dw = meet(BRON_LIER + 'p05.brep')
    controle(deel, 'dwarspen ligt op de as van het dwarsgat', float(np.linalg.norm(np.cross(dw['cyl'][0]['p'] - g['p'], g['d']))), 0.0)
    notes = ['Functie: steekpen die de koppelschijf met de trommel koppelt.',
             'De geprinte veer duwt de pen in een van de 6 gaten van de trommel.',
             'Links = eind in de knop. Het gat draagt de dwarspen FF-ST-07.',
             'Gat Ø2 H7 doorgeboord en geruimd, door het hart van de pen',
             '(symmetrie 0,1). Gat aan beide kanten ontbramen.',
             'Mag uit blanke staf Ø5 h9: afkorten, boren, ontbramen.'] + ALG + MAT
    fig, ax = maak_blad(nr, ben, '2:1', 1, massa_g(m['vol']), notes, ruw_extra=False, rev='B',
                        revs=[('A', 'Eerste uitgave', DATUM, 'M. Crets'), ('B', 'L 69,5 (langer penhuis)', DATUM, 'M. Crets')])
    s = 2; cy = 146.0; w = L * s; r = D * s / 2; xa = 52.0; xb = xa + w; xg = xa + X * s; rg = d * s / 2
    lijn(ax, [xa, xb, xb, xa, xa], [cy + r, cy + r, cy - r, cy - r, cy + r])
    lijn(ax, [xa - 6, xb + 6], [cy, cy], 'center')
    cirkel(ax, xg, cy, rg); lijn(ax, [xg, xg], [cy - r - 3, cy + r + 3], 'center')
    maat_v(ax, cy - r, cy + r, xa - 12, 'Ø5 h9', van=(xa, xa), afw=('0', MIN + '0,030'))
    maat_h(ax, xa, xg, cy - r - 12, '20 ±0,1', van=(cy - r, cy - r - 3))
    maat_h(ax, xa, xb, cy - r - 23, kom(L), van=(None, cy - r))
    lijn(ax, [xa, xa], [cy - r - 12, cy - r - 25], 'thin')
    verwijs(ax, xg + rg * math.cos(math.radians(50)), cy + rg * math.sin(math.radians(50)), xg + 22, cy + r + 19, '\u00d82 H7', 'R', afw=('+0,010', '0'), na='doorgeboord')
    # snijvlak A-A door het gat
    lijn(ax, [xg, xg], [cy + r + 5, cy + r + 10], 'vis'); lijn(ax, [xg, xg], [cy - r - 4.2, cy - r - 8.2], 'vis')
    for yy in (cy + r + 8.5, cy - r - 6.7):
        lijn(ax, [xg, xg + 7], [yy, yy], 'thin'); pijl(ax, xg + 7, yy, 0)
    tekst(ax, xg - 5.5, cy + r + 6.2, 'A', FS); tekst(ax, xg + 8.5, cy - r - 8.4, 'A', FS)
    # doorsnede A-A op 5:1 (kijkrichting naar links: staat links in Europese projectie, hier apart gezet met naam)
    k = 5; sx = 232.0; sy = 108.0; R = D * k / 2; h = d * k / 2; a0 = math.degrees(math.asin(h / R))
    for sgn in (1, -1):
        hk = np.radians(np.linspace(a0, 180 - a0, 60)); pts = [(sx + R * math.cos(a), sy + sgn * R * math.sin(a)) for a in hk]
        lijn(ax, [p[0] for p in pts] + [pts[0][0]], [p[1] for p in pts] + [pts[0][1]]); arceer(ax, pts, 1.8)
    for sgn in (1, -1):
        hk = np.radians(np.linspace(-a0, a0, 20)); lijn(ax, [sx + sgn * R * math.cos(a) for a in hk], [sy + R * math.sin(a) for a in hk])
    lijn(ax, [sx - R - 4, sx + R + 4], [sy, sy], 'center'); lijn(ax, [sx, sx], [sy - R - 4, sy + R + 4], 'center')
    tekst(ax, sx, sy + R + 8, 'A-A (5:1)', FS, ha='center')
    maat_v(ax, sy - h, sy + h, sx - R - 9, 'Ø2 H7', van=(sx - R * math.cos(math.radians(a0)), sx - R * math.cos(math.radians(a0))), buiten=True, tekst_y=sy)
    # STEP: nulpunt op het knopeind, as naar +X, gat langs Y
    schrijf_step(deel, m['shape'], [hoofd[0]['p'][0], yk, hoofd[0]['p'][2]], [0, -1, 0], [0, 0, 1], naam, L, D)
    klaar(fig, naam)

if __name__ == '__main__':
    import nieuw_v2
    nieuw_v2.pen_Q_B(); nieuw_v2.vangpen_B()
    if False: ronde_pen('FF-ST-02', 'FF-ST-02_vangpen_d8x60', 'Vangpen Ø8 × 60', BRON_SLOT + '090.brep', 60.0, 8.0, 0.5, 2, 'Ø8 g6', (MIN + '0,005', MIN + '0,014'), 'Ra 1,6', 1,
              ['Functie: vangpen in de vork van het armblok.',
               'Draagt de vangrol: kogellager 608-2RS (boring Ø8) en',
               '4 afstandsbussen. Zit in de geprinte vorkhelften.',
               'Ø8 g6: schuifpassing in de binnenring van het lager.',
               'Lager moet met de hand op de pen schuiven, zonder speling.'] + ALG + MAT)
    m3 = meet(BRON_SLOT + '076.brep'); m4 = meet(BRON_SLOT + '114.brep')
    controle('FF-ST-03', 'as searrol en as rol touw-sear: zelfde volume', m3['vol'], m4['vol'], 1e-6)
    controle('FF-ST-03', 'as searrol en as rol touw-sear: zelfde lengte', m3['L'], m4['L'], 1e-6)
    controleer_ronde_pen('FF-ST-03 (114.brep, as rol touw-sear)', m4, 16.0, 8.0, 0.5)
    ronde_pen('FF-ST-03', 'FF-ST-03_as_searrol_en_rol_touwsear_d8x16', 'As searrol en as rol touw-sear Ø8 × 16', BRON_SLOT + '076.brep', 16.0, 8.0, 0.5, 5, 'Ø8 g6', (MIN + '0,005', MIN + '0,014'), 'Ra 1,6', 2,
              ['2 stuks, identiek:',
               '1) as van de searrol (in de sear),',
               '2) as van de rol van de touw-sear (in de rope_sear).',
               'Elke as draagt een kogellager 608-2RS (boring Ø8).',
               'Ø8 g6: schuifpassing in de binnenring van het lager.',
               'De einden zitten in geprinte gaten.'] + ALG + MAT)
    ronde_pen('FF-ST-04', 'FF-ST-04_veiligheidspin_d8x55', 'Veiligheidspin Ø8 × 55', BRON_SLOT + '118.brep', 55.0, 8.0, 0.5, 2, 'Ø8 h9', ('0', MIN + '0,036'), None, 1,
              ['Functie: veiligheidspin. Blokkeert de haak in het frame.',
               'Schuift met speling door geprinte gaten (frame en haak).',
               'Een eind zit vast in de geprinte handgreep.',
               'Mag uit blanke staf Ø8 h9: afkorten en afschuinen.',
               'De pen moet vlot schuiven: geen bramen, geen krassen.'] + ALG + MAT)
    aanslagstaaf()
    steekpen()
    md = meet(BRON_LIER + 'p05.brep'); mp = meet(BRON_LIER + 'p04.brep')
    hp = [k for k in mp['cyl'] if abs(abs(k['d'][1]) - 1) < 1e-6][0]
    controle('FF-ST-07', 'dwarspen steekt aan beide kanten even ver uit (midden op de as van de pen)', (md['bb'][0] + md['bb'][3]) / 2, hp['p'][0])
    controle('FF-ST-07', 'uitsteek per kant = (12 - 5) / 2', (md['L'] - 2 * hp['r']) / 2, 3.5)
    ronde_pen('FF-ST-07', 'FF-ST-07_dwarspen_d2x12', 'Dwarspen Ø2 × 12', BRON_LIER + 'p05.brep', 12.0, 2.0, 0, 10, 'Ø2 m6', ('+0,008', '+0,002'), None, 1,
              ['Functie: dwarspen in de steekpen FF-ST-06 (gat Ø2 H7).',
               'Steekt aan elke kant 3,5 mm uit. Rust op de kop van het',
               'penhuis als de knop is uitgetrokken en gedraaid.',
               'Moet vast zitten: inpersen en borgen met borgmiddel.',
               'Mag een koopdeel zijn: cilinderpen ISO 2338 - 2 m6 × 12 - St.'] + ALG + MAT)
    schrijf_controle(os.path.join(MET, 'controle_maten_metaal.txt'), 'Controle van de maten op de tekeningen tegen de BREP-geometrie (mm)')
    print(len(CONTROLE), 'controles, alle ok')
