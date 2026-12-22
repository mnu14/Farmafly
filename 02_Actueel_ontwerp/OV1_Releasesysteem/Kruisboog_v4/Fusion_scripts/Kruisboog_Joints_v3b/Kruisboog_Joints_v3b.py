# -*- coding: utf-8 -*-
"""
GIP Kruisboog-release v3  |  Fusion 360 script: JOINTS + LIMIETEN  (nieuwe versie 'v3b')

Zelfde joints als Kruisboog_Joints_v3 (zelfde namen KB3_..., dus Kruisboog_Animatie_v3 werkt ermee), maar:
  1. ALLE joints en rigid groups die aan deze onderdelen hangen worden eerst verwijderd (ook oude van andere
     scripts, bv. KB_ van de v2-scripts); je krijgt eerst de lijst te zien en moet 'Yes' zeggen.
  2. alles los van de grond, behalve wand_L
  3. eerst de bewegende joints. De draaias wordt genomen van het gat in het onderdeel zelf (cilindervlak),
     anders van een punt op de as. Na elke joint wordt getest of het onderdeel echt beweegt.
  4. pas daarna de vaste (rigid) joints. Na elke rigid joint wordt opnieuw getest of de bewegende onderdelen nog
     bewegen. Zet een rigid joint iets vast, dan wordt hij weer verwijderd en staat dat in het eindvenster + log.
  5. op het einde de limieten (de aanslagen uit de CAD)
Log: Kruisboog_Joints_v3b_log.txt in deze map.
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

app = adsk.core.Application.get(); ui = app.userInterface
LOG = []
def L(*a): LOG.append(' '.join(str(x) for x in a))
def P(p): return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)
AX = {'X': adsk.fusion.JointDirections.XAxisJointDirection,
      'Y': adsk.fusion.JointDirections.YAxisJointDirection,
      'Z': adsk.fusion.JointDirections.ZAxisJointDirection}
AXV = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}

def bname(o): return o.component.name.split(' (')[0].split(':')[0].strip()

def find_occs(root):
    idx = {}
    for o in root.allOccurrences:
        if o.bRepBodies.count == 0: continue
        idx.setdefault(bname(o), []).append(o)
    return idx

def pick(idx, name):
    c = idx.get(name) or [o for k, v in idx.items() if k.lower() == name.lower() for o in v]
    if len(c) > 1: L('!! meerdere onderdelen heten', name, '-> eerste genomen')
    return c[0] if c else None

def all_joint_objs(design):
    for comp in design.allComponents:
        for coll in (comp.asBuiltJoints, comp.joints):
            for j in coll: yield j

def jname(o):
    try: return bname(o) if o else '-'
    except Exception: return '?'

def setv(j, kind, v):
    if kind == 'rev': j.jointMotion.rotationValue = math.radians(v)
    else: j.jointMotion.slideValue = v * MM

def moved(occ, j, kind, tp, exp, v=None):
    """zet de joint even op 5 graden / 2 mm en meet hoe ver het testpunt van het onderdeel verschuift"""
    T0inv = occ.transform2.copy(); T0inv.invert()
    setv(j, kind, v if v is not None else (5.0 if kind == 'rev' else 2.0)); adsk.doEvents()
    q = P(tp); q.transformBy(T0inv); q.transformBy(occ.transform2)
    d = {'x': q.x / MM - tp[0], 'y': q.y / MM - tp[1], 'z': q.z / MM - tp[2]}[exp[0]]
    setv(j, kind, 0.0); adsk.doEvents()
    return d

def set_limits(j, kind, lo, hi, sign):
    lim = j.jointMotion.rotationLimits if kind == 'rev' else j.jointMotion.slideLimits
    f = math.radians if kind == 'rev' else (lambda v: v * MM)
    a, b = sorted((sign * f(lo), sign * f(hi)))
    lim.isMinimumValueEnabled = True; lim.minimumValue = a
    lim.isMaximumValueEnabled = True; lim.maximumValue = b
    lim.isRestValueEnabled = True; lim.restValue = 0.0

def axis_faces(occ, pt, ax):
    """cilindervlakken van het onderdeel waarvan de as samenvalt met de draaias door pt (dichtste eerst)"""
    out = []
    v = AXV[ax]
    for b in occ.bRepBodies:
        for f in b.faces:
            g = f.geometry
            if g.surfaceType != adsk.core.SurfaceTypes.CylinderSurfaceType: continue
            a = g.axis; n = math.sqrt(a.x ** 2 + a.y ** 2 + a.z ** 2)
            if abs(abs((a.x * v[0] + a.y * v[1] + a.z * v[2]) / n) - 1) > 1e-3: continue
            o = g.origin; d = [o.x / MM - pt[0], o.y / MM - pt[1], o.z / MM - pt[2]]
            off = [d[i] - v[i] * sum(d[k] * v[k] for k in range(3)) for i in range(3)]
            dist = math.sqrt(sum(x * x for x in off))
            if dist < 0.05: out.append((g.radius, f))
    out.sort(key=lambda x: x[0])
    return [f for r, f in out]

def run(context):
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design: ui.messageBox('Open eerst Kruisboog_release_v3_Assemblage.step.'); return
        root = design.rootComponent
        idx = find_occs(root)
        names = set([GROUND] + [j[0] for j in JOINTS] + [j[1] for j in JOINTS] + list(RIGID) + [n for v in RIGID.values() for n in v])
        missing = sorted(n for n in names if pick(idx, n) is None)
        # bestaande joints en rigid groups die aan onze onderdelen hangen
        old = [j for j in all_joint_objs(design) if j.name.startswith(PREFIX) or jname(j.occurrenceOne) in names or jname(j.occurrenceTwo) in names]
        groups = []
        for comp in design.allComponents:
            for g in comp.rigidGroups:
                try:
                    if any(bname(o) in names for o in g.occurrences): groups.append(g)
                except Exception: pass
        msg = 'Onderdelen gevonden: %d\n' % sum(len(v) for v in idx.values())
        if missing: msg += '\nNIET gevonden (overgeslagen):\n  ' + ', '.join(missing) + '\n'
        if old or groups:
            lst = ['%s (%s - %s)' % (j.name, jname(j.occurrenceOne), jname(j.occurrenceTwo)) for j in old] + ['rigid group ' + g.name for g in groups]
            msg += '\nDeze bestaande joints worden VERWIJDERD (%d):\n  ' % len(lst) + '\n  '.join(lst[:15]) + ('\n  ...' if len(lst) > 15 else '') + '\n'
        msg += '\nNieuwe joints en limieten maken?'
        if ui.messageBox(msg, 'Kruisboog v3 - joints (nieuw)', adsk.core.MessageBoxButtonTypes.YesNoButtonType) != adsk.core.DialogResults.DialogYes: return
        for j in old:
            try: L('verwijderd:', j.name, jname(j.occurrenceOne), jname(j.occurrenceTwo)); j.deleteMe()
            except Exception as e: L('kon niet verwijderen', e)
        for g in groups:
            try: L('rigid group verwijderd:', g.name); g.deleteMe()
            except Exception as e: L('kon rigid group niet verwijderen', e)
        for s in [s for s in root.sketches if s.name.startswith(PREFIX)]: s.deleteMe()
        # grond: zowel 'Ground' als 'Ground to Parent' (die tweede houdt een onderdeel ook vast en zie je minder goed)
        for o in root.allOccurrences:
            try:
                if o.isGrounded and bname(o) != GROUND: o.isGrounded = False; L('los van de grond:', o.name)
            except Exception as e: L('grond', o.name, e)
            try:
                if o.isGroundToParent and bname(o) != GROUND: o.isGroundToParent = False; L('los van de parent (Ground to Parent uit):', o.name)
            except Exception as e: L('ground to parent', o.name, e)
        # contactsets kunnen onderdelen die elkaar raken vastzetten
        for attr in ('isContactAnalysisEnabled', 'isContactSetAnalysis'):
            try:
                if getattr(design, attr): setattr(design, attr, False); L('contactsets uitgezet (%s)' % attr)
            except Exception: pass
        k = pick(idx, 'klauw')
        if k:
            info = {}
            for attr in ('isGrounded', 'isGroundToParent', 'isReferencedComponent', 'isLightBulbOn', 'isVisible'):
                try: info[attr] = getattr(k, attr)
                except Exception as e: info[attr] = 'n.v.t.'
            try: info['assemblyContext'] = k.assemblyContext.name if k.assemblyContext else None
            except Exception: pass
            try: info['bodies'] = [(b.name, b.isSolid) for b in k.bRepBodies]
            except Exception: pass
            try: info['meshbodies'] = k.component.meshBodies.count
            except Exception: pass
            try: info['component_heeft_joints'] = k.component.joints.count + k.component.asBuiltJoints.count
            except Exception: pass
            L('klauw-info:', info)
        g = pick(idx, GROUND)
        if g: g.isGrounded = True; L('gegrond:', GROUND)
        ab = root.asBuiltJoints
        sk = root.sketches.add(root.xYConstructionPlane); sk.name = PREFIX + 'jointpunten'; sk.isVisible = False
        # ---------- 1. bewegende joints ----------
        made, rows, problems = {}, [], []
        for part, base, kind, pt, ax, lo, hi, tp, exp in JOINTS:
            op, ob = pick(idx, part), pick(idx, base)
            if not (op and ob): L('overgeslagen', part); continue
            geos = []
            if kind == 'rev':
                for f in axis_faces(op, pt, ax)[:2]: geos.append(('gat in ' + part, lambda f=f: adsk.fusion.JointGeometry.createByNonPlanarFace(f, adsk.fusion.JointKeyPointTypes.MiddleKeyPoint)))
            for ptj in ([(pt[0], pt[1] - 20, pt[2]), pt] if kind == 'rev' and ax == 'Y' else [pt]):
                geos.append(('punt %s' % (ptj,), lambda ptj=ptj: adsk.fusion.JointGeometry.createByPoint(sk.sketchPoints.add(sk.modelToSketchSpace(P(ptj))))))
            ok = False
            for desc, mk in geos:
                try:
                    ji = ab.createInput(op, ob, mk())
                    if kind == 'rev': ji.setAsRevoluteJointMotion(AX[ax])
                    else: ji.setAsSliderJointMotion(AX[ax])
                    j = ab.add(ji); j.name = PREFIX + kind + '_' + part
                except Exception as e:
                    L('joint', part, 'met', desc, 'mislukt:', e); continue
                if lo is None: made[part] = (j, op, kind, None, None, None, None, None); ok = True; break
                d = moved(j.occurrenceOne, j, kind, tp, exp)
                L('joint', part, 'met', desc, ': test %.2f mm' % d)
                if abs(d) > 0.05:
                    sign = 1 if d * exp[1] > 0 else -1
                    made[part] = (j, j.occurrenceOne, kind, tp, exp, lo, hi, sign); ok = True; break
                try: j.deleteMe()
                except Exception: pass
            if not ok:
                problems.append(part)
                info = ['%s (%s - %s)' % (x.name, jname(x.occurrenceOne), jname(x.occurrenceTwo)) for x in all_joint_objs(design)
                        if part in (jname(x.occurrenceOne), jname(x.occurrenceTwo))]
                L('!! %s BEWEEGT NIET. gegrond=%s, joints eraan: %s, pad: %s' % (part, op.isGrounded, info, op.fullPathName))
                try:   # kan Fusion het onderdeel wel rechtstreeks verplaatsen?
                    t0 = op.transform2.copy(); t = t0.copy(); m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(0, 0, 0.5)
                    t.transformBy(m); op.transform2 = t; adsk.doEvents()
                    dz = (op.transform2.translation.z - t0.translation.z) / MM
                    L('rechtstreeks 5 mm omhoog schuiven: %.2f mm' % dz); op.transform2 = t0; adsk.doEvents()
                except Exception as e: L('rechtstreeks schuiven mislukt:', e)
        # ---------- 2. vaste (rigid) joints, telkens met hertest ----------
        n_rigid, skipped = 0, []
        def still_moving():
            bad = []
            for part, (j, occ, kind, tp, exp, lo, hi, sign) in made.items():
                if tp is None: continue
                if abs(moved(occ, j, kind, tp, exp)) < 0.05: bad.append(part)
            return bad
        for base, kids in RIGID.items():
            ob = pick(idx, base)
            if not ob: continue
            for k in kids:
                ok_ = pick(idx, k)
                if not ok_: continue
                try:
                    ji = ab.createInput(ok_, ob, None); ji.setAsRigidJointMotion()
                    j = ab.add(ji); j.name = PREFIX + 'rigid_' + k
                except Exception as e: L('rigid mislukt', k, e); continue
                bad = still_moving()
                if bad:
                    L('!! rigid %s -> %s zette %s vast: weer verwijderd' % (k, base, bad)); skipped.append('%s (zette %s vast)' % (k, ', '.join(bad)))
                    try: j.deleteMe()
                    except Exception: pass
                else: n_rigid += 1
        # ---------- 3. limieten ----------
        for part, base, kind, pt, ax, lo, hi, tp, exp in JOINTS:
            if part not in made: continue
            j, occ, kind, tp, exp, lo, hi, sign = made[part]
            if lo is None: rows.append('%-18s vrij draaiend' % part); continue
            try:
                set_limits(j, kind, lo, hi, sign)
                try:
                    a = j.attributes.itemByName('GIP', 'sign')
                    if a: a.deleteMe()
                except Exception: pass
                j.attributes.add('GIP', 'sign', str(sign))
            except Exception as e: L('limiet', part, e)
            unit = 'graden' if kind == 'rev' else 'mm'
            rows.append('%-18s %s  %g ... %g %s  (richting %+d)' % (part, 'draait' if kind == 'rev' else 'schuift', lo, hi, unit, sign))
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Kruisboog_Joints_v3b_log.txt')
        LOG.extend([''] + rows)
        open(out, 'w').write('\n'.join(str(x) for x in LOG))
        msg = 'Klaar: %d bewegende joints, %d vaste (rigid) joints.\n\n%s\n' % (len(made), n_rigid, '\n'.join(rows))
        if problems: msg += '\n!! BEWEEGT NIET: %s\nStuur me de log.\n' % ', '.join(problems)
        if skipped: msg += '\nRigid joints weggelaten omdat ze iets vastzetten:\n  ' + '\n  '.join(skipped) + '\n'
        msg += '\nTesten: Assemble -> Drive Joints.\nDaarna: Kruisboog_Animatie_v3 voor de video.\n\nLog: ' + out
        ui.messageBox(msg)
    except Exception:
        try: open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Kruisboog_Joints_v3b_log.txt'), 'w').write('\n'.join(str(x) for x in LOG) + '\n' + traceback.format_exc())
        except Exception: pass
        ui.messageBox('Fout:\n' + traceback.format_exc())
