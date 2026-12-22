# -*- coding: utf-8 -*-
"""Hulpfuncties voor de werkplaatstekeningen van Farmafly (matplotlib, alles in mm op het blad)."""
import math, os
import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams.update({'pdf.fonttype': 42, 'font.family': 'DejaVu Sans', 'lines.scale_dashes': False,
                            'lines.solid_capstyle': 'butt', 'lines.dash_capstyle': 'butt'})
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Arc
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

MM = 72 / 25.4                       # punten per mm
FS = 13.6                            # maatcijfers: hoofdletterhoogte 3,5 mm (DejaVu Sans)
FS_TOL = 9.8                         # afwijkingen: 2,5 mm
FS_N = 9.3                           # notities
FS_L = 6.2                           # labels in het titelblok
LW = {'vis': 0.5 * MM, 'thin': 0.25 * MM, 'center': 0.25 * MM, 'hidden': 0.25 * MM, 'phantom': 0.25 * MM}
DASH = {'vis': None, 'thin': None,
        'center': (0, (9 * MM, 1.2 * MM, 0.6 * MM, 1.2 * MM)),
        'hidden': (0, (3 * MM, 1.2 * MM)),
        'phantom': (0, (4.5 * MM, 0.9 * MM, 0.5 * MM, 0.9 * MM, 0.5 * MM, 0.9 * MM))}
PIJL = 3.0
_FP = FontProperties(family='DejaVu Sans')
FORMAAT = {'A4': (297.0, 210.0), 'A3': (420.0, 297.0)}

def kom(v, nd=None):
    """getal met decimale komma, zonder overbodige nullen"""
    if nd is None:
        s = ('%.3f' % v).rstrip('0').rstrip('.')
    else:
        s = '%.*f' % (nd, v)
    return s.replace('.', ',').replace('-', '−')

def tw(s, fs=FS):
    if not s: return 0.0
    return TextPath((0, 0), s, size=fs, prop=_FP).get_extents().width / MM

def blad(fmt='A4'):
    W, H = FORMAAT[fmt]
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect('equal'); ax.axis('off')
    ax.W, ax.H = W, H
    ax.kader = (20.0, 10.0, W - 10.0, H - 10.0)
    x0, y0, x1, y1 = ax.kader
    lijn(ax, [x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], 'vis')
    for (a, b, c, d) in ((W / 2, 5, W / 2, 10), (W / 2, H - 10, W / 2, H - 5), (W - 10, H / 2, W - 5, H / 2), (15, H / 2, 20, H / 2)):
        lijn(ax, [a, c], [b, d], 'thin')            # centreertekens
    return fig, ax

def lijn(ax, xs, ys, soort='vis', **kw):
    ln, = ax.plot(xs, ys, color='k', lw=LW[soort], solid_joinstyle='miter', **kw)
    if DASH[soort]: ln.set_linestyle(DASH[soort])
    return ln

def cirkel(ax, x, y, r, soort='vis'):
    c = Circle((x, y), r, fill=False, ec='k', lw=LW[soort]); 
    if DASH[soort]: c.set_linestyle(DASH[soort])
    ax.add_patch(c); return c

def boog(ax, x, y, r, a1, a2, soort='vis'):
    a = Arc((x, y), 2 * r, 2 * r, theta1=a1, theta2=a2, ec='k', lw=LW[soort]); ax.add_patch(a); return a

def tekst(ax, x, y, s, fs=FS_N, ha='left', va='baseline', rot=0, **kw):
    return ax.text(x, y, s, fontsize=fs, ha=ha, va=va, rotation=rot, color='k', rotation_mode='anchor', **kw)

def pijl(ax, x, y, hoek):
    """gevulde pijlpunt met de punt op (x, y); hoek = richting waarin de pijl wijst (graden)"""
    a = math.radians(hoek); c, s = math.cos(a), math.sin(a); b = 0.45
    p = [(x, y), (x - PIJL * c + b * s, y - PIJL * s - b * c), (x - PIJL * c - b * s, y - PIJL * s + b * c)]
    ax.add_patch(Polygon(p, closed=True, fc='k', ec='k', lw=0.2))

def maattekst(ax, x, y, hoofd, afw=None, rot=0, na=''):
    """maattekst gecentreerd op (x, y) = midden van de onderkant van de tekst.
    afw = (boven, onder): afwijkingen kleiner en boven elkaar, tussen haakjes."""
    if afw:
        wa = max(tw(afw[0], FS_TOL), tw(afw[1], FS_TOL)); wh = tw(hoofd); wp = tw('(')
        tot = wh + 1.2 + wp + 0.4 + wa + 0.4 + wp
    else:
        tot = tw(hoofd)
    if na: tot += 2.0 + tw(na)
    ux, uy = (1, 0) if rot == 0 else (0, 1)          # leesrichting
    nx, ny = (0, 1) if rot == 0 else (-1, 0)         # 'boven'
    def zet(s, d, hoog, fs):
        ax.text(x + ux * d + nx * hoog, y + uy * d + ny * hoog, s, fontsize=fs, rotation=rot, ha='left', va='baseline', rotation_mode='anchor', color='k')
    d = -tot / 2
    zet(hoofd, d, 0, FS)
    if afw:
        d += tw(hoofd) + 1.2; zet('(', d, 0, FS); d += wp + 0.4
        zet(afw[0], d + wa - tw(afw[0], FS_TOL), 2.6, FS_TOL); zet(afw[1], d + wa - tw(afw[1], FS_TOL), -0.9, FS_TOL)
        d += wa + 0.4; zet(')', d, 0, FS); d += wp
    else: d += tw(hoofd)
    if na: zet(na, d + 2.0, 0, FS)
    return tot

def maat_h(ax, x1, x2, y, hoofd, van=None, afw=None, buiten=None, tekst_x=None):
    """horizontale maat. van = (ya, yb): y waar de hulplijnen vertrekken (bij x1 en x2)."""
    if x2 < x1: x1, x2 = x2, x1; van = (van[1], van[0]) if van else None
    if van:
        for xx, yy in ((x1, van[0]), (x2, van[1])):
            if yy is None: continue
            s = 1 if y > yy else -1
            lijn(ax, [xx, xx], [yy + s * 0.8, y + s * 2], 'thin')
    tot = tw(hoofd) + (tw('()') + max(tw(afw[0], FS_TOL), tw(afw[1], FS_TOL)) + 2 if afw else 0)
    span = x2 - x1
    binnen = span >= 2 * PIJL + 2 if buiten is None else not buiten
    past = span >= tot + 2
    xl, xr = (x1, x2) if binnen else (x1 - PIJL - 2.5, x2 + PIJL + 2.5)
    if not past: xr = x2 + (0 if binnen else PIJL) + tot + 3
    lijn(ax, [xl, xr], [y, y], 'thin')
    if binnen: pijl(ax, x1, y, 180); pijl(ax, x2, y, 0)
    else: pijl(ax, x1, y, 0); pijl(ax, x2, y, 180)
    maattekst(ax, (x1 + x2) / 2 if past else xr - tot / 2 - 0.5, y + 1.0, hoofd, afw)

def maat_v(ax, y1, y2, x, hoofd, van=None, afw=None, buiten=None, tekst_y=None):
    """verticale maat, tekst links van de maatlijn, leesbaar van rechts. van = (xa, xb)."""
    if y2 < y1: y1, y2 = y2, y1; van = (van[1], van[0]) if van else None
    if van:
        for yy, xx in ((y1, van[0]), (y2, van[1])):
            if xx is None: continue
            s = 1 if x > xx else -1
            lijn(ax, [xx + s * 0.8, x + s * 2], [yy, yy], 'thin')
    if buiten is None: buiten = (y2 - y1) < 2 * PIJL + 2
    ym = (y1 + y2) / 2 if tekst_y is None else tekst_y
    if not buiten:
        lijn(ax, [x, x], [y1, y2], 'thin'); pijl(ax, x, y1, 270); pijl(ax, x, y2, 90)
    else:
        lijn(ax, [x, x], [y1 - PIJL - 2.5, y2 + PIJL + 2.5], 'thin'); pijl(ax, x, y1, 90); pijl(ax, x, y2, 270)
    maattekst(ax, x - (3.4 if afw else 2.6), ym, hoofd, afw, rot=90)

def verwijs(ax, px, py, ex, ey, s, kant='R', afw=None, fs=FS, punt=True, na=''):
    """verwijslijn met pijl op (px, py), knik op (ex, ey), tekst op een plankje naar rechts (R) of links (L)"""
    w = tw(s, fs) + (tw('()') + max(tw(afw[0], FS_TOL), tw(afw[1], FS_TOL)) + 2 if afw else 0) + (2 + tw(na) if na else 0)
    lijn(ax, [px, ex], [py, ey], 'thin')
    if punt: pijl(ax, px, py, math.degrees(math.atan2(py - ey, px - ex)))
    x2 = ex + (w + 2 if kant == 'R' else -(w + 2))
    lijn(ax, [ex, x2], [ey, ey], 'thin')
    if fs == FS: maattekst(ax, (ex + x2) / 2, ey + 1.0, s, afw, na=na)
    else: tekst(ax, (ex + x2) / 2, ey + 1.0, s, fs, ha='center')

def ruwheid(ax, x, y, s='Ra 3,2', k=1.0, fs=11.5, bewerkt=True, plank=True):
    """ruwheidssymbool (ISO 21920-1 / ISO 1302), punt op (x, y) op het oppervlak, materiaal wegnemen verplicht"""
    h1, h2 = 5.0 * k, 10.5 * k; t = math.tan(math.radians(60))
    lijn(ax, [x - h1 / t, x, x + h2 / t], [y + h1, y, y + h2], 'thin')
    if bewerkt: lijn(ax, [x - h1 / t, x + h1 / t], [y + h1, y + h1], 'thin')
    if plank and s:
        w = tw(s, fs * k)
        xs = x + h2 / t + 0.4 * k
        lijn(ax, [x + h2 / t, xs + w + 1], [y + h2, y + h2], 'thin')
        tekst(ax, xs, y + h1 + 1.2 * k, s, fs * k)
        return xs + w + 1
    return x + h2 / t

def randsymbool(ax, x, y, s='−0,3', k=1.0, fs=10):
    """symbool voor randen van onbepaalde vorm (ISO 13715)"""
    lijn(ax, [x, x + 3 * k], [y, y + 4 * k], 'thin')                       # verwijslijn
    lijn(ax, [x + 3 * k, x + 3 * k], [y + 4 * k, y + 8.5 * k], 'thin')         # staande lijn
    lijn(ax, [x + 3 * k, x + 3 * k + tw(s, fs * k) + 3 * k], [y + 4 * k, y + 4 * k], 'thin')
    tekst(ax, x + 4.2 * k, y + 5.0 * k, s, fs * k)

def projectie(ax, x, y, k=1.0):
    """symbool Europese projectie (eerste kwadrant), ISO 5456-2: afgeknotte kegel links, cirkels rechts"""
    lijn(ax, [x, x + 8 * k, x + 8 * k, x, x], [y - 2 * k, y - 4 * k, y + 4 * k, y + 2 * k, y - 2 * k], 'vis')
    lijn(ax, [x - 1.5 * k, x + 9.5 * k], [y, y], 'center')
    cx = x + 16 * k
    cirkel(ax, cx, y, 4 * k); cirkel(ax, cx, y, 2 * k)
    lijn(ax, [cx - 5.5 * k, cx + 5.5 * k], [y, y], 'thin'); lijn(ax, [cx, cx], [y - 5.5 * k, y + 5.5 * k], 'thin')

def past_fs(s, breedte, fs, fmin=6.5):
    while fs > fmin and tw(s, fs) > breedte: fs -= 0.25
    return fs

def titelblok(ax, x1, y0, rijen):
    """rijen van onder naar boven: (hoogte, [(label, waarde of functie(ax,x,y,b,h), breedte, fontsize), ...]); rechts uitgelijnd op x1"""
    y = y0
    breedte = sum(c[2] for c in rijen[0][1]); x0 = x1 - breedte
    for h, cellen in rijen:
        assert abs(sum(c[2] for c in cellen) - breedte) < 1e-6, [c[0] for c in cellen]
        x = x0
        for label, waarde, b, fs in cellen:
            lijn(ax, [x, x + b, x + b, x, x], [y, y, y + h, y + h, y], 'thin')
            tekst(ax, x + 1.0, y + h - 2.6, label, FS_L)
            if callable(waarde): waarde(ax, x, y, b, h)
            elif waarde:
                f = past_fs(waarde, b - 2.4, fs)
                tekst(ax, x + 1.3, y + (h - 3.2) / 2 - f * 0.36 / MM + 0.2, waarde, f)
            x += b
        y += h
    lijn(ax, [x0, x1, x1, x0, x0], [y0, y0, y, y, y0], 'vis')
    return x0, y

def revisietabel(ax, x1, y0, rijen, b=(10, 48, 24, 24)):
    x0 = x1 - sum(b); h = 5.5
    kop = ('Rev.', 'Omschrijving', 'Datum', 'Getekend')
    for i, r in enumerate(list(rijen) + [kop]):
        x = x0
        for j, s in enumerate(r):
            lijn(ax, [x, x + b[j], x + b[j], x, x], [y0 + i * h, y0 + i * h, y0 + (i + 1) * h, y0 + (i + 1) * h, y0 + i * h], 'thin')
            tekst(ax, x + 1.2, y0 + i * h + 1.5, s, FS_L if r is kop else 8.2)
            x += b[j]
    return x0, y0 + h * (len(rijen) + 1)

def notities(ax, x0, y0, x1, y1, regels, kop='Opmerkingen', fs=FS_N, steek=4.75):
    lijn(ax, [x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], 'thin')
    tekst(ax, x0 + 1.0, y1 - 2.6, kop, FS_L)
    breed = max(tw(r, fs) for r in regels)
    f = fs
    while breed * f / fs > (x1 - x0 - 3) and f > 6.5: f -= 0.2
    nodig = len(regels) * steek + 4.5
    if nodig > (y1 - y0): steek = (y1 - y0 - 4.5) / len(regels)
    y = y1 - 4.2 - steek + 1.0
    for r in regels:
        tekst(ax, x0 + 1.5, y, r, f); y -= steek
    return f, steek

def arceer(ax, punten, stap=1.6):
    """arcering 45 graden binnen de veelhoek 'punten'"""
    pol = Polygon(punten, closed=True, fc='none', ec='none'); ax.add_patch(pol)
    xs = [p[0] for p in punten]; ys = [p[1] for p in punten]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); d = (y1 - y0)
    x = x0 - d
    while x < x1:
        ln = lijn(ax, [x, x + d], [y0, y1], 'thin'); ln.set_clip_path(pol); x += stap * math.sqrt(2)

def bewaar(fig, pdf, png):
    os.makedirs(os.path.dirname(pdf), exist_ok=True); os.makedirs(os.path.dirname(png), exist_ok=True)
    fig.savefig(pdf); fig.savefig(png, dpi=150); plt.close(fig)

# ---------------------------------------------------------------- controle van maten
CONTROLE = []
def controle(deel, naam, gemeten, nominaal, tol=0.005):
    ok = abs(gemeten - nominaal) <= tol
    CONTROLE.append((deel, naam, gemeten, nominaal, ok))
    if not ok: raise AssertionError('%s: %s gemeten %.4f, op tekening %.4f' % (deel, naam, gemeten, nominaal))
    return nominaal

def schrijf_controle(pad, kop):
    with open(pad, 'w', encoding='utf-8') as f:
        f.write(kop + '\n')
        f.write('%-34s %-44s %12s %12s  %s\n' % ('onderdeel', 'maat', 'gemeten', 'tekening', 'ok'))
        for d, n, g, nom, ok in CONTROLE:
            f.write('%-34s %-44s %12.4f %12.4f  %s\n' % (d, n, g, nom, 'ja' if ok else 'NEE'))
