# -*- coding: utf-8 -*-
"""
v13 (14-12-2026): zelfde joints als Treb12_1_Joints, met de nieuwe onderdelen van v13 (bladveren, pen Q met borgringen,
schouderbout + borgmoer, hefboom + huls + zigzagveer). De veren buigen niet mee in Fusion.

GIP Farmafly - armslot trebuchet versie 12  |  Fusion 360 script: JOINTS + BEWEGINGSLIMIETEN

Werkt op 'Trebuchet_Armslot_v13_Assemblage' (gewone of transparante STEP; mm, x rechts, z omhoog, pennen langs y).
  1. wat stilstaat: frame gegrond, alle vaste onderdelen Rigid aan het frame
  2. pennen, borgclips, lagers, bouten en veren: Rigid aan het onderdeel waar ze in zitten
  3. bewegende onderdelen: Revolute of Slider op de echte draaipunten, met limieten
     (de limieten zijn de aanslagen uit de CAD: haak 31,5 graden, sear 19 graden, ...)
  v12: geen link meer. De plunjer (met plunjerkap) schuift 0 ... 4,5 mm in de solenoide; de trekdraad hangt
     aan de sear (in het echt hangt hij slap na het lossen en trekt hij de plunjer terug als de sear terugdraait)
  4. de draairichting wordt automatisch getest: 'open' is altijd positief,
     je hoeft dus geen SIGN meer aan te passen

Alles wat het script maakt begint met 'AL_' en wordt bij een nieuwe run eerst verwijderd:
je mag het zo vaak runnen als je wil. Het verandert niets aan de vorm van de onderdelen.
"""
import adsk.core, adsk.fusion, traceback, math, os

MM = 0.1            # Fusion API werkt in cm
PREFIX = 'AL_'
ARM_UP = 150.0      # zo ver (mm) mag de arm omhoog schuiven

# ---------------- draaipunten (mm, assembly-coordinaten) ----------------
P1, Q, P2, S, LINK = (8, 0, -30), (18, 0, 16), (45.5, 0, -90), (44, 0, -47), (57, 0, -63)
H, S2, SR, PC = (-62, 44, 10), (-38.5, 44, 60), (-40, 44, 25), (-98, 44, -95)
CATCH = (0, 0, 0)

GROUND = 'frame'
# (onderdeel, beweegt t.o.v., soort, punt, as, min, max, testpunt, (as, teken) van de POSITIEVE beweging)
#   positief = de echte openrichting: haak open, sear weg van de haak, pawl wegklappen, arm omhoog,
#   veiligheidspin eruit, plunjer de spoel in, vinger open, touw-sear omhoog
JOINTS = [
    ('hook',            'frame',        'rev',   P1,   'Y',  0.0, 31.5,   (24, 0, -36),     ('z', -1)),
    ('pawl',            'hook',         'rev',   Q,    'Y',  0.0, 90.0,   (0, 0, 15),       ('z', -1)),
    ('sear',            'frame',        'rev',   P2,   'Y',  0.0, 19.0,   (45.5, 0, -60),   ('x', +1)),
    ('plunger',         'solenoid',     'slide', (85, 0, -63), 'X', 0.0, 4.5, (85, 0, -63), ('x', +1)),
    ('solenoid_slede',  'frame',        'slide', (110, 0, -75), 'X', -5.0, 5.0, (110, 0, -75), ('x', +1)),
    ('safety_handle',   'frame',        'slide', (30, 0, -4), 'Y', 0.0, 40.0, (30, -55, -4), ('y', -1)),
    ('fork_L',          'frame',        'slide', CATCH, 'Z', -3.5, ARM_UP, (0, 25, 30),     ('z', +1)),
    ('rope_finger',     'rope_housing', 'rev',   H,    'Y',  0.0, 50.0,   (-90, 44, 10),    ('z', -1)),
    ('rope_sear',       'rope_housing', 'rev',   S2,   'Y',  0.0, 19.0,   (0, 44, 60),      ('z', +1)),
    # vrij draaiende rollen (geen limiet)
    ('rope_pulley',          'frame',     'rev', PC,    'Y', None, None, None, None),
    ('608-2RS_searrol',      'sear',      'rev', S,     'Y', None, None, None, None),
    ('608-2RS_vangrol',      'fork_L',    'rev', CATCH, 'Y', None, None, None, None),
    ('608-2RS_touwsear_rol', 'rope_sear', 'rev', SR,    'Y', None, None, None, None),
]
RIGID = {
    'frame': ['voet_mdf_L1', 'voet_mdf_L2', 'voet_mdf_L3', 'katrol_bok', 'spacer_katrol_1', 'spacer_katrol_2']
             + ['ISO4762_M4x20_bok_%d' % i for i in (1, 2, 3, 4)] + ['ISO7089_M4_bok_%d' % i for i in (1, 2, 3, 4)]
             + ['ISO4032_M4_bok_%d' % i for i in (1, 2, 3, 4)]
             + ['ISO4014_M8x35_voet_1', 'ISO4014_M8x25_voet_2', 'ISO4014_M8x35_voet_3', 'ISO4014_M8x25_voet_4']
             + ['ISO7089_M8_voet_%d' % i for i in (1, 2, 3, 4)] + ['ISO7089_M8_voet_onder_%d' % i for i in (1, 2, 3, 4)]
             + ['ISO4032_M8_voet_%d' % i for i in (1, 2, 3, 4)]
             + ['solenoid_plate', 'trip_post', 'striker_rod', 'striker_nut_12', 'striker_nut_30',
                'ISO4014_M8x40_katrol', 'ISO4032_M8_katrol'] + ['ISO4762_M3x16_flens_%d' % i for i in (1, 2, 3, 4)]
             + ['hook_spring_printed', 'sear_leaf_spring_printed',
                'pen_P1_haak_d8', 'borgclip_P1_haak', 'pen_P2_sear_d8', 'borgclip_P2_sear',
                'pen_aanslag_haak_d6', 'borgclip_aanslag_haak', 'pen_aanslag_sear_d6', 'borgclip_aanslag_sear',
                'pen_haakveer_anker_d4', 'pen_searveer_voet_d4'],
    'solenoid_slede': ['solenoid'] + ['ISO4762_M3x16_slede_%d' % i for i in (1, 2, 3, 4)]
                      + ['ISO4032_M3_slede_%d' % i for i in (1, 2, 3, 4)],
    'fork_L': ['fork_R', 'arm_beam', 'spacer_3.6', 'spacer_-8.8', 'spacer_17.2', 'spacer_-22.4', 'rope_housing',
               'staal_vangpen_schouderbout_d8x51_M6', 'ISO10511_M6_borgmoer_vangpen', 'ISO4014_M8x100_arm_A', 'ISO7089_M8_arm_A_a', 'ISO7089_M8_arm_A_b',
               'ISO4032_M8_arm_A', 'ISO4014_M8x75_arm_B', 'ISO7089_M8_arm_B_a', 'ISO7089_M8_arm_B_b', 'ISO4032_M8_arm_B'],
    'rope_housing': ['touwveer_huls', 'touwveer_deksel', 'touwveer_zigzag_geprint', 'touwveer_stoter',
                     'ISO4762_M3x16_touwveer_1', 'ISO4762_M3x16_touwveer_2', 'inzetmoer_M3x4,5_touwveer_1', 'inzetmoer_M3x4,5_touwveer_2', 'pen_vingeras_d6', 'borgclip_vingeras', 'pen_touwsear_as_d6',
                     'borgclip_touwsear_as', 'pen_touwsear_aanslag_d4', 'borgclip_touwsear_aanslag',
                     'pen_vinger_aanslag_d5', 'borgclip_vinger_aanslag', 'pen_vinger_open_d5', 'borgclip_vinger_open'],
    'hook': ['staal_pen_Q_D4x19,4', 'DIN6799_3,2_pen_Q_1', 'DIN6799_3,2_pen_Q_2', 'palveer_bladveer_geprint_L', 'palveer_bladveer_geprint_R', 'pen_pawlaanslag_d5',
             'pen_haakveer_lip_d4', '608-2RS_P1_a', '608-2RS_P1_b'],
    'sear': ['pen_linkpen_d4', 'staal_searrolas_8x16', '608-2RS_P2_a', '608-2RS_P2_b', 'trekdraad_dyneema'],
    'plunger': ['plunjerkap'],
    'rope_finger': ['touwring_geprint'],
    'rope_pulley': ['608-2RS_grondkatrol'],   # rev. B: het lager draait mee met de grondkatrol
    'rope_sear': ['staal_touwsear_rolas_8x16', 'touwveer_hefboom'],
    'safety_handle': ['staal_veiligheidspin_8x55'],
}
# controle: deze punten moeten in de bounding box van het onderdeel liggen (anders is er iets verschoven)
CHECK = [('hook', P1), ('sear', P2), ('pawl', Q), ('fork_L', (0, 25, 30))]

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
    if not c:   # hoofdletter-ongevoelig, maar enkel als dat uniek is (sear vs. map 'Sear')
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
    """zet de joint even op +5 (graden of mm) en kijk of het testpunt de 'open'-kant op gaat"""
    occ = j.occurrenceOne
    T0inv = occ.transform2.copy(); T0inv.invert()
    setv(j, kind, 5.0); adsk.doEvents()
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
        if not design: ui.messageBox('Open eerst het armslot-design (v13).'); return
        root = design.rootComponent
        n_del = cleanup(design, root)
        idx = find_occs(root)

        need = set([GROUND] + [j[0] for j in JOINTS] + [j[1] for j in JOINTS] + list(RIGID) + [n for v in RIGID.values() for n in v])
        missing = sorted(n for n in need if pick(idx, n) is None)
        bad = [n for n, p in CHECK if pick(idx, n) and not pick(idx, n).boundingBox.contains(P(p))]
        others = other_joints(design, need)
        msg = 'Onderdelen gevonden: %d   (oude AL-joints verwijderd: %d)\n' % (len(set(o.fullPathName for v in idx.values() for o in v)), n_del)
        if missing: msg += '\nNIET gevonden (worden overgeslagen):\n  ' + ', '.join(missing) + '\n'
        if bad: msg += '\nLET OP: niet meer op hun STEP-positie: ' + ', '.join(bad) + '\n(open de STEP opnieuw en verschuif niets)\n'
        if others: msg += '\nLET OP: er zijn al eigen joints (die kunnen dingen vastzetten):\n  ' + '\n  '.join(others[:8]) + '\n'
        msg += '\nJoints en limieten maken?'
        if ui.messageBox(msg, 'Armslot v13 - joints', adsk.core.MessageBoxButtonTypes.YesNoButtonType) != adsk.core.DialogResults.DialogYes: return

        # --- mappen los, frame gegrond ---
        for top in root.allOccurrences:
            if top.childOccurrences.count > 0 and top.bRepBodies.count == 0 and top.isGrounded:
                try: top.isGrounded = False; L('map los:', top.name)
                except Exception as e: L('map niet los', top.name, e)
        g = pick(idx, GROUND)
        if g:
            g.isGrounded = True; L('gegrond:', GROUND)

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
                geo = adsk.fusion.JointGeometry.createByPoint(sk.sketchPoints.add(sk.modelToSketchSpace(P(pt))))
                ji = ab.createInput(op, ob, geo)
                if kind == 'rev': ji.setAsRevoluteJointMotion(AX[ax])
                else: ji.setAsSliderJointMotion(AX[ax])
                j = ab.add(ji); j.name = PREFIX + kind + '_' + part; n_mov += 1
                if lo is None:
                    rows.append('%-22s vrij draaiend' % part); continue
                sign, d = detect_sign(j, kind, tp, exp)
                if sign == 0:
                    L('!! %s beweegt niet bij de test (gegrond of vast aan iets anders?)' % part); sign = 1
                set_limits(j, kind, lo, hi, sign)
                try: j.attributes.add('GIP', 'sign', str(sign))
                except Exception: pass
                unit = 'graden' if kind == 'rev' else 'mm'
                rows.append('%-22s %s  %g ... %g %s  (richting %+d)' % (part, 'draait' if kind == 'rev' else 'schuift', lo, hi, unit, sign))
                L('joint', part, '->', base, lo, hi, 'teken', sign, 'test %.2f mm' % d)
            except Exception as e: L('joint mislukt', part, e)

        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Treb13_1_Joints_log.txt')
        LOG.extend([''] + rows)
        open(out, 'w').write('\n'.join(LOG))
        ui.messageBox('Klaar: %d bewegende joints, %d vaste (rigid) joints.\n\n%s\n\nTesten: sleep aan de haak of de arm, of Assemble -> Drive Joints.\nDaarna: Treb12_2_Stand_foto voor een foto of Treb12_3_Animatie voor de video.\n\nLog: %s'
                      % (n_mov, n_rigid, '\n'.join(rows), out))
    except Exception:
        ui.messageBox('Fout:\n' + traceback.format_exc())
