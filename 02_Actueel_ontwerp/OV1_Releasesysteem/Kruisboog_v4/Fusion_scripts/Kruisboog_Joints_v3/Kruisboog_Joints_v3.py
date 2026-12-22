# -*- coding: utf-8 -*-
"""
GIP Kruisboog-release v3  |  Fusion 360 script: JOINTS + BEWEGINGSLIMIETEN

Werkt op 'Kruisboog_release_v3.step' (mm, x = naar de boog, z omhoog, y = breedte, P1 in de oorsprong).
Reductie i = 4 x 16 x 3 = 192.
  1. wat stilstaat: wand_L gegrond; wand_R, eindwand, afstandsbussen, klauwveer-huls, solenoideplaat,
     vaste pennen + borgclips, lagers in de wanden en de searveer Rigid aan wand_L
  2. pennen die meedraaien: Rigid aan hun onderdeel (pen P1 in de klauw; pen P2, searrolas, linkpen en de
     trekdraad L-B in de sear; trekdraad C-kap aan hefboom H; plunjerkap op de plunjer; pin in de safety handle)
  3. bewegende onderdelen met limieten (de aanslagen uit de CAD):
       klauw            draait rond P1   -2,1 (overslag: hiel op de klauwveer-huls) ... 60 graden (open-aanslag, v3.2)
       sear             draait rond P2    0 (aanslagpen) ... 21 graden (rust tegen de open klauw: 20,85)
       hefboom H        draait rond P3    0 ... 8,63 graden (= 4,5 mm plunjerslag, asin(4,5/30))
       plunjer          schuift in x      0 ... 4,5 mm (de spoel in)
       solenoide-slede  schuift in x     -5 ... 5 mm (luchtspleet instellen, zoals bij de trebuchet)
       klauwveer-stoter schuift in z     -0,7 ... 15,7 mm (volgt de hiel)
       veiligheidspin   schuift in y      0 ... 40 mm (eruit)
       searrol          draait vrij rond S
  4. de draairichting wordt automatisch getest: 'open' is altijd positief

Alles wat het script maakt begint met 'KB3_' en wordt bij een nieuwe run eerst verwijderd.
Het verandert niets aan de vorm van de onderdelen.
"""
import adsk.core, adsk.fusion, traceback, math, os

MM = 0.1
PREFIX = 'KB3_'
# ---------------- punten (mm) ----------------
P1, P2, P3 = (0, 0, 0), (41.5, 0, -59), (82, 0, -25)
S, L_, B, C = (40, 0, -19), (41.5, 0, -35), (82, 0, -35), (82, 0, -55)
SAFE = (55.5, 0, -19)
KV = (-15.5, 0, -10)

GROUND = 'wand_L'
JOINTS = [
    # (onderdeel, t.o.v., soort, punt, as, min, max, testpunt, (as, teken) van de positieve = open-beweging)
    ('klauw',            'wand_L',         'rev',   P1,   'Y', -2.1, 60.0, (40, 0, -4),     ('z', -1)),
    ('sear',             'wand_L',         'rev',   P2,   'Y',  0.0, 21.0, (40, 0, -19),    ('x', +1)),
    ('hefboom_H',        'wand_L',         'rev',   P3,   'Y',  0.0, 8.63, (82, 0, -55),    ('x', +1)),
    ('solenoid_slede',   'solenoid_plate', 'slide', C,    'X', -5.0, 5.0,  (130, 0, -60),   ('x', +1)),
    ('plunger',          'solenoid',       'slide', C,    'X',  0.0, 4.5,  (100, 0, -55),   ('x', +1)),
    ('klauwveer_stoter', 'klauwveer_huls', 'slide', KV,   'Z', -0.7, 15.7, (-15.5, 0, -10), ('z', +1)),
    ('safety_handle',    'wand_L',         'slide', SAFE, 'Y',  0.0, 40.0, (55.5, -55, -19), ('y', -1)),
    ('608_searrol',      'sear',           'rev',   S,    'Y', None, None, None, None),
]
RIGID = {
    'wand_L': ['wand_R', 'eindwand', 'klauwveer_huls', 'klauwveer_zigzag_geprint', 'solenoid_plate']
              + ['afstandsbus_%d' % i for i in range(1, 6)]
              + ['ISO4762_M3x16_flens_%d' % i for i in range(1, 5)]
              + ['pen_aanslag_sear_d6', 'borgclip_aanslag_sear', 'pen_klauw_open_d6', 'borgclip_klauw_open',
                 'pen_P3_d6', 'borgclip_P3', '608_P2_L', '608_P2_R',
                 'sear_leaf_spring_printed', 'pen_searveer_voet_d4'],
    'klauw': ['pen_P1_d8', 'borgclip_P1'],
    'sear': ['pen_P2_d8', 'borgclip_P2', 'staal_searrolas_8x16', 'pen_linkpen_d4', 'trekdraad_L_B'],
    'hefboom_H': ['trekdraad_C_kap'],
    'solenoid_slede': ['solenoid'] + ['ISO4762_M3x16_slede_%d' % i for i in range(1, 5)] + ['ISO4032_M3_slede_%d' % i for i in range(1, 5)],
    'plunger': ['plunjerkap'],
    'safety_handle': ['staal_veiligheidspin_8x55'],
}
CHECK = [('klauw', (30, 0, -4)), ('sear', P2), ('hefboom_H', P3), ('wand_L', (0, -13, -40))]
# =====================================================================================
app = adsk.core.Application.get(); ui = app.userInterface
LOG = []
def L(*a): LOG.append(' '.join(str(x) for x in a))
def P(p): return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)
AX = {'X': adsk.fusion.JointDirections.XAxisJointDirection,
      'Y': adsk.fusion.JointDirections.YAxisJointDirection,
      'Z': adsk.fusion.JointDirections.ZAxisJointDirection}

def find_occs(root):
    idx = {}
    for o in root.allOccurrences:
        for key in {o.component.name, o.name.split(':')[0], o.component.name.split(' (')[0]}:
            lst = idx.setdefault(key, [])
            if all(x.fullPathName != o.fullPathName for x in lst): lst.append(o)
    return idx

def pick(idx, name):
    c = idx.get(name, [])
    if not c:
        seen = {}
        for k, lst in idx.items():
            if k.lower() == name.lower():
                for o in lst: seen[o.fullPathName] = o
        c = list(seen.values())
    c = [o for o in c if o.bRepBodies.count > 0] or c
    return c[0] if len(c) == 1 else None

def cleanup(design, root):
    n = 0
    for comp in design.allComponents:
        for coll in (comp.asBuiltJoints, comp.joints):
            for j in [j for j in coll if j.name.startswith(PREFIX)]:
                try: j.deleteMe(); n += 1
                except Exception as e: L('kon niet verwijderen', e)
    for s in [s for s in root.sketches if s.name.startswith(PREFIX)]: s.deleteMe()
    return n

def other_joints(design, names):
    out = []
    for comp in design.allComponents:
        for coll in (comp.asBuiltJoints, comp.joints):
            for j in coll:
                if j.name.startswith(PREFIX): continue
                try: a = j.occurrenceOne.component.name; b = j.occurrenceTwo.component.name
                except Exception: continue
                if a in names or b in names: out.append('%s (%s - %s)' % (j.name, a, b))
    return out

def setv(j, kind, v):
    if kind == 'rev': j.jointMotion.rotationValue = math.radians(v)
    else: j.jointMotion.slideValue = v * MM

def detect_sign(j, kind, tp, exp):
    occ = j.occurrenceOne
    T0inv = occ.transform2.copy(); T0inv.invert()
    setv(j, kind, 5.0 if kind == 'rev' else 2.0); adsk.doEvents()
    q = P(tp); q.transformBy(T0inv); q.transformBy(occ.transform2)
    d = {'x': q.x / MM - tp[0], 'y': q.y / MM - tp[1], 'z': q.z / MM - tp[2]}[exp[0]]
    setv(j, kind, 0.0); adsk.doEvents()
    if abs(d) < 0.05: return 0, d
    return (1 if d * exp[1] > 0 else -1), d

def set_limits(j, kind, lo, hi, sign):
    jm = j.jointMotion
    lim = jm.rotationLimits if kind == 'rev' else jm.slideLimits
    f = math.radians if kind == 'rev' else (lambda v: v * MM)
    a, b = sorted((sign * f(lo), sign * f(hi)))
    lim.isMinimumValueEnabled = True; lim.minimumValue = a
    lim.isMaximumValueEnabled = True; lim.maximumValue = b
    lim.isRestValueEnabled = True; lim.restValue = 0.0

def run(context):
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design: ui.messageBox('Open eerst het kruisboog-design (Kruisboog_release_v3).'); return
        root = design.rootComponent
        n_del = cleanup(design, root)
        idx = find_occs(root)
        need = set([GROUND] + [j[0] for j in JOINTS] + [j[1] for j in JOINTS] + list(RIGID) + [n for v in RIGID.values() for n in v])
        missing = sorted(n for n in need if pick(idx, n) is None)
        bad = [n for n, p in CHECK if pick(idx, n) and not pick(idx, n).boundingBox.contains(P(p))]
        others = other_joints(design, need)
        msg = 'Onderdelen gevonden: %d   (oude KB-joints verwijderd: %d)\n' % (len(set(o.fullPathName for v in idx.values() for o in v)), n_del)
        if missing: msg += '\nNIET gevonden (worden overgeslagen):\n  ' + ', '.join(missing) + '\n'
        if bad: msg += '\nLET OP: niet meer op hun STEP-positie: ' + ', '.join(bad) + '\n(open de STEP opnieuw en verschuif niets)\n'
        if others: msg += '\nLET OP: er zijn al eigen joints (die kunnen dingen vastzetten):\n  ' + '\n  '.join(others[:8]) + '\n'
        msg += '\nJoints en limieten maken?'
        if ui.messageBox(msg, 'Kruisboog v3 - joints', adsk.core.MessageBoxButtonTypes.YesNoButtonType) != adsk.core.DialogResults.DialogYes: return

        for top in root.allOccurrences:
            if top.childOccurrences.count > 0 and top.bRepBodies.count == 0 and top.isGrounded:
                try: top.isGrounded = False; L('map los:', top.name)
                except Exception as e: L('map niet los', top.name, e)
        # Fusion grondt bij het openen van een STEP vaak het eerste onderdeel (hier de klauw): alles los behalve wand_L
        for o in root.allOccurrences:
            try:
                if o.isGrounded and o.component.name.split(' (')[0] != GROUND:
                    o.isGrounded = False; L('los (was gegrond):', o.name)
            except Exception as e: L('niet los', o.name, e)
        g = pick(idx, GROUND)
        if g: g.isGrounded = True; L('gegrond:', GROUND)

        ab = root.asBuiltJoints
        n_rigid = 0
        for base, kids in RIGID.items():
            ob = pick(idx, base)
            if not ob: continue
            for k in kids:
                ok_ = pick(idx, k)
                if not ok_: continue
                try:
                    ji = ab.createInput(ok_, ob, None); ji.setAsRigidJointMotion()
                    j = ab.add(ji); j.name = PREFIX + 'rigid_' + k; n_rigid += 1
                except Exception as e: L('rigid mislukt', k, e)

        sk = root.sketches.add(root.xYConstructionPlane); sk.name = PREFIX + 'jointpunten'; sk.isVisible = False
        rows, n_mov = [], 0
        for part, base, kind, pt, ax, lo, hi, tp, exp in JOINTS:
            op, ob = pick(idx, part), pick(idx, base)
            if not (op and ob): L('overgeslagen', part); continue
            try:
                # draaias = y-as door het punt; het punt mag op die as verschuiven (niet op de oorsprong van de schets)
                tries = [(pt[0], pt[1] - 20, pt[2]), (pt[0], pt[1] + 20, pt[2]), pt] if (kind == 'rev' and ax == 'Y') else [pt]
                for k_try, ptj in enumerate(tries):
                    try: op.isGrounded = False
                    except Exception: pass
                    geo = adsk.fusion.JointGeometry.createByPoint(sk.sketchPoints.add(sk.modelToSketchSpace(P(ptj))))
                    ji = ab.createInput(op, ob, geo)
                    if kind == 'rev': ji.setAsRevoluteJointMotion(AX[ax])
                    else: ji.setAsSliderJointMotion(AX[ax])
                    j = ab.add(ji); j.name = PREFIX + kind + '_' + part
                    if lo is None: break
                    sign, d = detect_sign(j, kind, tp, exp)
                    if sign != 0 or k_try == len(tries) - 1: break
                    L('!! %s beweegt niet met jointpunt %s: opnieuw met een ander punt op de as' % (part, ptj)); j.deleteMe()
                n_mov += 1
                if lo is None:
                    rows.append('%-18s vrij draaiend' % part); continue
                if sign == 0:
                    L('!! %s beweegt niet bij de test (gegrond of vast aan iets anders?)' % part); sign = 1
                    rows.append('!! %s BEWEEGT NIET: stuur me Kruisboog_Joints_v3_log.txt' % part)
                set_limits(j, kind, lo, hi, sign)
                try: j.attributes.add('GIP', 'sign', str(sign))
                except Exception: pass
                unit = 'graden' if kind == 'rev' else 'mm'
                rows.append('%-18s %s  %g ... %g %s  (richting %+d)' % (part, 'draait' if kind == 'rev' else 'schuift', lo, hi, unit, sign))
                L('joint', part, '->', base, lo, hi, 'teken', sign, 'test %.2f mm' % d)
            except Exception as e: L('joint mislukt', part, e)

        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Kruisboog_Joints_v3_log.txt')
        LOG.extend([''] + rows)
        open(out, 'w').write('\n'.join(LOG))
        ui.messageBox('Klaar: %d bewegende joints, %d vaste (rigid) joints.\n\n%s\n\nTesten: Assemble -> Drive Joints, of sleep aan de klauw.\n'
                      'Let op: de klauw kan in het echt pas open als de sear eerst weg is.\nDaarna: script Kruisboog_Animatie_v3 voor de video.\n\nLog: %s'
                      % (n_mov, n_rigid, '\n'.join(rows), out))
    except Exception:
        ui.messageBox('Fout:\n' + traceback.format_exc())
