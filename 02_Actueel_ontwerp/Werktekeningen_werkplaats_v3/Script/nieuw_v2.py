# -*- coding: utf-8 -*-
"""Rev. B van FF-ST-01 (pen Q met 2 groeven voor borgring DIN 6799-3,2) en FF-ST-02 (vangpen als schouderbout)."""
import math, os
import numpy as np, cadquery as cq
from tekenlib import *
import teken_metaal as T
MIN = T.MIN
NB='/home/claude/v13/out/'
REVS=[('A', 'Eerste uitgave', '14-12-2026', 'M. Crets')]

def cyls_y(m):  # cilindervlakken met as langs y: (r, ymin, ymax)
    out=[]
    for c in m['cyl']:
        if abs(abs(c['d'][1])-1)<1e-6:
            v0,v1=sorted(c['v']); y0=c['p'][1]+c['d'][1]*v0; y1=c['p'][1]+c['d'][1]*v1
            out.append((round(c['r'],4),min(y0,y1),max(y0,y1)))
    return out

def pen_Q_B():
    nr, naam, ben = 'FF-ST-01', 'FF-ST-01_pen_Q_D-pen_d4x19,4', 'Pen Q (as van de pal), D-pen Ø4 × 19,4'
    m = T.meet(NB + 'staal_pen_Q_D4x19,4.brep'); deel = nr + ' ' + ben
    L, D, H, dg, mg, tus = 19.4, 4.0, 3.5, 3.2, 0.64, 16.0
    bb = m['bb']; cz = 16.0
    controle(deel, 'lengte', bb[4] - bb[1], L)
    cy_ = cyls_y(m)
    hoofd = [c for c in cy_ if abs(c[0] - 2.0) < 1e-6]; groef = [c for c in cy_ if abs(c[0] - 1.6) < 1e-6]
    controle(deel, 'diameter (cilindervlak)', 2 * hoofd[0][0], D)
    controle(deel, 'aantal groeven', len(groef), 2, 0)
    controle(deel, 'groefdiameter', 2 * groef[0][0], dg)
    for g in groef: controle(deel, 'groefbreedte', g[2] - g[1], mg)
    gi = sorted(groef, key=lambda g: g[1])
    controle(deel, 'afstand tussen de binnenflanken van de groeven', gi[1][1] - gi[0][2], tus)
    controle(deel, 'groef: afstand buitenflank tot eind', bb[4] - gi[1][2], (L - tus) / 2 - mg)
    vl = [v for v in m['vlak'] if abs(v['n'][2] - 1) < 1e-6]
    controle(deel, 'afvlakking: vlak 1,5 boven het hart', max(v['p'][2] for v in vl) - cz, 1.5)
    controle(deel, 'afvlakking: hoogte over het vlak', bb[5] - bb[2], H)
    controle(deel, 'afschuining 0,3 x 45 (2 kegels)', len(m['kegel']), 2, 0)
    for k in m['kegel']: controle(deel, 'afschuining: hoek', abs(k['hoek']), 45.0)
    # STEP: as langs X, nulpunt op een eindvlak, vlak naar +Z
    T.schrijf_step(deel, m['shape'], [18.0, bb[1], cz], [0, 1, 0], [0, 0, 1], naam, L, D)
    notes = ['Functie: as van de pal (pen Q) in de haak. De pal draait op de pen.',
             'De pen schuift in het D-gat van de geprinte haak: de afvlakking',
             'belet meedraaien. 2 borgringen DIN 6799 - 3,2 (gekocht) houden',
             'de pen op zijn plaats: ze liggen tegen de buitenkant van de haak.',
             'Opening van de borgring naar de afvlakking.',
             'Draaien uit Ø5 of blanke staf Ø4 h9. Groeven insteken, vlak frezen.'] + T.ALG + T.MAT
    fig, ax = T.maak_blad(nr, ben, '5:1', 1, T.massa_g(m['vol']), notes, ruw_extra=False, rev='B',
                          revs=REVS + [('B', 'Groeven borgring, L 19,4', '14-12-2026', 'M. Crets')])
    s = 5; cy = 140.0; xa = 40.0; xb = xa + L * s; r = D / 2 * s; yt = cy + 1.5 * s; c = 0.3 * s; rg = dg / 2 * s
    g1a, g1b = xa + ((L - tus) / 2 - mg) * s, xa + (L - tus) / 2 * s
    g2a, g2b = xb - (L - tus) / 2 * s, xb - ((L - tus) / 2 - mg) * s
    # omtrek: boven = vlak (geen groef zichtbaar, groef Ø3,2 ligt buiten het vlak op 1,5), onder = rond met groeven
    onder = [(xa + c, cy - r), (g1a, cy - r), (g1a, cy - rg), (g1b, cy - rg), (g1b, cy - r), (g2a, cy - r), (g2a, cy - rg), (g2b, cy - rg), (g2b, cy - r), (xb - c, cy - r), (xb, cy - r + c)]
    pts = [(xa, cy - r + c)] + onder + [(xb, yt), (xa, yt), (xa, cy - r + c)]
    lijn(ax, [p[0] for p in pts], [p[1] for p in pts])
    for gx in (g1a, g1b, g2a, g2b): lijn(ax, [gx, gx], [cy - rg, yt], 'thin')
    lijn(ax, [xa + c, xa + c], [cy - r, yt], 'thin'); lijn(ax, [xb - c, xb - c], [cy - r, yt], 'thin')
    lijn(ax, [xa - 6, xb + 6], [cy, cy], 'center')
    maat_h(ax, xa, xb, cy - r - 30, kom(L), van=(cy - r + c, cy - r + c))
    maat_h(ax, g1b, g2a, cy - r - 18, kom(tus), van=(cy - rg, cy - rg), afw=('+0,1', '0'))
    maat_h(ax, g2a, g2b, yt + 9, kom(mg), van=(yt, yt), afw=('+0,05', '0'), buiten=True)
    verwijs(ax, g1a + (g1b - g1a) / 2, cy - rg - 0.5, xa - 2, cy - r - 43, '2× Ø3,2 h11', 'R', afw=('0', MIN + '0,06'), na='(DIN 6799 - 3,2)')
    verwijs(ax, xa + c / 2, cy - r + c / 2, xa - 6, cy + r + 18, '2× 0,3 × 45°', 'R')
    # snijvlak A-A en doorsnede (zelfde als rev. A)
    xs = xa + L * s / 2
    lijn(ax, [xs, xs], [cy - r - 6, yt + 8], 'center')
    lijn(ax, [xs, xs], [yt + 4, yt + 9], 'vis'); lijn(ax, [xs, xs], [cy - r - 7, cy - r - 2], 'vis')
    for yy in (yt + 7.5, cy - r - 5.5):
        lijn(ax, [xs, xs + 7], [yy, yy], 'thin'); pijl(ax, xs + 7, yy, 0)
    tekst(ax, xs - 5.5, yt + 5.2, 'A', FS); tekst(ax, xs - 5.5, cy - r - 8.5, 'A', FS)
    sx = 218.0; bvlak = 2 * math.sqrt(4 - 1.5 ** 2); hw = bvlak / 2 * s
    a0 = math.degrees(math.atan2(1.5, bvlak / 2)); hk = np.radians(np.linspace(180 - a0, 360 + a0, 120))
    P_ = [(sx + r * math.cos(a), cy + r * math.sin(a)) for a in hk]
    lijn(ax, [p[0] for p in P_] + [P_[0][0]], [p[1] for p in P_] + [P_[0][1]]); arceer(ax, P_, 1.8)
    lijn(ax, [sx - r - 4, sx + r + 4], [cy, cy], 'center'); lijn(ax, [sx, sx], [cy - r - 4, cy + r + 2], 'center')
    tekst(ax, sx, yt + 22, 'A-A', FS, ha='center')
    maat_h(ax, sx - hw, sx + hw, yt + 9, '(%s)' % kom(round(bvlak, 2)), van=(yt, yt))
    maat_v(ax, cy - r, yt, sx - r - 12, kom(H), van=(sx, sx - hw), afw=('0', MIN + '0,1'))
    a = math.radians(-35)
    verwijs(ax, sx + r * math.cos(a), cy + r * math.sin(a), sx + r + 7, cy - r - 9, 'Ø4 h9', 'R', afw=('0', MIN + '0,030'))
    T.klaar(fig, naam)

def vangpen_B():
    nr, naam, ben = 'FF-ST-02', 'FF-ST-02_vangpen_schouderbout_d8x51_M6', 'Vangpen, schouderbout Ø8 × 51, M6'
    m = T.meet(NB + 'staal_vangpen_schouderbout_d8x51_M6.brep'); deel = nr + ' ' + ben
    LK, DK, LS, DS, LD, DD, DU, LU, SB, SD = 5.5, 13.0, 51.0, 8.0, 11.0, 6.0, 4.9, 1.5, 1.6, 2.5
    L = LK + LS + LD; bb = m['bb']
    controle(deel, 'totale lengte', bb[4] - bb[1], L)
    cy_ = cyls_y(m); by = {}
    for r_, y0, y1 in cy_: by.setdefault(r_, []).append((y0, y1))
    controle(deel, 'kop: diameter', 2 * max(by), DK)
    kop = by[6.5][0]; sch = by[4.0][0]; dr = by[3.0][0]; uit = by[2.45][0]
    controle(deel, 'kop: hoogte (cilinder + afschuining 0,5)', sch[0] - bb[1], LK)
    controle(deel, 'schouder: diameter', 8.0, DS); controle(deel, 'schouder: lengte', sch[1] - sch[0], LS)
    controle(deel, 'draad: buitendiameter', 6.0, DD); controle(deel, 'draad: lengte vanaf de schouder', bb[4] - sch[1], LD)
    controle(deel, 'draaduitloop: diameter', 2 * 2.45, DU); controle(deel, 'draaduitloop: breedte', uit[1] - uit[0], LU)
    vl = [v for v in m['vlak'] if abs(abs(v['n'][2]) - 1) < 1e-6]
    zs = sorted(v['p'][2] for v in vl); controle(deel, 'sleuf: breedte', zs[-1] - zs[0], SB)
    sv = [v for v in m['vlak'] if abs(abs(v['n'][1]) - 1) < 1e-6 and abs(v['p'][1] - (bb[1] + SD)) < 1e-6]
    controle(deel, 'sleuf: diepte (bodemvlak gevonden)', len(sv), 1, 0)
    T.schrijf_step(deel, m['shape'], [0.0, bb[1], 0.0], [0, 1, 0], [0, 0, 1], naam, L, DK)
    notes = ['Functie: vangpen (as van de vangrol) in de vork van het armblok.',
             'Kop tegen de buitenkant van fork_R, schouder tot tegen de binnen-',
             'kant van fork_L, borgmoer ISO 10511 - M6 (gekocht) op fork_L.',
             'Ø8 g6: schuifpassing in de binnenring van het 608-lager.',
             'De schouderlengte 51 is de afstand tussen die 2 vlakken.',
             'Draad M6-6g met snijplaat. Sleuf voor schroevendraaier.'] + T.ALG + T.MAT
    fig, ax = T.maak_blad(nr, ben, '2:1', 1, T.massa_g(m['vol']), notes, ruw_extra=True, rev='B',
                          revs=REVS + [('B', 'Schouderbout + borgmoer', '14-12-2026', 'M. Crets')])
    s = 2; cy = 146.0; xa = 52.0
    xk = xa + LK * s; xsch = xk + LS * s; xe = xsch + LD * s; rk, rs, rd, ru = DK / 2 * s, DS / 2 * s, DD / 2 * s, DU / 2 * s
    ck = 0.5 * s; xu = xsch + LU * s; rkern = 4.917 / 2 * s; cd = 0.5 * s
    pts = [(xa, cy - rk + ck), (xa + ck, cy - rk), (xk, cy - rk), (xk, cy - rs), (xsch, cy - rs), (xsch, cy - ru), (xu, cy - ru), (xu, cy - rd), (xe - cd, cy - rd), (xe, cy - rd + cd),
           (xe, cy + rd - cd), (xe - cd, cy + rd), (xu, cy + rd), (xu, cy + ru), (xsch, cy + ru), (xsch, cy + rs), (xk, cy + rs), (xk, cy + rk), (xa + ck, cy + rk), (xa, cy + rk - ck)]
    # sleuf aan het kopeind (breedte 1,6 in deze richting, diepte 2,5)
    hb = SB / 2 * s; sd = SD * s
    kop_l = [(xa, cy + rk - ck), (xa, cy + hb), (xa + sd, cy + hb), (xa + sd, cy - hb), (xa, cy - hb), (xa, cy - rk + ck)]
    lijn(ax, [p[0] for p in pts], [p[1] for p in pts])
    lijn(ax, [p[0] for p in kop_l], [p[1] for p in kop_l])
    lijn(ax, [xa + ck, xa + ck], [cy - rk, cy - hb], 'thin'); lijn(ax, [xa + ck, xa + ck], [cy + hb, cy + rk], 'thin')
    lijn(ax, [xu, xu], [cy - rd, cy + rd]); lijn(ax, [xe - cd, xe - cd], [cy - rd, cy + rd], 'thin')
    for sg in (1, -1): lijn(ax, [xu, xe - cd], [cy + sg * rkern, cy + sg * rkern], 'thin')     # kerndiameter
    lijn(ax, [xa - 6, xe + 6], [cy, cy], 'center')
    # maten
    maat_h(ax, xa, xk, cy + rk + 9, kom(LK), van=(cy + rk - ck, cy + rk))
    maat_h(ax, xk, xsch, cy + rk + 9, kom(LS), van=(None, cy + rs), afw=('+0,1', '0'))
    maat_h(ax, xsch, xe, cy + rk + 9, kom(LD), van=(None, cy + rd))
    maat_h(ax, xa, xe, cy - rk - 14, kom(L), van=(cy - rk + ck, cy - rd + cd))
    maat_h(ax, xsch, xu, cy - rk - 4, kom(LU), van=(cy - ru, cy - ru), buiten=True)
    maat_v(ax, cy - rk, cy + rk, xa - 12, 'Ø13', van=(xa + ck, xa + ck))
    verwijs(ax, xk + (xsch - xk) * 0.82, cy + rs, xk + (xsch - xk) * 0.82 + 8, cy + rk + 24, 'Ø8 g6', 'R', afw=(MIN + '0,005', MIN + '0,014'))
    verwijs(ax, (xu + xe) / 2, cy + rd, (xu + xe) / 2 + 4, cy - rk - 26, 'M6', 'R', na='6g')
    verwijs(ax, xu - 1, cy - ru, xsch - 25, cy - rk - 26, 'Ø4,9', 'L')
    verwijs(ax, xa + 1.0, cy + hb, xa + 14, cy + rk + 22, 'sleuf 1,6 × 2,5', 'R', fs=10.5)
    verwijs(ax, xe - cd / 2, cy + rd - cd / 2, xe + 6, cy + rd + 8, '0,5 × 45°', 'R', fs=10.5)
    ruwheid(ax, xk + (xsch - xk) * 0.25, cy + rs, 'Ra 1,6')
    # zicht op de kop (links geplaatst = van rechts gezien? Europees: zicht van links staat rechts)
    vx = xe + 34; cirkel(ax, vx, cy, rk); cirkel(ax, vx, cy, rd, 'hidden')
    lijn(ax, [vx - rk, vx + rk], [cy + hb, cy + hb]); lijn(ax, [vx - rk, vx + rk], [cy - hb, cy - hb])
    lijn(ax, [vx - rk - 4, vx + rk + 4], [cy, cy], 'center'); lijn(ax, [vx, vx], [cy - rk - 4, cy + rk + 4], 'center')
    T.klaar(fig, naam)
