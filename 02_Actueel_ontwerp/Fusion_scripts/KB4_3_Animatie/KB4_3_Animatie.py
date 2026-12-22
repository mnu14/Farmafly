# -*- coding: utf-8 -*-
"""
GIP Farmafly - kruisboogslot versie 4  |  Fusion 360 script: ANIMATIE / VIDEO

Speelt een volledige cyclus af met de kinematica uit de CAD-geometrie (reductie i = 4 x 16 x 3 = 192):
  1. gespannen en vergrendeld   2. veiligheidspin eruit
  3. VUUR: de solenoide trekt de plunjer; via hefboom H en de draden gaat de sear voorbij het dode punt
  4. de klauw draait open (60 graden), de koord vertrekt; de klauwveer houdt de klauw open
  5. laden: de koord duwt de achtervinger terug, de klauw draait dicht, de searveer zet de sear terug
  6. veiligheidspin terug
Nieuw in versie 4: de veren blijven in beeld en buigen mee (klauwveer rekt uit, searveer buigt).
Het script blijft van de doorzichtigheid af (zie GHOST als je dat toch door het script wil laten doen).

Vereist: eerst KB4_1_Joints gerund.
VIDEO:   met SAVE_FRAMES = True wordt elk beeld een png in 'video_frames' naast dit script,
         met joints.csv en ondertitels.srt. Daarna maakt maak_video.py er een mp4 van.
Na afloop staat alles terug in de vergrendelde stand.
"""
import adsk.core, adsk.fusion, traceback, math, time, os, bisect

# ---------------- instellingen ----------------
MODE = 'video'
VEREN_MODE = 'buigen'   # 'buigen'    = de veren buigen en rekken mee met de stand (aanrader)
                        # 'vast'      = de CAD-veren blijven zichtbaar maar bewegen niet mee
                        # 'verbergen' = de veren die niet mee kunnen bewegen worden verborgen (zoals vroeger)
DRADEN = True           # trekdraden strak of doorhangend tekenen (de stijve CAD-draden worden dan verborgen)
DRAAD_R = 0.4           # halve dikte van de getekende trekdraad in mm (alleen bij een stand voor een foto)
VERBERG_JOINTS = True   # joint-symbolen verbergen: properder op een foto
GHOST = ()              # onderdelen die het script zelf half doorzichtig zet tijdens de video, bv. ('wand_L', 'eindwand')
                        # leeg = het script blijft van de doorzichtigheid af (je zet de behuizing zelf doorzichtig)
GHOST_OPACITY = 0.3
SHOW_KOORD = True     # rode hulpcilinder voor de koord (pees) tonen
KEEP_KOORD = False    # True: de koord blijft na de video staan
# --- alleen voor de video ---
FPS = 30              # beelden per seconde
SLOW = 2.0            # vertraging: 2.0 = alles twee keer trager (ook in de video)
SPEED = 1.0           # extra vertraging alleen bij afspelen op het scherm
SAVE_FRAMES = True    # True: png's voor een video (False = enkel afspelen op het scherm)
IMG_W, IMG_H = 1920, 1080
CAMERA = 'rijden'     # 'rijden' = camera beweegt mee; of vast: 'iso', 'zij', 'voor', 'huidig' (jouw eigen beeld)
CAM_ZOOM = 1.0        # >1 = dichterbij, <1 = verder weg

# =====================================================================================
# MOTOR (zelfde voor trebuchet en kruisboog): joints zetten, veren vervormen, beelden opslaan
# =====================================================================================
MM = 0.1
FOTO = 'FOTO_'        # alles wat dit script zelf maakt (vervormde veren, draden, koord) heet FOTO_...
app = adsk.core.Application.get(); ui = app.userInterface
LOG = []
def L(*a): LOG.append(' '.join(str(x) for x in a))
def P(p): return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)

def interp(tab, x, col=1):
    xs = [t[0] for t in tab]
    if x <= xs[0]: return tab[0][col]
    if x >= xs[-1]: return tab[-1][col]
    i = bisect.bisect_right(xs, x) - 1
    a, b = tab[i], tab[i + 1]; u = (x - a[0]) / (b[0] - a[0])
    return a[col] + u * (b[col] - a[col])
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

# ---------------- veren vervormen (zuivere wiskunde, in mm, zijaanzicht x-z) ----------------
def rot_cw(p, ang, c):
    """draai punt p (x, z) rond c over ang graden; positief = met de klok mee in het zijaanzicht (= 'open')"""
    r = math.radians(ang); x, z = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(r) + z * math.sin(r), c[1] - x * math.sin(r) + z * math.cos(r))
def vervorm_harmonica(sp, Bn):
    """zigzagveer tussen het vaste punt A en het bewegende punt B (nieuwe plaats Bn):
    elke poot kantelt een beetje, de dikte van de poten blijft gelijk"""
    ax, az = sp['A']; bx, bz = sp['B']
    L0 = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L0, (bz - az) / L0
    d = math.hypot(Bn[0] - ax, Bn[1] - az) - L0
    dpsi = math.atan2(Bn[1] - az, Bn[0] - ax) - math.atan2(bz - az, bx - ax)
    c, s = math.cos(dpsi), math.sin(dpsi); out = []
    for (x, z), w in zip(sp['V'], sp['w']):
        px = x - ax + w * d * ux; pz = z - az + w * d * uz
        out.append((ax + px * c - pz * s, az + px * s + pz * c))
    return out
def vervorm_blad(sp, dphi):
    """bladveer: de hartlijn buigt gelijkmatig (dphi graden aan de tip), de lengte blijft gelijk; de voet blijft staan"""
    phi = sp['phi']; n = len(phi); ds = sp['ds']; dp = math.radians(dphi)
    cl = [sp['c0']]; ang = []
    for i in range(n):
        a = phi[i] + dp * (i + 0.5) / n; ang.append(a)
        cl.append((cl[-1][0] + ds * math.cos(a), cl[-1][1] + ds * math.sin(a)))
    out = []
    for (x, z), k, a, nn in zip(sp['V'], sp['k'], sp['a'], sp['n']):
        if k < 0: out.append((x, z)); continue
        c, s = math.cos(ang[k]), math.sin(ang[k])
        out.append((cl[k][0] + a * c - nn * s, cl[k][1] + a * s + nn * c))
    return out
def lint(pts, r):
    """omtrek van een draad met halve dikte r rond de lijn pts"""
    A, B = [], []; n = len(pts)
    for i, (x, z) in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / d, dx / d
        A.append((x + nx * r, z + nz * r)); B.append((x - nx * r, z - nz * r))
    return A + B[::-1]

# ---------------- hulpfuncties Fusion ----------------
def all_joints(design):
    out = {}
    for comp in design.allComponents:
        for coll in (comp.joints, comp.asBuiltJoints):
            for j in coll: out[j.name] = j
    return out

def setv(j, kind, v):
    if kind == 'rev': j.jointMotion.rotationValue = math.radians(v)
    else: j.jointMotion.slideValue = v * MM

def limieten(j, kind):
    return j.jointMotion.rotationLimits if kind == 'rev' else j.jointMotion.slideLimits

def sign_of(j, kind, tp, exp):
    """richting: eerst het attribuut dat het joints-script schreef, anders zelf testen"""
    try:
        a = j.attributes.itemByName('GIP', 'sign')
        if a and a.value in ('1', '-1'): return int(a.value), None
    except Exception: pass
    occ = j.occurrenceOne
    T0inv = occ.transform2.copy(); T0inv.invert()
    setv(j, kind, 5.0); adsk.doEvents()
    q = P(tp); q.transformBy(T0inv); q.transformBy(occ.transform2)
    d = {'x': q.x / MM - tp[0], 'y': q.y / MM - tp[1], 'z': q.z / MM - tp[2]}[exp[0]]
    setv(j, kind, 0.0); adsk.doEvents()
    return (1 if d * exp[1] > 0 else -1), d

def cname(o): return o.component.name.split(' (')[0].split(':')[0].strip()
def occs_named(root, test):
    return [o for o in root.allOccurrences if test(cname(o))]
def occ_named(root, name):
    c = [o for o in root.allOccurrences if cname(o) == name and o.bRepBodies.count > 0] or [o for o in root.allOccurrences if cname(o).lower() == name.lower()]
    return c[0] if c else None

def rood_appearance(design):
    try:
        lib = app.materialLibraries.itemByName('Fusion Appearance Library') or app.materialLibraries.itemByName('Fusion 360 Appearance Library')
        for nm in ('Paint - Enamel Glossy (Red)', 'Plastic - Glossy (Red)', 'Paint - Metal Flake (Red)'):
            ap = lib.appearances.itemByName(nm) if lib else None
            if ap: return design.appearances.itemByName(ap.name) or design.appearances.addByCopy(ap, ap.name)
    except Exception: pass
    return None

# ---------------- echte body (blijft staan na het script): schets in het x-z-vlak + extrusie langs y ----------------
def prisma_body(design, root, naam, pts, loops, y0, y1, appearance=None):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component; comp.name = FOTO + naam
    try:
        sk = comp.sketches.add(comp.xZConstructionPlane); sk.name = FOTO + naam
        sk.isComputeDeferred = True
        lines = sk.sketchCurves.sketchLines; i0 = 0
        for n in loops:
            q = [sk.modelToSketchSpace(P((x, 0.0, z))) for (x, z) in pts[i0:i0 + n]]
            first = lines.addByTwoPoints(q[0], q[1]); prev = first
            for k in range(2, n): prev = lines.addByTwoPoints(prev.endSketchPoint, q[k])
            lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
            i0 += n
        sk.isComputeDeferred = False
        best = None
        for pr in sk.profiles:
            try: a = pr.areaProperties(adsk.fusion.CalculationAccuracy.LowCalculationAccuracy).area
            except Exception: a = 0.0
            if best is None or a > best[0]: best = (a, pr)
        if best is None: raise RuntimeError('geen gesloten profiel in de schets')
        ext = comp.features.extrudeFeatures
        VI = adsk.core.ValueInput.createByReal
        def maak(d1, d2):
            inp = ext.createInput(best[1], adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
            if abs(d1 - d2) < 1e-6:
                inp.setSymmetricExtent(VI((d1 + d2) * MM), True)
            else:
                inp.setTwoSidesExtent(adsk.fusion.DistanceExtentDefinition.create(VI(d1 * MM)), adsk.fusion.DistanceExtentDefinition.create(VI(d2 * MM)))
            return ext.add(inp)
        f = maak(y1, -y0); body = f.bodies.item(0)
        bb = body.boundingBox; ymax = bb.maxPoint.y / MM; ymin = bb.minPoint.y / MM
        if abs(ymax - y1) > 0.05 and abs(ymax + y0) < 0.05:      # de schets keek de andere kant op: zijden omwisselen
            try: f.deleteMe()
            except Exception: pass
            try:
                if body.isValid: body.deleteMe()
            except Exception: pass
            f = maak(-y0, y1); body = f.bodies.item(0)
            bb = body.boundingBox; ymax = bb.maxPoint.y / MM; ymin = bb.minPoint.y / MM
        if abs(ymax - y1) > 0.05 or abs(ymin - y0) > 0.05: L('let op: %s ligt in y van %.2f tot %.2f (verwacht %.2f tot %.2f)' % (naam, ymin, ymax, y0, y1))
        try: sk.isVisible = False
        except Exception: pass
        body.name = naam
        if appearance:
            try: body.appearance = appearance
            except Exception as e: L('kleur van', naam, 'niet gezet:', e)
        return occ
    except Exception:
        try: occ.deleteMe()
        except Exception: pass
        raise

# ---------------- tijdelijke tekening (custom graphics) voor de video: snel, verdwijnt na afloop ----------------
def prisma_mesh(pts, sp):
    y0, y1 = sp['y'][0] * MM, sp['y'][1] * MM; N = len(pts)
    co, no, idx = [], [], []
    for (x, z) in pts: co += [x * MM, y0, z * MM]; no += [0.0, -1.0, 0.0]
    for (x, z) in pts: co += [x * MM, y1, z * MM]; no += [0.0, 1.0, 0.0]
    for a, b, c in sp['T']: idx += [a, b, c, N + a, N + c, N + b]
    base = 2 * N; i0 = 0
    for n in sp['loops']:
        for k in range(n):
            (xi, zi), (xj, zj) = pts[i0 + k], pts[i0 + (k + 1) % n]
            dx, dz = xj - xi, zj - zi; d = math.hypot(dx, dz) or 1.0; nx, nz = dz / d, -dx / d
            co += [xi * MM, y0, zi * MM, xi * MM, y1, zi * MM, xj * MM, y0, zj * MM, xj * MM, y1, zj * MM]
            no += [nx, 0.0, nz] * 4
            idx += [base, base + 1, base + 2, base + 2, base + 1, base + 3]; base += 4
        i0 += n
    return co, no, idx
def kleur_effect(occ, rgb):
    try:
        ap = occ.bRepBodies.item(0).appearance
        if ap: return adsk.fusion.CustomGraphicsAppearanceColorEffect.create(ap)
    except Exception: pass
    c = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255)
    try:
        return adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c, c, adsk.core.Color.create(255, 255, 255, 255), adsk.core.Color.create(0, 0, 0, 255), 20.0, 1.0)
    except Exception:
        return adsk.fusion.CustomGraphicsSolidColorEffect.create(c)

def teken_lijnen(root, oud, lijnen):
    """rode trekdraden als lijnen (alleen in de video)"""
    try:
        if oud: oud.deleteMe()
    except Exception: pass
    g = root.customGraphicsGroups.add()
    for pts in lijnen:
        flat = []
        for x, z in pts: flat += [x * MM, 0.0, z * MM]
        ln = g.addLines(adsk.fusion.CustomGraphicsCoordinates.create(flat), [], True)
        ln.weight = 4.0
        ln.color = adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(DRAAD_RGB[0], DRAAD_RGB[1], DRAAD_RGB[2], 255))
    return g

# ---------------- camera ----------------
def set_camera(vp, mode):
    if mode == 'huidig': return
    dirs = {'iso': (0.45, -0.75, 0.48), 'zij': (0.0, -1.0, 0.0), 'voor': (1.0, 0.0, 0.0)}
    dx, dy, dz = dirs.get(mode, dirs['iso'])
    cam = vp.camera
    bb = app.activeProduct.rootComponent.boundingBox
    c = adsk.core.Point3D.create((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, (bb.minPoint.z + bb.maxPoint.z) / 2)
    cam.target = c
    cam.eye = adsk.core.Point3D.create(c.x + 100 * dx, c.y + 100 * dy, c.z + 100 * dz)
    cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
    cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType if mode == 'zij' else adsk.core.CameraTypes.PerspectiveCameraType
    cam.isSmoothTransition = False
    cam.isFitView = True
    vp.camera = cam; adsk.doEvents(); vp.refresh()

FOV = 30.0   # graden, openingshoek van de perspectiefcamera
def cam_at(t):
    """rijdende camera: (doelpunt mm, azimut, elevatie, beeldhoogte mm) vloeiend tussen de sleutels in CAM_KEYS"""
    K = CAM_KEYS
    if t <= K[0][0]: return K[0][1:]
    if t >= K[-1][0]: return K[-1][1:]
    for i in range(len(K) - 1):
        if K[i][0] <= t <= K[i + 1][0]: break
    a, b = K[i], K[i + 1]; u = ease((t - a[0]) / (b[0] - a[0]))
    tgt = tuple(a[1][k] + u * (b[1][k] - a[1][k]) for k in range(3))
    return (tgt,) + tuple(a[k] + u * (b[k] - a[k]) for k in (2, 3, 4))

def apply_cam(vp, tgt, az, el, size):
    cam = vp.camera
    d = size / 2.0 / math.tan(math.radians(FOV) / 2) / CAM_ZOOM
    a, e = math.radians(az), math.radians(el)
    eye = (tgt[0] + d * math.cos(e) * math.cos(a), tgt[1] + d * math.cos(e) * math.sin(a), tgt[2] + d * math.sin(e))
    cam.cameraType = adsk.core.CameraTypes.PerspectiveCameraType
    try: cam.perspectiveAngle = math.radians(FOV)
    except Exception: pass
    cam.isFitView = False; cam.isSmoothTransition = False
    cam.target = P(tgt); cam.eye = P(eye); cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
    vp.camera = cam

def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return '%02d:%02d:%02d,%03d' % (h, m, s, ms)

# ---------------- opruimen van wat een vorige run liet staan ----------------
def ruim_foto(design, root):
    """verwijder alle FOTO_-onderdelen en zet de CAD-veren en CAD-draden weer zichtbaar"""
    n = 0
    for o in [o for o in root.occurrences if o.component.name.startswith(FOTO)]:
        try: o.deleteMe(); n += 1
        except Exception as e: L('kon', o.name, 'niet verwijderen:', e)
    for g in [g for g in root.customGraphicsGroups]:
        try: g.deleteMe()
        except Exception: pass
    namen = set(v['naam'] for v in VEREN)
    for o in root.allOccurrences:
        nm = cname(o)
        if nm in namen or nm.startswith('trekdraad'):
            try:
                if not o.isLightBulbOn: o.isLightBulbOn = True
            except Exception: pass
    return n

def joint_symbolen(design, aan):
    for comp in design.allComponents:
        try:
            if comp.isJointsFolderLightBulbOn != aan: comp.isJointsFolderLightBulbOn = aan
        except Exception: pass

def vind_joints(design):
    joints = {}
    byname = all_joints(design)
    for name, key, kind, tp, exp in JMAP:
        if name in byname: joints[key] = (byname[name], kind, tp, exp)
    L('joints gevonden:', sorted(joints))
    return joints

# =====================================================================================
# STAND VOOR EEN FOTO: zet alles in een gekozen stand en laat het zo staan
# =====================================================================================
def kies_stand():
    regels = ['%d = %s' % (i, st[0]) for i, st in enumerate(STANDEN)]
    tekst = 'Welke stand wil je? Typ het nummer.\n\n' + '\n'.join(regels) + '\n\nOf typ t en een tijd uit de animatie in seconden, bv. t3.4'
    val, cancelled = ui.inputBox(tekst, TITEL + ' - stand voor een foto', '1')
    if cancelled: return None
    val = str(val).strip().lower().replace(',', '.')
    try:
        if val.startswith('t'): return ('tijd %s s' % val[1:], float(val[1:]))
        return STANDEN[int(val)]
    except Exception:
        ui.messageBox('Ik begrijp "%s" niet. Typ een nummer uit de lijst of bv. t3.4' % val); return None

def zet_joint(j, kind, v):
    try: setv(j, kind, v)
    except Exception:
        lim = limieten(j, kind)        # buiten de limiet: limiet uit en opnieuw
        lim.isMinimumValueEnabled = False; lim.isMaximumValueEnabled = False; lim.isRestValueEnabled = False
        setv(j, kind, v); L('limiet uitgezet voor', j.name)

def run_stand(design, root, joints, signs):
    keuze = kies_stand()
    if keuze is None: return
    naam, t = keuze[0], keuze[1]
    n_weg = ruim_foto(design, root)
    if t is None:                                   # alles terug
        for key, (j, kind, tp, exp) in joints.items(): zet_joint(j, kind, 0.0)
        joint_symbolen(design, True)
        ui.messageBox('Alles staat terug in de vergrendelde stand.\n%d FOTO-onderdelen verwijderd, de CAD-veren en CAD-draden zijn weer zichtbaar.' % n_weg)
        return
    s = state(t); meld = []
    rood = rood_appearance(design)
    # 1. vervormde veren als echte onderdelen
    for v in VEREN:
        occ = occ_named(root, v['naam'])
        if VEREN_MODE == 'verbergen':
            if occ: occ.isLightBulbOn = False
            continue
        w = v['waarde'](s)
        if VEREN_MODE != 'buigen' or abs(w) < 1e-4:
            meld.append('%s: CAD-veer (ruststand)' % v['naam']); continue
        try:
            sp = v['data']; ap = None
            try: ap = occ.bRepBodies.item(0).appearance if occ else None
            except Exception: pass
            prisma_body(design, root, v['naam'], v['punten'](s), sp['loops'], sp['y'][0], sp['y'][1], ap)
            if occ: occ.isLightBulbOn = False
            meld.append('%s: vervormd (%s)' % (v['naam'], v['tekst'](s)))
        except Exception:
            L('veer', v['naam'], 'vervormen mislukt:\n' + traceback.format_exc())
            meld.append('%s: vervormen mislukt, de CAD-veer blijft staan (zie log)' % v['naam'])
    # 2. trekdraden: strak of doorhangend
    if DRADEN:
        try:
            lijnen = draad_lijnen(s)
            for i, pts in enumerate(lijnen):
                prisma_body(design, root, 'trekdraad_%d' % (i + 1), lint(pts, DRAAD_R), [2 * len(pts)], -DRAAD_R, DRAAD_R, rood)
            for o in occs_named(root, lambda nm: nm.startswith('trekdraad')):
                if not o.component.name.startswith(FOTO): o.isLightBulbOn = False
            meld.append('trekdraden: %d getekend' % len(lijnen))
        except Exception:
            L('trekdraden mislukt:\n' + traceback.format_exc()); meld.append('trekdraden: mislukt, de CAD-draden blijven staan (zie log)')
    # 3. joints in de stand
    for key, (j, kind, tp, exp) in joints.items():
        if key in s: zet_joint(j, kind, signs[key] * s[key])
    adsk.doEvents()
    # 4. extra's (koord)
    if 'stand_extra' in globals():
        try: stand_extra(design, root, s, rood)
        except Exception: L('extra mislukt:\n' + traceback.format_exc())
    if VERBERG_JOINTS: joint_symbolen(design, False)
    try: ui.activeSelections.clear()
    except Exception: pass
    app.activeViewport.refresh()
    L('stand:', naam, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in s.items()})
    ui.messageBox('Stand: %s\n\n%s\n\n%s\n\nDraai het beeld zoals je wil en maak je foto.\nRun het script opnieuw voor een andere stand; kies 0 om alles terug te zetten.'
                  % (naam, s.get('phase', ''), '\n'.join(meld)))

# =====================================================================================
# VIDEO: speel de hele cyclus af
# =====================================================================================
def run_video(design, root, joints, signs):
    here = os.path.dirname(os.path.abspath(__file__))
    lims, hidden, ghosted, jfolders = [], [], [], []
    veren = []; g_draad = None; extra = None
    try:
        ruim_foto(design, root)
        for key, (j, kind, tp, exp) in joints.items():
            LIM = limieten(j, kind)
            lims.append((LIM, LIM.isMinimumValueEnabled, LIM.isMaximumValueEnabled, LIM.isRestValueEnabled))
            LIM.isMinimumValueEnabled = False; LIM.isMaximumValueEnabled = False; LIM.isRestValueEnabled = False
            setv(j, kind, 0)
        adsk.doEvents()
        for o in root.allOccurrences:
            n = cname(o)
            if n in GHOST:
                try: ghosted.append((o, o.opacity)); o.opacity = GHOST_OPACITY
                except Exception: pass
            elif n.startswith('trekdraad') and DRADEN and o.isLightBulbOn:
                o.isLightBulbOn = False; hidden.append(o)
        for v in VEREN:
            occ = occ_named(root, v['naam'])
            if not occ: L('veer niet gevonden:', v['naam']); continue
            if VEREN_MODE == 'verbergen':
                if occ.isLightBulbOn: occ.isLightBulbOn = False; hidden.append(occ)
            elif VEREN_MODE == 'buigen':
                veren.append(dict(v=v, occ=occ, kleur=kleur_effect(occ, v['rgb']), groep=None, laatst=None, ok=True, verborgen=False))
        if 'video_setup' in globals(): extra = video_setup(design, root)
        for comp in design.allComponents:
            try:
                if comp.isJointsFolderLightBulbOn: comp.isJointsFolderLightBulbOn = False; jfolders.append(comp)
            except Exception: pass
        try: ui.activeSelections.clear()
        except Exception: pass
        vp = app.activeViewport
        moving = CAMERA == 'rijden'
        if not moving: set_camera(vp, CAMERA)
        outdir = os.path.join(here, 'video_frames')
        if SAVE_FRAMES:
            os.makedirs(outdir, exist_ok=True)
            for f in os.listdir(outdir):
                if f.endswith('.png'): os.remove(os.path.join(outdir, f))
            csv = open(os.path.join(outdir, 'joints.csv'), 'w', encoding='utf-8')
            keys = [k for _, k, _, _, _ in JMAP]
            csv.write('frame;t;fase;' + ';'.join(keys) + '\n')
            open(os.path.join(outdir, 'fps.txt'), 'w').write(str(FPS))
        n = int(T_END * SLOW * FPS); t0 = time.time(); subs = []
        for f in range(n + 1):
            tv = f / FPS                 # tijd in de video
            t = tv / SLOW; s = state(t)  # tijd in het mechanisme (SLOW = vertraging)
            if moving: apply_cam(vp, *cam_at(t))
            for key, (j, kind, tp, exp) in joints.items():
                if key in s: setv(j, kind, signs[key] * s[key])
            for e in veren:              # veren: alleen opnieuw tekenen als ze veranderd zijn
                if not e['ok']: continue
                w = round(e['v']['waarde'](s), 3)
                if w == e['laatst']: continue
                try:
                    co, no, idx = prisma_mesh(e['v']['punten'](s), e['v']['data'])
                    if e['groep']: e['groep'].deleteMe()
                    e['groep'] = root.customGraphicsGroups.add()
                    m = e['groep'].addMesh(adsk.fusion.CustomGraphicsCoordinates.create(co), idx, no, idx)
                    m.color = e['kleur']; e['laatst'] = w
                    if not e['verborgen']: e['occ'].isLightBulbOn = False; e['verborgen'] = True
                except Exception:
                    e['ok'] = False; L('veer', e['v']['naam'], 'tekenen mislukt, de CAD-veer blijft staan:\n' + traceback.format_exc())
                    try:
                        if e['groep']: e['groep'].deleteMe(); e['groep'] = None
                        e['occ'].isLightBulbOn = True
                    except Exception: pass
            if DRADEN:
                try: g_draad = teken_lijnen(root, g_draad, draad_lijnen(s))
                except Exception as ex_:
                    if f == 0: L('draad tekenen mislukt:', ex_)
            if extra is not None and 'video_move' in globals(): video_move(extra, s)
            adsk.doEvents(); vp.refresh()
            if not subs or subs[-1][2] != s['phase']: subs.append([tv, tv, s['phase']])
            subs[-1][1] = tv + 1.0 / FPS
            if SAVE_FRAMES:
                vp.saveAsImageFile(os.path.join(outdir, 'f%04d.png' % f), IMG_W, IMG_H)
                csv.write('%d;%.3f;%s;' % (f, t, s['phase']) + ';'.join('%.3f' % s.get(k, 0.0) for k in keys) + '\n')
            else:
                wait = tv / SPEED - (time.time() - t0)
                if wait > 0: time.sleep(wait)
        if SAVE_FRAMES:
            csv.close()
            with open(os.path.join(outdir, 'ondertitels.srt'), 'w', encoding='utf-8') as fs:
                for i, (a, b, txt) in enumerate(subs):
                    fs.write('%d\n%s --> %s\n%s\n\n' % (i + 1, srt_time(a), srt_time(b), txt))
        msg = 'Animatie klaar (%d beelden, %.1f s video).' % (n + 1, T_END * SLOW)
        if SAVE_FRAMES: msg += '\n\nBeelden, joints.csv en ondertitels.srt in:\n' + outdir + '\n\nMaak de mp4 met maak_video.py (in deze map).'
        slecht = [e['v']['naam'] for e in veren if not e['ok']]
        if slecht: msg += '\n\nLet op: deze veren konden niet vervormd getekend worden (ze stonden stil in beeld): ' + ', '.join(slecht)
        ui.messageBox(msg)
    finally:
        try:
            for key, (j, kind, tp, exp) in joints.items(): setv(j, kind, 0)
            for LIM, a, b, c in lims:
                LIM.isMinimumValueEnabled = a; LIM.isMaximumValueEnabled = b; LIM.isRestValueEnabled = c
        except Exception: L('terugzetten joints:\n' + traceback.format_exc())
        for e in veren:
            try:
                if e['groep']: e['groep'].deleteMe()
                e['occ'].isLightBulbOn = True
            except Exception: pass
        try:
            if g_draad: g_draad.deleteMe()
        except Exception: pass
        for o in hidden:
            try: o.isLightBulbOn = True
            except Exception: pass
        for comp in jfolders:
            try: comp.isJointsFolderLightBulbOn = True
            except Exception: pass
        for o, op in ghosted:
            try: o.opacity = op
            except Exception: pass
        if extra is not None and 'video_cleanup' in globals():
            try: video_cleanup(extra)
            except Exception: pass

def run(context):
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design: ui.messageBox('Open eerst het design.'); return
    root = design.rootComponent
    here = os.path.dirname(os.path.abspath(__file__))
    logpath = os.path.join(here, os.path.splitext(os.path.basename(__file__))[0] + '_log.txt')
    try:
        joints = vind_joints(design)
        if any(k not in joints for k in MUST):
            ui.messageBox('De joints zijn niet gevonden.\nRun eerst het script %s.' % SCRIPT_JOINTS); return
        signs = {}
        if MODE == 'stand':
            for key, (j, kind, tp, exp) in joints.items():
                try:
                    a = j.attributes.itemByName('GIP', 'sign'); signs[key] = int(a.value)
                except Exception:
                    signs[key], d = sign_of(j, kind, tp, exp); L('richting getest', key, signs[key])
            run_stand(design, root, joints, signs)
        else:
            for key, (j, kind, tp, exp) in joints.items():
                signs[key], d = sign_of(j, kind, tp, exp)
                L('richting', key, signs[key], '' if d is None else 'test %.2f mm' % d)
            run_video(design, root, joints, signs)
    except Exception:
        L(traceback.format_exc()); ui.messageBox('Fout:\n' + traceback.format_exc())
    finally:
        try: open(logpath, 'w', encoding='utf-8').write('\n'.join(LOG))
        except Exception: pass

# =====================================================================================
# DIT MECHANISME: tabellen uit de CAD, tijdlijn, joints, camera
# =====================================================================================
# klauwhoek a (graden, open +) -> kleinste searhoek (graden, open +) zodat staart en rol niet overlappen
SEAR_OF_CLAW = [[0.0, 0], [0.1, 6.1], [0.2, 6.9], [0.3, 7.5], [0.4, 7.95], [0.5, 8.35], [0.6, 8.7], [0.7, 9.0], [0.8, 9.3], [0.9, 9.6], [1.0, 9.85], [1.1, 10.1], [1.2, 10.3], [1.3, 10.55], [1.4, 10.75], [1.5, 10.95], [1.6, 11.15], [1.7, 11.3], [1.8, 11.5], [1.9, 11.65], [2.0, 11.8], [3.0, 13.2], [4.0, 14.3], [5.0, 15.15], [6.0, 15.95], [7.0, 16.85], [8.0, 17.75], [9.0, 18.6], [10.0, 19.3], [11.0, 19.85], [12.0, 20.25], [13.0, 20.55], [14.0, 20.75], [15.0, 20.85], [16.0, 20.85], [17.0, 20.85], [18.0, 20.85], [19.0, 20.85], [20.0, 20.85], [21.0, 20.85], [22.0, 20.85], [23.0, 20.85], [24.0, 20.85], [25.0, 20.85], [26.0, 20.85], [27.0, 20.85], [28.0, 20.85], [29.0, 20.85], [30.0, 20.85], [31.0, 20.85], [32.0, 20.85], [33.0, 20.85], [34.0, 20.85], [35.0, 20.85], [36.0, 20.85], [37.0, 20.85], [38.0, 20.85], [39.0, 20.85], [40.0, 20.85], [41.0, 20.85], [42.0, 20.85], [43.0, 20.85], [44.0, 20.85], [45.0, 20.85], [46.0, 20.85], [47.0, 20.85], [48.0, 20.85], [49.0, 20.85], [50.0, 20.85], [51.0, 20.85], [52.0, 20.85], [53.0, 20.85], [54.0, 20.85], [55.0, 20.85], [56.0, 20.85], [57.0, 20.85], [58.0, 20.85], [59.0, 20.85], [60.0, 20.85]]
# klauwhoek -> stand van de klauwveer-stoter (mm omhoog t.o.v. rust); negatief = overslag
STOTER_OF_CLAW = [[-2.1, -0.65], [-1.8, -0.56], [-1.5, -0.47], [-1.2, -0.37], [-0.9, -0.28], [-0.6, -0.19], [-0.3, -0.09], [0.0, 0.0], [2.0, 0.43], [4.0, 0.86], [6.0, 1.28], [8.0, 1.7], [10.0, 2.11], [12.0, 2.52], [14.0, 2.93], [16.0, 3.34], [18.0, 3.75], [20.0, 4.16], [22.0, 4.58], [24.0, 5.0], [26.0, 5.42], [28.0, 5.85], [30.0, 6.29], [32.0, 6.74], [34.0, 7.19], [36.0, 7.67], [38.0, 8.15], [40.0, 8.66], [42.0, 9.18], [44.0, 9.73], [46.0, 10.31], [48.0, 10.92], [50.0, 11.56], [52.0, 12.25], [54.0, 13.0], [56.0, 13.8], [58.0, 14.68], [60.0, 15.65]]
# LADEN (2D-simulatie op de CAD-doorsnede, koord r 1,75 op z = 9,42 = rustend op de wanden, recht teruggetrokken):
#   koordpositie x (mm) -> klauwhoek (graden) terwijl de koord de achtervinger dichtduwt
KOORD_LOAD = [[-7.1, -2.1], [-7.05, -1.8], [-6.95, -1.2], [-6.85, -0.6], [-6.75, 0.0], [-6.65, 0.6], [-6.55, 1.22], [-6.45, 1.84], [-6.35, 2.46], [-6.25, 3.1], [-6.15, 3.74], [-6.05, 4.36], [-5.95, 5.02], [-5.85, 5.66], [-5.75, 6.3], [-5.65, 6.96], [-5.55, 7.62], [-5.45, 8.28], [-5.35, 8.94], [-5.25, 9.62], [-5.15, 10.3], [-5.05, 10.96], [-4.95, 11.64], [-4.85, 12.34], [-4.75, 13.02], [-4.65, 13.72], [-4.55, 14.4], [-4.45, 15.1], [-4.35, 15.8], [-4.25, 16.5], [-4.15, 17.2], [-4.05, 17.9], [-3.95, 18.62], [-3.85, 19.32], [-3.75, 20.04], [-3.65, 20.74], [-3.55, 21.46], [-3.45, 22.18], [-3.35, 22.9], [-3.25, 23.6], [-3.15, 24.32], [-3.05, 25.04], [-2.95, 25.76], [-2.85, 26.48], [-2.75, 27.18], [-2.65, 27.9], [-2.55, 28.62], [-2.45, 29.34], [-2.35, 30.04], [-2.25, 30.76], [-2.15, 31.46], [-2.05, 32.16], [-1.95, 32.86], [-1.85, 33.58], [-1.75, 34.26], [-1.65, 34.96], [-1.55, 35.66], [-1.45, 36.34], [-1.35, 37.02], [-1.25, 37.7], [-1.15, 38.38], [-1.05, 39.06], [-0.95, 39.72], [-0.85, 40.38], [-0.75, 41.04], [-0.65, 41.68], [-0.55, 42.34], [-0.45, 42.98], [-0.35, 43.6], [-0.25, 44.24], [-0.15, 44.86], [-0.05, 45.46], [0.05, 46.08], [0.15, 46.68], [0.25, 47.28], [0.35, 47.86], [0.45, 48.44], [0.55, 49.02], [0.65, 49.58], [0.75, 50.14], [0.85, 50.7], [0.95, 51.24], [1.05, 51.78], [1.15, 52.3], [1.25, 52.82], [1.35, 53.34], [1.45, 53.84], [1.6, 54.58], [1.75, 55.32], [1.9, 56.02], [2.05, 56.72], [2.2, 57.4], [2.35, 58.06], [2.5, 58.7], [2.65, 59.32], [2.8, 59.94]]
#   koord terug naar voor: x -> klauwhoek (van de overslag naar 0 = staart op de rol)
KOORD_REL = [[-7.05, -2.1], [-6.9, -2.1], [-6.8, -2.1], [-6.65, -2.1], [-6.55, -2.1], [-6.4, -2.1], [-6.3, -2.1], [-6.15, -2.1], [-6.05, -2.1], [-5.9, -2.1], [-5.8, -2.1], [-5.65, -2.1], [-5.55, -2.1], [-5.4, -2.1], [-5.3, -2.1], [-5.15, -2.1], [-5.05, -2.1], [-4.9, -2.1], [-4.8, -2.1], [-4.65, -2.1], [-4.55, -2.1], [-4.4, -2.1], [-4.3, -2.1], [-4.15, -2.1], [-4.05, -2.1], [-3.9, -2.1], [-3.8, -2.1], [-3.65, -2.1], [-3.55, -2.1], [-3.4, -2.1], [-3.3, -2.1], [-3.15, -2.1], [-3.1, -1.98], [-3.05, -1.7], [-3.0, -1.42], [-2.95, -1.14], [-2.9, -0.84], [-2.85, -0.56], [-2.8, -0.28], [-2.75, 0.0]]
# VUREN: klauwhoek -> koordpositie x (de koord volgt de voorvinger tot hij vrijkomt)
KOORD_FIRE = [[0.0, -2.75], [0.5, -2.75], [1.0, -2.75], [1.5, -2.75], [2.0, -2.75], [2.5, -2.75], [3.0, -2.75], [3.5, -2.75], [4.0, -2.75], [4.5, -2.75], [5.0, -2.75], [5.5, -2.75], [6.0, -2.75], [6.5, -2.75], [7.0, -2.75], [7.5, -2.75], [8.0, -2.75], [8.5, -2.75], [9.0, -2.75], [9.5, -2.75], [10.0, -2.75], [10.5, -2.75], [11.0, -2.75], [11.5, -2.75], [12.0, -2.75], [12.5, -2.75], [13.0, -2.75], [13.5, -2.75], [14.0, -2.75], [14.5, -2.75], [15.0, -2.75], [15.5, -2.75], [16.0, -2.75], [16.5, -2.75], [17.0, -2.75], [17.5, -2.75], [18.0, -2.75], [18.5, -2.75], [19.0, -2.75], [19.5, -2.75], [20.0, -2.75], [20.5, -2.75], [21.0, -2.75], [21.5, -2.75], [22.0, -2.75], [22.5, -2.75], [23.0, -2.75], [23.5, -2.75], [24.0, -2.75], [24.5, -2.75], [25.0, -2.75], [25.5, -2.75], [26.0, -2.75], [26.5, -2.75], [27.0, -2.75], [27.5, -2.69], [28.0, -2.63], [28.5, -2.55], [29.0, -2.49], [29.5, -2.41], [30.0, -2.35], [30.5, -2.27], [31.0, -2.21], [31.5, -2.13], [32.0, -2.07], [32.5, -1.99], [33.0, -1.93], [33.5, -1.85], [34.0, -1.77], [34.5, -1.71], [35.0, -1.63], [35.5, -1.57], [36.0, -1.49], [36.5, -1.41], [37.0, -1.35], [37.5, -1.27], [38.0, -1.19], [38.5, -1.13], [39.0, -1.05], [39.5, -0.97], [40.0, -0.89], [40.5, -0.83], [41.0, -0.75], [41.5, -0.67], [42.0, -0.59], [42.5, -0.51], [43.0, -0.43], [43.5, -0.35], [44.0, -0.27], [44.5, -0.19], [45.0, -0.11], [45.5, -0.03], [46.0, 0.05], [46.5, 0.13], [47.0, 0.21], [47.5, 0.29], [48.0, 0.39], [48.5, 0.47], [49.0, 0.55], [49.5, 0.65], [50.0, 0.73], [50.5, 0.83], [51.0, 0.91], [51.5, 1.01], [52.0, 1.11], [52.5, 1.19], [53.0, 1.29], [53.5, 1.39], [54.0, 1.49], [54.5, 1.59], [55.0, 1.69], [55.5, 1.79], [56.0, 1.91], [56.5, 2.01], [57.0, 2.11], [57.5, 2.23], [58.0, 2.35], [58.5, 2.47], [59.0, 2.57], [59.5, 2.69], [60.0, 2.83]]
X_CONTACT, X_OT, A_ESC = 2.8, -7.1, 54.5   # eerste contact met de achtervinger, koord bij de overslag, klauwhoek waarbij de koord vrijkomt

P1, P2, P3 = (0.0, 0.0), (41.5, -59.0), (82.0, -25.0)
L_L, L_B, L_C = 24.0, 10.0, 30.0       # L boven P2, B en C onder P3 (mm)
I3 = L_C / L_B                         # 3
STROKE = 4.5                           # plunjerslag (mm)
TH_DODE = math.degrees(math.asin(1.5 / 40.0))    # dode punt van de sear: 2,15 graden
CLAW_OPEN, CLAW_OT = 60.0, -2.1
SEAR_OPEN = 20.85
SAFE_OUT = 40.0
KOORD = (-2.75, 9.42)                  # koord vergrendeld: tegen de schuine voorvinger, rustend op de wanden (v3.2)
R_PEN = 2.0                            # linkpen O4
NOSE = (88.5, -55.0)                   # neus van de plunjerkap (rust)
DRAAD_LB = P3[0] - P2[0] - R_PEN       # vrije lengte draad L -> B (strak in rust): 38,5
DRAAD_CK = NOSE[0] - P3[0]             # vrije lengte draad C -> kap: 6,5


def sear_min(a): return 0.0 if a <= 0 else interp(SEAR_OF_CLAW, a)
def stoter(a): return interp(STOTER_OF_CLAW, a)
def pin_pos(th): return rot_cw((P2[0], P2[1] + L_L), th, P2)          # linkpen L
def lever_of(p): return math.degrees(math.asin(min(1.0, p / L_C)))  # hefboomhoek bij plunjerstand p
def sear_of_plunger(p): return math.degrees(math.asin(p / I3 / L_L))  # strakke draden: s_L = p / 3
def plunger_max_by_sear(th): return I3 * (pin_pos(th)[0] - P2[0])    # de draden kunnen niet uitrekken

# ---------------- tijdlijn (s) ----------------
T = dict(rust=(0.0, 1.0), pin=(1.0, 1.6), sol=(2.2, 2.7), open=(2.7, 3.05), los=(3.05, 3.9),
         aan=(4.3, 5.1), laden=(5.1, 6.6), klik=(6.6, 7.1), vrij=(7.1, 7.7), rust2=(7.7, 8.2), pin2=(8.4, 9.0), end=(9.0, 9.7))
T_END = T['end'][1]
KOORD_FAR = 150.0
def plunger_free(t):
    """waar de plunjer staat zonder draden: de solenoide trekt hem in en laat hem daar liggen (stroom uit)"""
    a, b = T['sol']; t_d = a + 0.6 * (b - a); p_d = I3 * L_L * math.sin(math.radians(TH_DODE))
    if t < a: return 0.0
    if t < t_d: return p_d * ease((t - a) / (t_d - a))
    if t < b: return p_d + (STROKE - p_d) * ease((t - t_d) / (b - t_d))
    return STROKE
def state(t):
    def u(k): a, b = T[k]; return (t - a) / (b - a)
    s = dict(klauw=0.0, sear=0.0, safety=0.0)
    kx = KOORD[0]; kvis = True
    if t < T['rust'][1]:
        s['phase'] = '1 Gespannen en vergrendeld: de schuine voorvinger drukt de koord omlaag, de staart rust op de searrol'
    elif t < T['pin'][1]:
        s['safety'] = SAFE_OUT * ease(u('pin')); s['phase'] = '2 Veiligheidspin eruit'
    elif t < T['sol'][0]:
        s['safety'] = SAFE_OUT; s['phase'] = '2 Klaar om te schieten'
    elif t < T['sol'][1]:
        s['safety'] = SAFE_OUT; v = u('sol')
        if v < 0.6:
            s['sear'] = sear_of_plunger(plunger_free(t)); s['phase'] = '3 VUUR: solenoide trekt via hefboom H en de draden de sear naar het dode punt'
        else:
            s['sear'] = TH_DODE + (sear_min(0.1) - TH_DODE) * ease((v - 0.6) / 0.4)
            s['phase'] = '3 Voorbij het dode punt: de staart duwt de sear open, de draden hangen slap'
    elif t < T['open'][1]:
        a = CLAW_OPEN * min(1.0, u('open')) ** 2
        s.update(safety=SAFE_OUT, klauw=a, sear=max(sear_min(0.1), sear_min(a)))
        kx = interp(KOORD_FIRE, a) + (4.0 * (a - A_ESC) ** 2 if a > A_ESC else 0.0)
        s['phase'] = '4 Koord duwt de voorvinger weg: klauw draait open, koord vertrekt'
    elif t < T['aan'][0]:
        s.update(safety=SAFE_OUT, klauw=CLAW_OPEN, sear=sear_min(CLAW_OPEN))
        w = min(1.0, (t - T['los'][0]) / (T['los'][1] - T['los'][0]))
        kx = interp(KOORD_FIRE, CLAW_OPEN) + 40.0 + 300.0 * w; kvis = kx < KOORD_FAR
        s['phase'] = '4 Gelost: klauwveer houdt de klauw open (60 graden), sear rust tegen de staart'
    elif t < T['aan'][1]:
        s.update(safety=SAFE_OUT, klauw=CLAW_OPEN, sear=sear_min(CLAW_OPEN))
        kx = KOORD_FAR - (KOORD_FAR - X_CONTACT) * ease(u('aan'))
        s['phase'] = '5 LADEN: de koord wordt recht teruggetrokken, glijdend over de bovenkant van de wanden'
    elif t < T['laden'][1]:
        kx = X_CONTACT + (X_OT - X_CONTACT) * ease(u('laden')); a = interp(KOORD_LOAD, kx)
        s.update(safety=SAFE_OUT, klauw=a, sear=sear_min(a))
        s['phase'] = ('5 Koord duwt de achtervinger: klauw draait dicht' if a > 0.0 else
                      '5 Overslag (2,1 graden voorbij): searveer zet de sear op zijn aanslag')
    elif t < T['klik'][1]:
        kx = X_OT; s.update(safety=SAFE_OUT, klauw=CLAW_OT)
        s['phase'] = '5 Sear staat op zijn aanslag (klik): nu mag de koord terug'
    elif t < T['vrij'][1]:
        kx = X_OT + (KOORD[0] - X_OT) * ease(u('vrij')); s.update(safety=SAFE_OUT, klauw=interp(KOORD_REL, kx))
        s['phase'] = '6 Koord gaat terug naar voor, trekt aan de voorvinger: staart op de searrol = vergrendeld'
    elif t < T['pin2'][0]:
        s['safety'] = SAFE_OUT; s['phase'] = '6 Vergrendeld en gespannen'
    elif t < T['pin2'][1]:
        s['safety'] = SAFE_OUT * (1 - ease(u('pin2'))); s['phase'] = '6 Veiligheidspin terug'
    else:
        s['phase'] = '1 Gespannen en vergrendeld'
    s['plunger'] = max(0.0, min(plunger_free(t), plunger_max_by_sear(s['sear'])))
    s['lever'] = lever_of(s['plunger'])
    s['stoter'] = stoter(s['klauw'])
    s['koord'] = (kx, KOORD[1], kvis)
    return s

JMAP = [('KB4_rev_klauw', 'klauw', 'rev', (40, 0, -4), ('z', -1)),
        ('KB4_rev_sear', 'sear', 'rev', (40, 0, -19), ('x', +1)),
        ('KB4_rev_hefboom_H', 'lever', 'rev', (82, 0, -55), ('x', +1)),
        ('KB4_slide_plunger', 'plunger', 'slide', (100, 0, -55), ('x', +1)),
        ('KB4_slide_klauwveer_stoter', 'stoter', 'slide', (-15.5, 0, -10), ('z', +1)),
        ('KB4_slide_safety_handle', 'safety', 'slide', (55.5, -55, -19), ('y', -1))]
MUST = ('klauw', 'sear')
SCRIPT_JOINTS = 'KB4_1_Joints'
TITEL = 'Kruisboog v4'

# standen voor de foto's: (naam, tijd in de animatie in s). Stand 0 zet alles terug.
STANDEN = [
    ('ALLES TERUG: ruststand, FOTO-onderdelen weg, joint-symbolen weer aan', None),
    ('vergrendeld, veiligheidspin erin  (figuur 1 en figuur 15a)', 0.5),
    ('vergrendeld, veiligheidspin eruit: klaar om te schieten', 2.0),
    ('dode punt: de solenoide trekt de sear 2,15 graden weg', 2.5),
    ('open: klauw 60 graden, koord weg  (figuur 15b)', 3.95),
    ('laden a: de koord duwt tegen de achtervinger  (figuur 16a)', 5.45),
    ('laden b: de klauw is half dicht  (figuur 16b)', 5.85),
    ('laden c: overslag, de sear staat terug op zijn aanslag  (figuur 16c)', 6.85),
    ('opnieuw vergrendeld: koord tegen de voorvinger, pin nog eruit', 7.9),
]

# rijdende camera: (tijd s, doelpunt (x, y, z) mm, azimut, elevatie, beeldhoogte mm)
#   azimut -90 = recht van de voorkant (-y, kant van de veiligheidspin)
CAM_KEYS = [
    (0.0,  (55, 0, -35),   -60, 20, 230),   # overzicht
    (0.9,  (55, -25, -20), -65, 22, 150),   # veiligheidspin
    (1.7,  (55, -25, -20), -65, 22, 150),
    (2.15, (62, 0, -40),   -88,  4, 125),   # zijaanzicht: sear, draden, hefboom H, plunjer
    (2.75, (62, 0, -40),   -88,  4, 125),
    (3.1,  (20, 0, -10),   -84,  6, 120),   # klauw open, koord weg
    (4.1,  (20, 0, -10),   -84,  6, 120),
    (4.9,  (0, 0, 2),      -88,  3,  70),   # dichtbij de klauw: laden
    (7.7,  (0, 0, 2),      -88,  3,  70),
    (8.1,  (35, 0, -30),   -75, 12, 170),   # sear op zijn aanslag, alles vergrendeld
    (8.4,  (55, -25, -20), -65, 22, 150),   # veiligheidspin terug
    (9.0,  (55, -25, -20), -65, 22, 150),
    (9.7,  (55, 0, -35),   -60, 20, 230),   # slotbeeld
]

# ---------------- trekdraden ----------------
DRAAD_RGB = (220, 38, 38)
def _draad(a_pt, c_pt, length, n=30):
    """punten van een draad met vaste lengte tussen a en c: recht als hij strak staat, anders doorhangend"""
    def mk(h): return [(a_pt[0] + (c_pt[0] - a_pt[0]) * k / n, a_pt[1] + (c_pt[1] - a_pt[1]) * k / n - 4 * h * (k / n) * (1 - k / n)) for k in range(n + 1)]
    if math.dist(a_pt, c_pt) >= length - 1e-6: return mk(0.0)
    lo, hi = 0.0, 30.0
    for _ in range(50):
        h = (lo + hi) / 2; pts = mk(h); ln = sum(math.dist(pts[i], pts[i + 1]) for i in range(n))
        lo, hi = (h, hi) if ln < length else (lo, h)
    return mk((lo + hi) / 2)
def draad_lijnen(s):
    out = []
    pin = pin_pos(s['sear']); Bp = rot_cw((P3[0], P3[1] - L_B), -s['lever'], P3); Cp = rot_cw((P3[0], P3[1] - L_C), -s['lever'], P3)
    ang = math.atan2(Bp[1] - pin[1], Bp[0] - pin[0]); a = (pin[0] + R_PEN * math.cos(ang), pin[1] + R_PEN * math.sin(ang))
    out.append(_draad(a, Bp, DRAAD_LB))
    out.append(_draad(Cp, (NOSE[0] + s['plunger'], NOSE[1]), DRAAD_CK, 10))
    return out

# ---------------- koord (rode hulpcilinder) ----------------
def make_koord(design, root, rood=None):
    for o in [o for o in root.occurrences if o.component.name == FOTO + 'koord']: o.deleteMe()
    tb = adsk.fusion.TemporaryBRepManager.get()
    body = tb.createCylinderOrCone(adsk.core.Point3D.create(0, -4.5, 0), 0.175, adsk.core.Point3D.create(0, 4.5, 0), 0.175)
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component; comp.name = FOTO + 'koord'
    if design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        bf = comp.features.baseFeatures.add(); bf.startEdit(); comp.bRepBodies.add(body, bf); bf.finishEdit()
    else:
        comp.bRepBodies.add(body)
    try:
        ap = rood or rood_appearance(design)
        if ap: comp.bRepBodies.item(0).appearance = ap
    except Exception: pass
    return occ
def _zet_koord(occ, s):
    x, z, vis = s['koord']
    m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(x * 0.1, 0, z * 0.1)
    occ.transform2 = m
    if occ.isLightBulbOn != vis: occ.isLightBulbOn = vis
def stand_extra(design, root, s, rood):
    if SHOW_KOORD and s['koord'][2]: _zet_koord(make_koord(design, root, rood), s)
def video_setup(design, root):
    ex = {'koord': None}
    if SHOW_KOORD:
        try: ex['koord'] = make_koord(design, root)
        except Exception as e: L('koord maken mislukt:', e)
    return ex
def video_move(ex, s):
    if ex.get('koord'): _zet_koord(ex['koord'], s)
def video_cleanup(ex):
    if ex.get('koord') and not KEEP_KOORD:
        try: ex['koord'].deleteMe()
        except Exception: pass

# ---------------- veren die meebuigen ----------------
def _klauwveer_punten(s):
    sp = KLAUWVEER; return vervorm_harmonica(sp, (sp['B'][0], sp['B'][1] + s['stoter']))
def _searveer_punten(s):
    return vervorm_blad(SEARVEER, interp(SEARVEER_TABEL, s['sear']))

# =====================================================================================
# GEGEVENS VAN DE VEREN (uit de STEP berekend; niet aanpassen)
#   V = omtrekpunten (x, z) in mm, T = driehoeken, w = aandeel van de verlenging per punt (zigzagveer),
#   phi / k / a / n = hartlijn en plaats van elk punt t.o.v. de hartlijn (bladveer)
# =====================================================================================
KLAUWVEER = {
    'y': (-6.6, 8.4), 'loops': [810, 27, 26],
    'V': [(-14.5, -47), (-14.519, -46.805), (-14.59, -46.591), (-13.686, -46.593), (-12.781, -46.594), (-11.877, -46.595), (-10.972, -46.596), (-10.068, -46.597), (-9.164, -46.598), (-8.259, -46.599), (-7.355, -46.601), (-6.398, -46.598), (-6.129, -46.549), (-5.881, -46.432), (-5.673, -46.255), (-5.518, -46.03), (-5.426, -45.772), (-5.403, -45.5), (-5.453, -45.23), (-5.57, -44.983), (-5.747, -44.775), (-5.972, -44.619), (-6.23, -44.527), (-6.451, -44.502), (-7.402, -44.503), (-8.353, -44.504), (-9.304, -44.505), (-10.255, -44.507), (-11.207, -44.508), (-12.158, -44.509), (-13.109, -44.51), (-14.06, -44.511), (-15.012, -44.513), (-15.963, -44.514), (-16.914, -44.515), (-17.865, -44.516), (-18.817, -44.517), (-19.768, -44.519), (-20.719, -44.52), (-21.67, -44.521), (-22.622, -44.522), (-23.573, -44.524), (-24.524, -44.525), (-24.673, -44.488), (-24.764, -44.398), (-24.797, -44.275), (-24.764, -44.151), (-24.673, -44.061), (-24.524, -44.025), (-23.573, -44.026), (-22.622, -44.027), (-21.67, -44.028), (-20.719, -44.03), (-19.768, -44.031), (-18.817, -44.032), (-17.865, -44.033), (-16.914, -44.034), (-15.963, -44.036), (-15.012, -44.037), (-14.06, -44.038), (-13.109, -44.039), (-12.158, -44.041), (-11.207, -44.042), (-10.255, -44.043), (-9.304, -44.044), (-8.353, -44.045), (-7.402, -44.047), (-6.398, -44.044), (-6.129, -43.995), (-5.881, -43.878), (-5.673, -43.701), (-5.518, -43.476), (-5.426, -43.218), (-5.403, -42.946), (-5.453, -42.677), (-5.57, -42.429), (-5.747, -42.221), (-5.972, -42.065), (-6.23, -41.973), (-6.451, -41.948), (-7.402, -41.949), (-8.353, -41.95), (-9.304, -41.951), (-10.255, -41.953), (-11.207, -41.954), (-12.158, -41.955), (-13.109, -41.956), (-14.06, -41.957), (-15.012, -41.959), (-15.963, -41.96), (-16.914, -41.961), (-17.865, -41.962), (-18.817, -41.964), (-19.768, -41.965), (-20.719, -41.966), (-21.67, -41.967), (-22.622, -41.968), (-23.573, -41.97), (-24.524, -41.971), (-24.673, -41.934), (-24.764, -41.844), (-24.797, -41.721), (-24.764, -41.598), (-24.673, -41.507), (-24.524, -41.471), (-23.573, -41.472), (-22.622, -41.473), (-21.67, -41.475), (-20.719, -41.476), (-19.768, -41.477), (-18.817, -41.478), (-17.865, -41.479), (-16.914, -41.481), (-15.963, -41.482), (-15.012, -41.483), (-14.06, -41.484), (-13.109, -41.485), (-12.158, -41.487), (-11.207, -41.488), (-10.255, -41.489), (-9.304, -41.49), (-8.353, -41.491), (-7.402, -41.493), (-6.398, -41.49), (-6.129, -41.441), (-5.881, -41.324), (-5.673, -41.147), (-5.518, -40.922), (-5.426, -40.664), (-5.403, -40.392), (-5.453, -40.123), (-5.57, -39.875), (-5.747, -39.667), (-5.972, -39.511), (-6.23, -39.419), (-6.451, -39.394), (-7.402, -39.395), (-8.353, -39.396), (-9.304, -39.398), (-10.255, -39.399), (-11.207, -39.4), (-12.158, -39.401), (-13.109, -39.402), (-14.06, -39.404), (-15.012, -39.405), (-15.963, -39.406), (-16.914, -39.407), (-17.865, -39.408), (-18.817, -39.41), (-19.768, -39.411), (-20.719, -39.412), (-21.67, -39.413), (-22.622, -39.414), (-23.573, -39.416), (-24.524, -39.417), (-24.673, -39.38), (-24.764, -39.29), (-24.797, -39.167), (-24.764, -39.044), (-24.673, -38.953), (-24.524, -38.917), (-23.573, -38.918), (-22.622, -38.919), (-21.67, -38.921), (-20.719, -38.922), (-19.768, -38.923), (-18.817, -38.924), (-17.865, -38.925), (-16.914, -38.927), (-15.963, -38.928), (-15.012, -38.929), (-14.06, -38.93), (-13.109, -38.932), (-12.158, -38.933), (-11.207, -38.934), (-10.255, -38.935), (-9.304, -38.936), (-8.353, -38.938), (-7.402, -38.939), (-6.398, -38.937), (-6.129, -38.887), (-5.881, -38.77), (-5.673, -38.593), (-5.518, -38.368), (-5.426, -38.11), (-5.403, -37.838), (-5.453, -37.569), (-5.57, -37.321), (-5.747, -37.113), (-5.972, -36.958), (-6.23, -36.866), (-6.451, -36.84), (-7.402, -36.841), (-8.353, -36.842), (-9.304, -36.844), (-10.255, -36.845), (-11.207, -36.846), (-12.158, -36.847), (-13.109, -36.848), (-14.06, -36.85), (-15.012, -36.851), (-15.963, -36.852), (-16.914, -36.853), (-17.865, -36.855), (-18.817, -36.856), (-19.768, -36.857), (-20.719, -36.858), (-21.67, -36.859), (-22.622, -36.861), (-23.573, -36.862), (-24.524, -36.863), (-24.673, -36.827), (-24.764, -36.736), (-24.797, -36.613), (-24.764, -36.49), (-24.673, -36.4), (-24.524, -36.363), (-23.573, -36.364), (-22.622, -36.366), (-21.67, -36.367), (-20.719, -36.368), (-19.768, -36.369), (-18.817, -36.37), (-17.865, -36.372), (-16.914, -36.373), (-15.963, -36.374), (-15.012, -36.375), (-14.06, -36.376), (-13.109, -36.378), (-12.158, -36.379), (-11.207, -36.38), (-10.255, -36.381), (-9.304, -36.382), (-8.353, -36.384), (-7.402, -36.385), (-6.398, -36.383), (-6.129, -36.333), (-5.881, -36.216), (-5.673, -36.039), (-5.518, -35.814), (-5.426, -35.557), (-5.403, -35.284), (-5.453, -35.015), (-5.57, -34.768), (-5.747, -34.559), (-5.972, -34.404), (-6.23, -34.312), (-6.451, -34.286), (-7.402, -34.287), (-8.353, -34.289), (-9.304, -34.29), (-10.255, -34.291), (-11.207, -34.292), (-12.158, -34.293), (-13.109, -34.295), (-14.06, -34.296), (-15.012, -34.297), (-15.963, -34.298), (-16.914, -34.299), (-17.865, -34.301), (-18.817, -34.302), (-19.768, -34.303), (-20.719, -34.304), (-21.67, -34.305), (-22.622, -34.307), (-23.573, -34.308), (-24.524, -34.309), (-24.673, -34.273), (-24.764, -34.182), (-24.797, -34.059), (-24.764, -33.936), (-24.673, -33.846), (-24.524, -33.809), (-23.573, -33.81), (-22.622, -33.812), (-21.67, -33.813), (-20.719, -33.814), (-19.768, -33.815), (-18.817, -33.816), (-17.865, -33.818), (-16.914, -33.819), (-15.963, -33.82), (-15.012, -33.821), (-14.06, -33.823), (-13.109, -33.824), (-12.158, -33.825), (-11.207, -33.826), (-10.255, -33.827), (-9.304, -33.829), (-8.353, -33.83), (-7.402, -33.831), (-6.398, -33.829), (-6.129, -33.78), (-5.881, -33.662), (-5.673, -33.485), (-5.518, -33.26), (-5.426, -33.003), (-5.403, -32.73), (-5.453, -32.461), (-5.57, -32.214), (-5.747, -32.005), (-5.972, -31.85), (-6.23, -31.758), (-6.451, -31.732), (-7.402, -31.733), (-8.353, -31.735), (-9.304, -31.736), (-10.255, -31.737), (-11.207, -31.738), (-12.158, -31.739), (-13.109, -31.741), (-14.06, -31.742), (-15.012, -31.743), (-15.963, -31.744), (-16.914, -31.746), (-17.865, -31.747), (-18.817, -31.748), (-19.768, -31.749), (-20.719, -31.75), (-21.67, -31.752), (-22.622, -31.753), (-23.573, -31.754), (-24.524, -31.755), (-24.673, -31.719), (-24.764, -31.629), (-24.797, -31.505), (-24.764, -31.382), (-24.673, -31.292), (-24.524, -31.255), (-23.573, -31.256), (-22.622, -31.258), (-21.67, -31.259), (-20.719, -31.26), (-19.768, -31.261), (-18.817, -31.263), (-17.865, -31.264), (-16.914, -31.265), (-15.963, -31.266), (-15.012, -31.267), (-14.06, -31.269), (-13.109, -31.27), (-12.158, -31.271), (-11.207, -31.272), (-10.255, -31.273), (-9.304, -31.275), (-8.353, -31.276), (-7.402, -31.277), (-6.398, -31.275), (-6.129, -31.226), (-5.881, -31.109), (-5.673, -30.931), (-5.518, -30.706), (-5.426, -30.449), (-5.403, -30.176), (-5.453, -29.907), (-5.57, -29.66), (-5.747, -29.451), (-5.972, -29.296), (-6.23, -29.204), (-6.451, -29.178), (-7.355, -29.179), (-8.259, -29.181), (-9.164, -29.182), (-10.068, -29.183), (-10.972, -29.184), (-11.877, -29.185), (-12.781, -29.186), (-13.686, -29.187), (-14.576, -29.163), (-14.519, -28.975), (-14.5, -28.78), (-14.519, -28.585), (-14.576, -28.397), (-14.669, -28.224), (-14.793, -28.073), (-14.944, -27.949), (-15.117, -27.856), (-15.305, -27.799), (-15.505, -27.78), (-16.41, -27.792), (-17.315, -27.804), (-18.22, -27.816), (-19.125, -27.829), (-20.03, -27.841), (-20.935, -27.853), (-21.84, -27.865), (-22.745, -27.877), (-23.65, -27.889), (-24.602, -27.905), (-24.871, -27.954), (-25.119, -28.071), (-25.327, -28.248), (-25.482, -28.473), (-25.574, -28.731), (-25.597, -29.004), (-25.547, -29.273), (-25.43, -29.52), (-25.253, -29.728), (-25.028, -29.884), (-24.77, -29.976), (-24.549, -30.001), (-23.598, -30), (-22.647, -29.999), (-21.696, -29.998), (-20.745, -29.996), (-19.793, -29.995), (-18.842, -29.994), (-17.891, -29.993), (-16.94, -29.992), (-15.988, -29.99), (-15.037, -29.989), (-14.086, -29.988), (-13.135, -29.987), (-12.183, -29.986), (-11.232, -29.984), (-10.281, -29.983), (-9.33, -29.982), (-8.378, -29.981), (-7.427, -29.98), (-6.476, -29.978), (-6.327, -30.015), (-6.236, -30.105), (-6.203, -30.228), (-6.236, -30.352), (-6.327, -30.442), (-6.476, -30.478), (-7.427, -30.477), (-8.378, -30.476), (-9.33, -30.475), (-10.281, -30.473), (-11.232, -30.472), (-12.183, -30.471), (-13.135, -30.47), (-14.086, -30.469), (-15.037, -30.467), (-15.988, -30.466), (-16.94, -30.465), (-17.891, -30.464), (-18.842, -30.463), (-19.793, -30.461), (-20.745, -30.46), (-21.696, -30.459), (-22.647, -30.458), (-23.598, -30.456), (-24.602, -30.459), (-24.871, -30.508), (-25.119, -30.625), (-25.327, -30.802), (-25.482, -31.027), (-25.574, -31.285), (-25.597, -31.557), (-25.547, -31.827), (-25.43, -32.074), (-25.253, -32.282), (-25.028, -32.438), (-24.77, -32.53), (-24.549, -32.555), (-23.598, -32.554), (-22.647, -32.553), (-21.696, -32.552), (-20.745, -32.55), (-19.793, -32.549), (-18.842, -32.548), (-17.891, -32.547), (-16.94, -32.546), (-15.988, -32.544), (-15.037, -32.543), (-14.086, -32.542), (-13.135, -32.541), (-12.183, -32.539), (-11.232, -32.538), (-10.281, -32.537), (-9.33, -32.536), (-8.378, -32.535), (-7.427, -32.533), (-6.476, -32.532), (-6.327, -32.569), (-6.236, -32.659), (-6.203, -32.782), (-6.236, -32.905), (-6.327, -32.996), (-6.476, -33.032), (-7.427, -33.031), (-8.378, -33.03), (-9.33, -33.029), (-10.281, -33.027), (-11.232, -33.026), (-12.183, -33.025), (-13.135, -33.024), (-14.086, -33.022), (-15.037, -33.021), (-15.988, -33.02), (-16.94, -33.019), (-17.891, -33.018), (-18.842, -33.016), (-19.793, -33.015), (-20.745, -33.014), (-21.696, -33.013), (-22.647, -33.012), (-23.598, -33.01), (-24.602, -33.013), (-24.871, -33.062), (-25.119, -33.179), (-25.327, -33.356), (-25.482, -33.581), (-25.574, -33.839), (-25.597, -34.111), (-25.547, -34.38), (-25.43, -34.628), (-25.253, -34.836), (-25.028, -34.992), (-24.77, -35.084), (-24.549, -35.109), (-23.598, -35.108), (-22.647, -35.107), (-21.696, -35.106), (-20.745, -35.104), (-19.793, -35.103), (-18.842, -35.102), (-17.891, -35.101), (-16.94, -35.099), (-15.988, -35.098), (-15.037, -35.097), (-14.086, -35.096), (-13.135, -35.095), (-12.183, -35.093), (-11.232, -35.092), (-10.281, -35.091), (-9.33, -35.09), (-8.378, -35.089), (-7.427, -35.087), (-6.476, -35.086), (-6.327, -35.123), (-6.236, -35.213), (-6.203, -35.336), (-6.236, -35.459), (-6.327, -35.55), (-6.476, -35.586), (-7.427, -35.585), (-8.378, -35.584), (-9.33, -35.582), (-10.281, -35.581), (-11.232, -35.58), (-12.183, -35.579), (-13.135, -35.578), (-14.086, -35.576), (-15.037, -35.575), (-15.988, -35.574), (-16.94, -35.573), (-17.891, -35.572), (-18.842, -35.57), (-19.793, -35.569), (-20.745, -35.568), (-21.696, -35.567), (-22.647, -35.565), (-23.598, -35.564), (-24.602, -35.566), (-24.871, -35.616), (-25.119, -35.733), (-25.327, -35.91), (-25.482, -36.135), (-25.574, -36.393), (-25.597, -36.665), (-25.547, -36.934), (-25.43, -37.182), (-25.253, -37.39), (-25.028, -37.546), (-24.77, -37.637), (-24.549, -37.663), (-23.598, -37.662), (-22.647, -37.661), (-21.696, -37.659), (-20.745, -37.658), (-19.793, -37.657), (-18.842, -37.656), (-17.891, -37.655), (-16.94, -37.653), (-15.988, -37.652), (-15.037, -37.651), (-14.086, -37.65), (-13.135, -37.649), (-12.183, -37.647), (-11.232, -37.646), (-10.281, -37.645), (-9.33, -37.644), (-8.378, -37.642), (-7.427, -37.641), (-6.476, -37.64), (-6.327, -37.676), (-6.236, -37.767), (-6.203, -37.89), (-6.236, -38.013), (-6.327, -38.104), (-6.476, -38.14), (-7.427, -38.139), (-8.378, -38.138), (-9.33, -38.136), (-10.281, -38.135), (-11.232, -38.134), (-12.183, -38.133), (-13.135, -38.131), (-14.086, -38.13), (-15.037, -38.129), (-15.988, -38.128), (-16.94, -38.127), (-17.891, -38.125), (-18.842, -38.124), (-19.793, -38.123), (-20.745, -38.122), (-21.696, -38.121), (-22.647, -38.119), (-23.598, -38.118), (-24.602, -38.12), (-24.871, -38.17), (-25.119, -38.287), (-25.327, -38.464), (-25.482, -38.689), (-25.574, -38.947), (-25.597, -39.219), (-25.547, -39.488), (-25.43, -39.735), (-25.253, -39.944), (-25.028, -40.099), (-24.77, -40.191), (-24.549, -40.217), (-23.598, -40.216), (-22.647, -40.215), (-21.696, -40.213), (-20.745, -40.212), (-19.793, -40.211), (-18.842, -40.21), (-17.891, -40.208), (-16.94, -40.207), (-15.988, -40.206), (-15.037, -40.205), (-14.086, -40.204), (-13.135, -40.202), (-12.183, -40.201), (-11.232, -40.2), (-10.281, -40.199), (-9.33, -40.198), (-8.378, -40.196), (-7.427, -40.195), (-6.476, -40.194), (-6.327, -40.23), (-6.236, -40.321), (-6.203, -40.444), (-6.236, -40.567), (-6.327, -40.657), (-6.476, -40.694), (-7.427, -40.693), (-8.378, -40.691), (-9.33, -40.69), (-10.281, -40.689), (-11.232, -40.688), (-12.183, -40.687), (-13.135, -40.685), (-14.086, -40.684), (-15.037, -40.683), (-15.988, -40.682), (-16.94, -40.681), (-17.891, -40.679), (-18.842, -40.678), (-19.793, -40.677), (-20.745, -40.676), (-21.696, -40.674), (-22.647, -40.673), (-23.598, -40.672), (-24.602, -40.674), (-24.871, -40.723), (-25.119, -40.841), (-25.327, -41.018), (-25.482, -41.243), (-25.574, -41.5), (-25.597, -41.773), (-25.547, -42.042), (-25.43, -42.289), (-25.253, -42.498), (-25.028, -42.653), (-24.77, -42.745), (-24.549, -42.771), (-23.598, -42.77), (-22.647, -42.768), (-21.696, -42.767), (-20.745, -42.766), (-19.793, -42.765), (-18.842, -42.764), (-17.891, -42.762), (-16.94, -42.761), (-15.988, -42.76), (-15.037, -42.759), (-14.086, -42.758), (-13.135, -42.756), (-12.183, -42.755), (-11.232, -42.754), (-10.281, -42.753), (-9.33, -42.751), (-8.378, -42.75), (-7.427, -42.749), (-6.476, -42.748), (-6.327, -42.784), (-6.236, -42.875), (-6.203, -42.998), (-6.236, -43.121), (-6.327, -43.211), (-6.476, -43.248), (-7.427, -43.247), (-8.378, -43.245), (-9.33, -43.244), (-10.281, -43.243), (-11.232, -43.242), (-12.183, -43.241), (-13.135, -43.239), (-14.086, -43.238), (-15.037, -43.237), (-15.988, -43.236), (-16.94, -43.234), (-17.891, -43.233), (-18.842, -43.232), (-19.793, -43.231), (-20.745, -43.23), (-21.696, -43.228), (-22.647, -43.227), (-23.598, -43.226), (-24.602, -43.228), (-24.871, -43.277), (-25.119, -43.395), (-25.327, -43.572), (-25.482, -43.797), (-25.574, -44.054), (-25.597, -44.327), (-25.547, -44.596), (-25.43, -44.843), (-25.253, -45.052), (-25.028, -45.207), (-24.77, -45.299), (-24.549, -45.325), (-23.598, -45.324), (-22.647, -45.322), (-21.696, -45.321), (-20.745, -45.32), (-19.793, -45.319), (-18.842, -45.317), (-17.891, -45.316), (-16.94, -45.315), (-15.988, -45.314), (-15.037, -45.313), (-14.086, -45.311), (-13.135, -45.31), (-12.183, -45.309), (-11.232, -45.308), (-10.281, -45.307), (-9.33, -45.305), (-8.378, -45.304), (-7.427, -45.303), (-6.476, -45.302), (-6.327, -45.338), (-6.236, -45.428), (-6.203, -45.552), (-6.236, -45.675), (-6.327, -45.765), (-6.476, -45.802), (-7.427, -45.8), (-8.378, -45.799), (-9.33, -45.798), (-10.281, -45.797), (-11.232, -45.796), (-12.183, -45.794), (-13.135, -45.793), (-14.086, -45.792), (-15.037, -45.791), (-15.988, -45.79), (-16.94, -45.788), (-17.891, -45.787), (-18.842, -45.786), (-19.793, -45.785), (-20.745, -45.784), (-21.696, -45.782), (-22.647, -45.781), (-23.598, -45.78), (-24.602, -45.782), (-24.871, -45.831), (-25.119, -45.948), (-25.327, -46.126), (-25.482, -46.351), (-25.574, -46.608), (-25.597, -46.881), (-25.547, -47.15), (-25.43, -47.397), (-25.253, -47.606), (-25.028, -47.761), (-24.77, -47.853), (-24.555, -47.879), (-23.65, -47.891), (-22.745, -47.903), (-21.84, -47.915), (-20.935, -47.927), (-20.03, -47.939), (-19.125, -47.951), (-18.22, -47.964), (-17.315, -47.976), (-16.41, -47.988), (-15.5, -48), (-15.305, -47.981), (-15.117, -47.924), (-14.944, -47.831), (-14.793, -47.707), (-14.669, -47.556), (-14.576, -47.383), (-14.519, -47.195), (-16.482, -47.187), (-17.375, -47.175), (-18.268, -47.163), (-19.161, -47.151), (-20.055, -47.139), (-20.948, -47.127), (-21.841, -47.115), (-22.735, -47.103), (-23.628, -47.091), (-24.521, -47.079), (-24.673, -47.042), (-24.764, -46.952), (-24.797, -46.829), (-24.764, -46.705), (-24.673, -46.615), (-24.524, -46.579), (-23.622, -46.58), (-22.721, -46.581), (-21.819, -46.582), (-20.917, -46.583), (-20.016, -46.584), (-19.114, -46.586), (-18.212, -46.587), (-17.31, -46.588), (-16.424, -46.617), (-16.481, -46.805), (-16.5, -47), (-23.628, -28.689), (-22.735, -28.677), (-21.841, -28.665), (-20.948, -28.653), (-20.055, -28.641), (-19.161, -28.629), (-18.268, -28.617), (-17.375, -28.605), (-16.482, -28.593), (-16.5, -28.78), (-16.481, -28.975), (-16.409, -29.191), (-17.31, -29.192), (-18.212, -29.193), (-19.114, -29.194), (-20.016, -29.196), (-20.917, -29.197), (-21.819, -29.198), (-22.721, -29.199), (-23.622, -29.2), (-24.614, -29.189), (-24.724, -29.126), (-24.788, -29.015), (-24.788, -28.888), (-24.724, -28.777), (-24.614, -28.713)],
    'T': [(808, 809, 2), (806, 807, 2), (804, 2, 803), (802, 803, 2), (800, 801, 810), (818, 794, 817), (819, 793, 818), (791, 820, 790), (789, 790, 820), (786, 787, 822), (784, 785, 823), (783, 784, 823), (781, 782, 824), (797, 814, 796), (798, 813, 797), (799, 812, 798), (810, 811, 800), (835, 836, 810), (828, 778, 827), (780, 825, 779), (822, 823, 785), (779, 827, 778), (776, 830, 775), (773, 774, 832), (771, 772, 834), (770, 771, 834), (765, 766, 6), (763, 764, 8), (34, 745, 33), (744, 35, 743), (38, 741, 37), (39, 740, 38), (40, 739, 39), (44, 733, 43), (733, 734, 43), (732, 44, 731), (730, 731, 45), (728, 729, 46), (726, 727, 47), (724, 725, 48), (722, 723, 49), (719, 720, 52), (716, 717, 55), (713, 714, 58), (63, 709, 62), (65, 707, 64), (704, 705, 68), (90, 689, 89), (92, 687, 91), (94, 685, 93), (97, 682, 96), (680, 98, 679), (678, 679, 99), (676, 677, 100), (674, 675, 101), (672, 673, 102), (670, 671, 103), (668, 669, 104), (666, 667, 105), (663, 664, 108), (660, 661, 111), (657, 658, 114), (653, 654, 118), (651, 652, 120), (633, 146, 632), (632, 147, 631), (630, 149, 629), (629, 150, 628), (628, 151, 627), (153, 626, 152), (155, 623, 154), (623, 155, 622), (621, 622, 155), (619, 620, 156), (616, 617, 158), (615, 616, 158), (612, 613, 160), (611, 612, 160), (607, 608, 164), (172, 600, 171), (596, 176, 595), (177, 595, 176), (576, 203, 575), (575, 204, 574), (206, 573, 205), (207, 572, 206), (208, 571, 207), (209, 570, 208), (211, 567, 210), (567, 211, 566), (565, 566, 211), (563, 564, 212), (560, 561, 214), (559, 560, 214), (556, 557, 216), (555, 556, 216), (227, 545, 226), (228, 544, 227), (229, 543, 228), (542, 230, 541), (540, 232, 539), (539, 233, 538), (259, 520, 258), (519, 260, 518), (262, 517, 261), (264, 515, 263), (514, 265, 513), (267, 511, 266), (510, 511, 267), (506, 269, 505), (506, 507, 269), (504, 505, 270), (502, 503, 271), (500, 501, 272), (498, 499, 273), (494, 495, 277), (490, 491, 281), (486, 487, 285), (482, 483, 289), (291, 481, 290), (465, 314, 464), (316, 463, 315), (317, 462, 316), (461, 318, 460), (320, 459, 319), (321, 458, 320), (323, 324, 453), (453, 454, 323), (452, 453, 324), (450, 451, 325), (448, 449, 326), (446, 447, 327), (444, 445, 328), (442, 443, 329), (436, 437, 335), (434, 435, 337), (432, 433, 339), (428, 429, 343), (425, 348, 424), (412, 367, 411), (411, 368, 410), (855, 402, 854), (399, 400, 857), (398, 399, 857), (396, 397, 858), (860, 394, 859), (392, 393, 860), (390, 391, 861), (389, 390, 862), (404, 853, 403), (850, 851, 406), (366, 413, 365), (846, 847, 848), (385, 840, 384), (388, 837, 387), (860, 861, 392), (838, 386, 837), (382, 843, 381), (377, 378, 848), (375, 376, 848), (373, 374, 848), (371, 848, 370), (369, 370, 848), (363, 416, 362), (418, 361, 417), (420, 358, 419), (357, 358, 420), (355, 356, 421), (423, 352, 422), (351, 352, 423), (349, 350, 424), (347, 348, 425), (345, 346, 426), (343, 344, 428), (341, 342, 430), (337, 338, 434), (332, 333, 439), (329, 330, 442), (467, 312, 466), (468, 311, 467), (310, 469, 309), (309, 470, 308), (472, 307, 471), (474, 305, 473), (476, 302, 475), (301, 302, 476), (298, 299, 477), (296, 297, 478), (295, 479, 294), (293, 294, 480), (291, 292, 481), (289, 290, 482), (287, 288, 484), (285, 286, 486), (282, 283, 489), (280, 281, 491), (277, 278, 494), (275, 276, 496), (273, 499, 272), (523, 256, 522), (525, 254, 524), (526, 253, 525), (528, 251, 527), (249, 530, 248), (531, 248, 530), (246, 532, 245), (243, 244, 533), (242, 243, 533), (239, 240, 535), (238, 239, 535), (235, 236, 537), (234, 235, 537), (547, 225, 546), (224, 548, 223), (223, 549, 222), (551, 221, 550), (553, 219, 552), (554, 218, 553), (216, 217, 555), (579, 200, 578), (580, 199, 579), (198, 581, 197), (197, 582, 196), (584, 195, 583), (586, 193, 585), (588, 190, 587), (189, 190, 588), (186, 187, 589), (184, 185, 590), (183, 591, 182), (181, 182, 592), (179, 180, 593), (176, 596, 175), (173, 599, 172), (171, 601, 170), (168, 169, 603), (167, 168, 604), (164, 165, 607), (161, 162, 610), (144, 635, 143), (637, 142, 636), (141, 638, 140), (139, 640, 138), (642, 137, 641), (136, 643, 135), (133, 134, 644), (132, 133, 644), (129, 130, 646), (127, 128, 647), (125, 126, 648), (124, 125, 648), (650, 122, 649), (119, 120, 652), (117, 118, 654), (115, 116, 656), (113, 114, 658), (111, 112, 660), (109, 110, 662), (107, 108, 664), (105, 106, 666), (692, 87, 691), (693, 86, 692), (85, 694, 84), (84, 695, 83), (83, 696, 82), (81, 698, 80), (700, 78, 699), (77, 78, 700), (74, 75, 701), (72, 73, 702), (71, 703, 70), (69, 70, 704), (67, 68, 705), (707, 65, 706), (710, 62, 709), (60, 61, 711), (58, 59, 713), (56, 57, 715), (54, 55, 717), (52, 53, 719), (50, 51, 721), (48, 49, 723), (31, 748, 30), (749, 30, 748), (28, 751, 27), (754, 25, 753), (23, 755, 22), (21, 22, 756), (19, 20, 757), (17, 18, 758), (15, 16, 759), (13, 14, 760), (11, 12, 761), (9, 10, 762), (7, 8, 764), (3, 4, 768), (0, 1, 2), (808, 2, 807), (805, 2, 804), (799, 800, 811), (793, 819, 792), (792, 819, 791), (786, 822, 785), (782, 783, 824), (834, 835, 810), (778, 828, 777), (823, 824, 783), (829, 777, 828), (772, 773, 833), (766, 767, 5), (762, 763, 9), (745, 34, 744), (743, 36, 742), (741, 38, 740), (739, 40, 738), (43, 735, 42), (733, 44, 732), (727, 728, 46), (723, 724, 48), (714, 715, 57), (708, 64, 707), (91, 688, 90), (93, 686, 92), (685, 94, 684), (681, 98, 680), (102, 673, 101), (671, 672, 102), (105, 667, 104), (662, 663, 109), (656, 657, 115), (654, 655, 117), (650, 651, 121), (147, 632, 146), (150, 629, 149), (152, 627, 151), (625, 154, 624), (620, 621, 156), (614, 615, 159), (614, 159, 613), (608, 609, 163), (602, 170, 601), (597, 175, 596), (204, 575, 203), (573, 206, 572), (571, 208, 570), (569, 210, 568), (564, 565, 212), (558, 559, 215), (557, 558, 215), (231, 541, 230), (232, 540, 231), (234, 538, 233), (520, 259, 519), (261, 518, 260), (517, 262, 516), (515, 264, 514), (266, 513, 265), (513, 266, 512), (269, 507, 268), (503, 504, 270), (499, 500, 272), (495, 496, 276), (491, 492, 280), (487, 488, 284), (483, 484, 288), (315, 464, 314), (462, 317, 461), (319, 460, 318), (458, 321, 457), (323, 455, 322), (452, 324, 451), (447, 448, 326), (443, 444, 328), (435, 436, 336), (431, 432, 340), (427, 428, 344), (848, 410, 368), (402, 855, 401), (400, 401, 856), (394, 860, 393), (391, 392, 861), (396, 859, 395), (406, 851, 405), (845, 846, 848), (841, 384, 840), (387, 837, 386), (861, 862, 390), (840, 385, 839), (843, 382, 842), (379, 845, 378), (374, 375, 848), (372, 848, 371), (417, 362, 416), (361, 418, 360), (359, 360, 419), (354, 355, 421), (350, 351, 423), (346, 347, 425), (338, 339, 433), (333, 334, 438), (330, 331, 441), (469, 310, 468), (471, 308, 470), (307, 472, 306), (305, 474, 304), (303, 304, 475), (479, 296, 478), (296, 479, 295), (482, 290, 481), (283, 284, 488), (278, 279, 493), (256, 523, 255), (254, 525, 253), (252, 527, 251), (530, 249, 529), (532, 246, 531), (245, 532, 244), (536, 238, 535), (237, 536, 236), (548, 224, 547), (550, 222, 549), (552, 220, 551), (218, 554, 217), (581, 198, 580), (583, 196, 582), (195, 584, 194), (193, 586, 192), (191, 192, 587), (591, 184, 590), (184, 591, 183), (178, 179, 593), (599, 173, 598), (601, 171, 600), (603, 169, 602), (166, 606, 165), (162, 163, 609), (143, 636, 142), (638, 141, 637), (640, 139, 639), (138, 641, 137), (643, 136, 642), (135, 643, 134), (126, 127, 647), (646, 647, 128), (121, 122, 650), (118, 119, 653), (114, 115, 657), (106, 107, 665), (694, 85, 693), (695, 84, 694), (697, 82, 696), (699, 80, 698), (80, 699, 79), (703, 72, 702), (72, 703, 71), (66, 706, 65), (59, 60, 712), (52, 720, 51), (748, 31, 747), (752, 27, 751), (26, 753, 25), (24, 755, 23), (17, 758, 16), (14, 15, 759), (10, 11, 761), (6, 7, 765), (2, 3, 769), (0, 2, 809), (801, 802, 810), (794, 818, 793), (821, 822, 787), (830, 776, 829), (781, 824, 825), (777, 829, 776), (774, 775, 831), (767, 768, 4), (36, 743, 35), (37, 742, 36), (738, 41, 737), (736, 42, 735), (726, 47, 725), (715, 716, 56), (62, 710, 61), (688, 91, 687), (95, 684, 94), (682, 97, 681), (100, 101, 675), (665, 666, 106), (661, 662, 110), (655, 656, 116), (124, 649, 123), (148, 631, 147), (627, 152, 626), (154, 625, 153), (158, 159, 615), (606, 607, 165), (604, 168, 603), (175, 597, 174), (205, 574, 204), (570, 209, 569), (210, 569, 209), (213, 214, 561), (541, 231, 540), (263, 516, 262), (265, 514, 264), (508, 268, 507), (497, 498, 274), (492, 493, 279), (488, 489, 283), (463, 316, 462), (459, 320, 458), (456, 322, 455), (445, 446, 327), (430, 431, 341), (426, 427, 345), (410, 848, 409), (403, 854, 402), (395, 859, 394), (852, 405, 851), (839, 386, 838), (389, 862, 388), (384, 841, 383), (380, 845, 379), (373, 848, 372), (362, 417, 361), (353, 422, 352), (344, 345, 427), (339, 340, 432), (334, 335, 437), (470, 309, 469), (473, 306, 472), (306, 473, 305), (478, 298, 477), (288, 289, 483), (281, 282, 490), (276, 277, 495), (255, 524, 254), (527, 252, 526), (250, 529, 249), (248, 531, 247), (238, 536, 237), (549, 223, 548), (219, 553, 218), (582, 197, 581), (585, 194, 584), (194, 585, 193), (590, 186, 589), (598, 174, 597), (166, 167, 605), (140, 639, 139), (137, 642, 136), (129, 646, 128), (120, 121, 651), (108, 109, 663), (86, 693, 85), (82, 697, 81), (698, 81, 697), (702, 74, 701), (64, 708, 63), (57, 58, 714), (53, 54, 718), (32, 747, 31), (753, 26, 752), (755, 24, 754), (757, 758, 18), (8, 9, 763), (806, 2, 805), (817, 794, 816), (788, 821, 787), (781, 825, 780), (831, 775, 830), (768, 769, 3), (742, 37, 741), (717, 718, 54), (712, 60, 711), (686, 93, 685), (683, 96, 682), (664, 665, 107), (151, 628, 150), (174, 598, 173), (572, 207, 571), (518, 261, 517), (516, 263, 515), (496, 497, 275), (484, 485, 287), (318, 461, 317), (409, 848, 408), (854, 403, 853), (859, 396, 858), (837, 388, 862), (842, 383, 841), (381, 844, 380), (368, 369, 848), (416, 363, 415), (342, 343, 429), (331, 332, 440), (308, 471, 307), (286, 287, 485), (273, 274, 498), (253, 526, 252), (251, 528, 250), (221, 551, 220), (196, 583, 195), (600, 172, 599), (163, 164, 608), (641, 138, 640), (116, 117, 655), (110, 111, 661), (87, 692, 86), (696, 83, 695), (709, 63, 708), (27, 752, 26), (25, 754, 24), (5, 6, 766), (795, 816, 794), (789, 821, 788), (826, 779, 825), (769, 770, 2), (41, 738, 40), (684, 95, 683), (96, 683, 95), (659, 660, 112), (631, 148, 630), (604, 605, 167), (574, 205, 573), (260, 519, 259), (493, 494, 278), (849, 408, 848), (405, 852, 404), (398, 858, 397), (386, 839, 385), (844, 845, 380), (340, 341, 431), (311, 468, 310), (284, 285, 487), (524, 255, 523), (199, 580, 198), (170, 602, 169), (639, 140, 638), (112, 113, 659), (88, 691, 87), (711, 61, 710), (751, 28, 750), (4, 5, 767), (820, 821, 789), (827, 779, 826), (764, 765, 7), (687, 92, 686), (658, 659, 113), (149, 630, 148), (203, 576, 202), (521, 258, 520), (489, 490, 282), (408, 849, 407), (406, 407, 850), (857, 858, 398), (383, 842, 382), (336, 337, 435), (312, 467, 311), (279, 280, 492), (529, 250, 528), (200, 579, 199), (160, 161, 611), (142, 637, 141), (103, 104, 669), (691, 88, 690), (55, 56, 716), (29, 750, 28), (819, 820, 791), (831, 832, 774), (761, 762, 10), (689, 90, 688), (652, 653, 119), (146, 633, 145), (577, 202, 576), (258, 521, 257), (480, 481, 292), (368, 411, 367), (856, 857, 400), (844, 381, 843), (335, 336, 436), (474, 475, 304), (271, 272, 501), (586, 587, 192), (636, 143, 635), (49, 50, 722), (750, 29, 749), (816, 795, 815), (832, 833, 773), (97, 98, 681), (626, 153, 625), (202, 577, 201), (367, 412, 366), (855, 856, 401), (845, 848, 378), (328, 329, 443), (635, 144, 634), (30, 749, 29), (796, 815, 795), (833, 834, 772), (413, 366, 412), (853, 404, 852), (377, 848, 376), (747, 32, 746), (815, 796, 814), (414, 365, 413), (849, 850, 407), (365, 414, 364), (814, 797, 813), (415, 364, 414), (364, 415, 363), (813, 798, 812), (418, 419, 360), (812, 799, 811), (359, 419, 358), (2, 810, 802), (357, 420, 356), (834, 810, 2), (420, 421, 356), (834, 2, 770), (422, 354, 421), (760, 761, 12), (354, 422, 353), (13, 760, 12), (423, 424, 350), (759, 760, 14), (349, 424, 348), (758, 759, 16), (426, 346, 425), (19, 757, 18), (429, 430, 342), (756, 757, 20), (433, 434, 338), (21, 756, 20), (437, 438, 334), (755, 756, 22), (438, 439, 333), (33, 746, 32), (439, 440, 332), (746, 33, 745), (440, 441, 331), (35, 744, 34), (441, 442, 330), (740, 39, 739), (327, 328, 445), (42, 737, 41), (326, 327, 447), (737, 42, 736), (325, 326, 449), (735, 43, 734), (450, 325, 449), (44, 45, 731), (324, 325, 451), (730, 45, 729), (455, 323, 454), (45, 46, 729), (457, 322, 456), (46, 47, 727), (322, 457, 321), (47, 48, 725), (460, 319, 459), (721, 722, 50), (464, 315, 463), (720, 721, 51), (314, 465, 313), (718, 719, 53), (466, 313, 465), (712, 713, 59), (313, 466, 312), (706, 66, 705), (303, 475, 302), (67, 705, 66), (301, 476, 300), (69, 704, 68), (477, 300, 476), (703, 704, 70), (300, 477, 299), (74, 702, 73), (298, 478, 297), (76, 701, 75), (479, 480, 294), (701, 76, 700), (293, 480, 292), (77, 700, 76), (485, 486, 286), (79, 699, 78), (274, 275, 497), (89, 690, 88), (502, 271, 501), (690, 89, 689), (270, 271, 503), (98, 99, 679), (269, 270, 505), (678, 99, 677), (509, 268, 508), (100, 677, 99), (268, 509, 267), (676, 100, 675), (510, 267, 509), (674, 101, 673), (512, 266, 511), (102, 103, 671), (522, 257, 521), (670, 103, 669), (257, 522, 256), (668, 104, 667), (247, 531, 246), (123, 649, 122), (532, 533, 244), (648, 649, 124), (242, 533, 534), (647, 648, 126), (242, 534, 241), (645, 646, 130), (241, 534, 240), (131, 645, 130), (535, 240, 534), (132, 645, 131), (536, 537, 236), (644, 645, 132), (234, 537, 538), (643, 644, 134), (233, 539, 232), (145, 634, 144), (230, 542, 229), (634, 145, 633), (543, 229, 542), (624, 154, 623), (544, 228, 543), (155, 156, 621), (545, 227, 544), (619, 156, 157), (546, 226, 545), (619, 157, 618), (226, 546, 225), (618, 157, 617), (225, 547, 224), (157, 158, 617), (222, 550, 221), (159, 160, 613), (220, 552, 219), (611, 161, 610), (555, 217, 554), (609, 610, 162), (215, 216, 557), (605, 606, 166), (214, 215, 559), (595, 177, 594), (562, 213, 561), (178, 594, 177), (563, 213, 562), (594, 178, 593), (212, 213, 563), (592, 593, 180), (211, 212, 565), (181, 592, 180), (568, 210, 567), (591, 592, 182), (578, 201, 577), (186, 590, 185), (201, 578, 200), (188, 589, 187), (191, 587, 190), (589, 188, 588), (189, 588, 188)],
    'A': (-15.5, -48), 'B': (-15.5, -27.78),
    'w': [0.0041, 0.0049, 0.0056, 0.0093, 0.0129, 0.0164, 0.02, 0.0238, 0.0274, 0.0309, 0.0346, 0.0383, 0.0393, 0.0402, 0.0416, 0.0425, 0.0434, 0.0438, 0.044, 0.0441, 0.0448, 0.045, 0.045, 0.0453, 0.0476, 0.0514, 0.0552, 0.0589, 0.0627, 0.0665, 0.0703, 0.074, 0.0778, 0.0816, 0.0854, 0.0891, 0.0929, 0.0967, 0.1004, 0.1042, 0.108, 0.112, 0.1157, 0.1164, 0.117, 0.1176, 0.118, 0.1185, 0.1192, 0.123, 0.127, 0.1307, 0.1345, 0.1383, 0.1421, 0.1458, 0.1496, 0.1534, 0.1572, 0.1609, 0.1647, 0.1685, 0.1723, 0.176, 0.1798, 0.1836, 0.1874, 0.1913, 0.1921, 0.1933, 0.1946, 0.1955, 0.1964, 0.1968, 0.197, 0.1972, 0.1978, 0.198, 0.1981, 0.1986, 0.2007, 0.2044, 0.2082, 0.212, 0.2158, 0.2195, 0.2233, 0.2271, 0.2308, 0.2346, 0.2384, 0.2422, 0.2459, 0.2497, 0.2535, 0.2573, 0.261, 0.265, 0.2688, 0.2695, 0.27, 0.2706, 0.271, 0.2716, 0.2723, 0.276, 0.28, 0.2838, 0.2876, 0.2913, 0.2951, 0.2989, 0.3027, 0.3064, 0.3102, 0.314, 0.3178, 0.3215, 0.3253, 0.3291, 0.3329, 0.3366, 0.3404, 0.3444, 0.3452, 0.3466, 0.3477, 0.3487, 0.3495, 0.3499, 0.3502, 0.3502, 0.3509, 0.3511, 0.3511, 0.3516, 0.3538, 0.3576, 0.3613, 0.3651, 0.3689, 0.3726, 0.3763, 0.3801, 0.3839, 0.3877, 0.3914, 0.3952, 0.399, 0.4028, 0.4065, 0.4103, 0.4141, 0.4181, 0.4221, 0.4225, 0.4231, 0.4237, 0.4241, 0.4246, 0.4253, 0.4291, 0.4331, 0.4368, 0.4406, 0.4444, 0.4482, 0.4519, 0.4557, 0.4595, 0.4633, 0.467, 0.4708, 0.4746, 0.4784, 0.4821, 0.4859, 0.4897, 0.4935, 0.4974, 0.4985, 0.4997, 0.5007, 0.5017, 0.5025, 0.5029, 0.5032, 0.5035, 0.5039, 0.5042, 0.5042, 0.5047, 0.5068, 0.5106, 0.5144, 0.5182, 0.5219, 0.5257, 0.5295, 0.5332, 0.5369, 0.5407, 0.5445, 0.5483, 0.552, 0.5558, 0.5596, 0.5634, 0.5671, 0.5711, 0.5752, 0.5756, 0.5761, 0.5767, 0.5771, 0.5777, 0.5784, 0.5821, 0.5861, 0.5899, 0.5937, 0.5974, 0.6012, 0.605, 0.6088, 0.6125, 0.6163, 0.6201, 0.6239, 0.6276, 0.6314, 0.6352, 0.639, 0.6427, 0.6465, 0.6505, 0.6515, 0.6527, 0.6537, 0.6548, 0.6556, 0.656, 0.6563, 0.6565, 0.657, 0.6572, 0.6572, 0.6577, 0.6599, 0.6636, 0.6674, 0.6712, 0.675, 0.6787, 0.6825, 0.6863, 0.6901, 0.6938, 0.6976, 0.7013, 0.7051, 0.7089, 0.7126, 0.7164, 0.7202, 0.7242, 0.7282, 0.7287, 0.729, 0.7297, 0.73, 0.7306, 0.7313, 0.7351, 0.739, 0.7428, 0.7466, 0.7504, 0.7541, 0.7579, 0.7617, 0.7655, 0.7692, 0.773, 0.7768, 0.7806, 0.7843, 0.7881, 0.7919, 0.7957, 0.7994, 0.8034, 0.8045, 0.8056, 0.8067, 0.8077, 0.8085, 0.8089, 0.8092, 0.8094, 0.8099, 0.8102, 0.8101, 0.8107, 0.8129, 0.8167, 0.8205, 0.8242, 0.828, 0.8318, 0.8356, 0.8393, 0.8431, 0.8469, 0.8507, 0.8544, 0.8582, 0.862, 0.8657, 0.8695, 0.8732, 0.8772, 0.8811, 0.8817, 0.882, 0.8827, 0.8831, 0.8837, 0.8843, 0.8881, 0.8921, 0.8959, 0.8996, 0.9034, 0.9072, 0.911, 0.9147, 0.9185, 0.9223, 0.9261, 0.9298, 0.9336, 0.9374, 0.9412, 0.9449, 0.9487, 0.9525, 0.9564, 0.9575, 0.9587, 0.9597, 0.9607, 0.9615, 0.962, 0.9622, 0.9625, 0.963, 0.9632, 0.9635, 0.9637, 0.9658, 0.9693, 0.9729, 0.9765, 0.9803, 0.9838, 0.9874, 0.991, 0.9947, 0.9953, 0.9961, 0.9969, 0.9976, 0.9986, 0.9994, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0.9989, 0.9951, 0.9914, 0.9876, 0.9838, 0.98, 0.9763, 0.9725, 0.9687, 0.9649, 0.9612, 0.9605, 0.96, 0.9591, 0.9584, 0.958, 0.9573, 0.9535, 0.9497, 0.946, 0.9422, 0.9384, 0.9346, 0.9309, 0.9271, 0.9233, 0.9195, 0.9158, 0.912, 0.9082, 0.9044, 0.9007, 0.8969, 0.8931, 0.8893, 0.887, 0.8866, 0.8866, 0.8862, 0.8859, 0.8858, 0.8854, 0.885, 0.8842, 0.883, 0.882, 0.8806, 0.8799, 0.8761, 0.8724, 0.8686, 0.8648, 0.861, 0.8572, 0.8534, 0.8496, 0.8459, 0.8421, 0.8383, 0.8345, 0.8308, 0.827, 0.8232, 0.8194, 0.8157, 0.8119, 0.8081, 0.8074, 0.807, 0.8061, 0.8054, 0.8048, 0.8042, 0.8005, 0.7967, 0.7929, 0.7891, 0.7854, 0.7816, 0.7778, 0.774, 0.7703, 0.7665, 0.7627, 0.7589, 0.7552, 0.7514, 0.7476, 0.7438, 0.7401, 0.7363, 0.734, 0.7335, 0.7335, 0.7331, 0.7329, 0.7327, 0.7323, 0.7319, 0.7308, 0.73, 0.7289, 0.7276, 0.7269, 0.7231, 0.7193, 0.7155, 0.7118, 0.708, 0.7042, 0.7004, 0.6966, 0.6928, 0.689, 0.6853, 0.6815, 0.6777, 0.6739, 0.6702, 0.6664, 0.6626, 0.6588, 0.6551, 0.6544, 0.6538, 0.6531, 0.6525, 0.6519, 0.6513, 0.6475, 0.6438, 0.64, 0.6362, 0.6324, 0.6287, 0.6249, 0.6211, 0.6173, 0.6136, 0.6098, 0.606, 0.6022, 0.5985, 0.5947, 0.5909, 0.5871, 0.5834, 0.581, 0.5806, 0.5806, 0.5802, 0.5798, 0.5797, 0.5793, 0.5789, 0.5778, 0.5769, 0.5759, 0.5745, 0.5738, 0.57, 0.5663, 0.5625, 0.5587, 0.5549, 0.5512, 0.5474, 0.5436, 0.5398, 0.5361, 0.5322, 0.5284, 0.5247, 0.5209, 0.5171, 0.5133, 0.5096, 0.5058, 0.502, 0.5013, 0.5008, 0.5001, 0.4994, 0.4989, 0.4983, 0.4945, 0.4907, 0.4869, 0.4832, 0.4794, 0.4756, 0.4718, 0.4681, 0.4643, 0.4605, 0.4567, 0.453, 0.4492, 0.4454, 0.4416, 0.4379, 0.4341, 0.4303, 0.428, 0.4275, 0.4275, 0.4272, 0.4268, 0.4266, 0.4262, 0.4258, 0.425, 0.4239, 0.4228, 0.4215, 0.4208, 0.417, 0.4132, 0.4094, 0.4057, 0.4019, 0.3981, 0.3943, 0.3906, 0.3868, 0.383, 0.3792, 0.3755, 0.3717, 0.3679, 0.3641, 0.3603, 0.3565, 0.3527, 0.349, 0.3483, 0.3477, 0.3471, 0.3464, 0.3458, 0.3452, 0.3414, 0.3377, 0.3339, 0.3301, 0.3263, 0.3226, 0.3188, 0.315, 0.3112, 0.3075, 0.3037, 0.2999, 0.2961, 0.2924, 0.2886, 0.2848, 0.281, 0.2773, 0.2749, 0.2745, 0.2745, 0.2741, 0.2737, 0.2736, 0.2732, 0.2728, 0.272, 0.2708, 0.2698, 0.2684, 0.2677, 0.2639, 0.2602, 0.2564, 0.2526, 0.2489, 0.2451, 0.2413, 0.2375, 0.2338, 0.23, 0.2262, 0.2224, 0.2187, 0.2149, 0.2111, 0.2073, 0.2036, 0.1997, 0.1959, 0.1952, 0.1947, 0.194, 0.1933, 0.1928, 0.1922, 0.1884, 0.1846, 0.1808, 0.1771, 0.1733, 0.1695, 0.1657, 0.162, 0.1582, 0.1544, 0.1507, 0.1469, 0.1431, 0.1393, 0.1356, 0.1318, 0.128, 0.1242, 0.1219, 0.1214, 0.1215, 0.1212, 0.1207, 0.1205, 0.12, 0.1197, 0.1189, 0.1177, 0.1167, 0.1153, 0.1145, 0.1107, 0.107, 0.1032, 0.0994, 0.0956, 0.0919, 0.0881, 0.0843, 0.0805, 0.0768, 0.073, 0.0692, 0.0654, 0.0617, 0.0579, 0.0541, 0.0503, 0.0466, 0.0428, 0.0422, 0.0416, 0.041, 0.0403, 0.0397, 0.039, 0.0353, 0.0316, 0.0278, 0.024, 0.0203, 0.0165, 0.0127, 0.0096, 0.0081, 0.0081, 0.0091, 0.0121, 0.0159, 0.0197, 0.0222, 0.0184, 0.0147, 0.0109, 0.0086, 0.0081, 0.0081, 0.0075, 0.007, 0.0063, 0.0051, 0.0043, 0.0036, 0.0024, 0.0014, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.001, 0.0017, 0.0024, 0.0033, 0.0026, 0.0026, 0.0026, 0.0026, 0.0028, 0.0028, 0.0028, 0.0028, 0.003, 0.003, 0.0032, 0.0037, 0.0041, 0.0047, 0.0052, 0.0059, 0.0095, 0.0132, 0.0168, 0.0204, 0.0192, 0.0157, 0.0121, 0.0085, 0.005, 0.0042, 0.0035, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
}
SEARVEER = {
    'y': (-7.5, 7.5), 'loops': [351, 64],
    'V': [(67.5, -77), (68.067, -77), (68.633, -77), (69.2, -77), (69.767, -77), (70.333, -77), (70.9, -77), (71.467, -77), (72.033, -77), (72.6, -77), (73.167, -77), (73.733, -77), (74.3, -77), (74.867, -77), (75.433, -77), (76, -77), (76, -76.4), (76, -75.8), (76, -75.2), (76, -74.6), (76, -74), (76, -73.4), (76, -72.8), (76, -72.2), (76, -71.6), (76, -71), (76, -70.4), (76, -69.8), (76, -69.2), (76, -68.6), (76, -68), (75.433, -68), (74.867, -68), (74.3, -68), (73.733, -68), (73.167, -68), (72.6, -68), (72.6, -67.4), (72.6, -66.8), (72.6, -66.2), (72.6, -65.6), (72.6, -65), (72.6, -64.4), (72.6, -63.8), (72.6, -63.2), (72.6, -62.6), (72.6, -62), (72.6, -61.4), (72.6, -60.8), (72.6, -60.2), (72.6, -59.6), (72.6, -59), (72.601, -58.4), (72.601, -57.8), (72.601, -57.2), (72.601, -56.6), (72.601, -56), (72.601, -55.4), (72.601, -54.8), (72.601, -54.2), (72.601, -53.6), (72.601, -53), (72.572, -52.537), (72.479, -52.042), (72.322, -51.564), (72.104, -51.11), (71.828, -50.688), (71.5, -50.307), (71.125, -49.971), (70.709, -49.687), (70.188, -49.429), (69.785, -49.293), (69.293, -49.189), (68.712, -49.151), (68.288, -49.179), (67.793, -49.272), (67.315, -49.429), (66.861, -49.647), (66.377, -49.97), (66.058, -50.251), (65.722, -50.626), (65.399, -51.109), (65.181, -51.563), (65.024, -52.041), (64.93, -52.536), (64.901, -53), (64.901, -53.585), (64.901, -54.17), (64.901, -54.756), (64.901, -55.341), (64.901, -55.927), (64.901, -56.512), (64.901, -57.098), (64.901, -57.683), (64.901, -58.268), (64.901, -58.854), (64.901, -59.439), (64.9, -60.025), (64.9, -60.61), (64.9, -61.196), (64.9, -61.781), (64.9, -62.366), (64.9, -62.952), (64.9, -63.537), (64.9, -64.123), (64.9, -64.708), (64.9, -65.294), (64.9, -65.879), (64.9, -66.464), (64.9, -67.05), (64.9, -67.635), (64.9, -68.221), (64.9, -68.806), (64.899, -69.392), (64.899, -69.977), (64.874, -70.368), (64.801, -70.734), (64.681, -71.086), (64.516, -71.42), (64.309, -71.73), (64.064, -72.01), (63.784, -72.256), (63.474, -72.462), (63.14, -72.627), (62.787, -72.747), (62.422, -72.819), (62.05, -72.844), (61.679, -72.819), (61.314, -72.747), (60.961, -72.627), (60.627, -72.462), (60.318, -72.255), (60.038, -72.01), (59.792, -71.73), (59.585, -71.42), (59.421, -71.086), (59.301, -70.734), (59.228, -70.368), (59.203, -69.977), (59.203, -69.379), (59.203, -68.78), (59.203, -68.181), (59.203, -67.583), (59.203, -66.984), (59.202, -66.385), (59.202, -65.786), (59.202, -65.188), (59.202, -64.589), (59.202, -63.99), (59.202, -63.392), (59.202, -62.793), (59.202, -62.194), (59.202, -61.596), (59.202, -60.997), (59.202, -60.398), (59.202, -59.8), (59.202, -59.201), (59.202, -58.602), (59.201, -58.003), (59.201, -57.405), (59.201, -56.806), (59.201, -56.207), (59.201, -55.609), (59.201, -55.01), (59.201, -54.411), (59.201, -53.813), (59.201, -53.214), (59.201, -52.615), (59.201, -52.017), (59.201, -51.418), (59.201, -50.819), (59.201, -50.22), (59.2, -49.622), (59.2, -49.023), (59.2, -48.424), (59.2, -47.826), (59.2, -47.227), (59.2, -46.628), (59.2, -46.03), (59.154, -45.8), (59.024, -45.605), (58.829, -45.475), (58.6, -45.43), (58.37, -45.476), (58.176, -45.606), (58.046, -45.8), (58, -46.03), (58, -46.629), (58, -47.228), (58, -47.827), (58, -48.427), (58, -49.026), (58, -49.625), (58.001, -50.224), (58.001, -50.823), (58.001, -51.423), (58.001, -52.022), (58.001, -52.621), (58.001, -53.22), (58.001, -53.819), (58.001, -54.418), (58.001, -55.018), (58.001, -55.617), (58.001, -56.216), (58.001, -56.815), (58.001, -57.414), (58.001, -58.013), (58.002, -58.613), (58.002, -59.212), (58.002, -59.811), (58.002, -60.41), (58.002, -61.009), (58.002, -61.608), (58.002, -62.208), (58.002, -62.807), (58.002, -63.406), (58.002, -64.005), (58.002, -64.604), (58.002, -65.203), (58.002, -65.803), (58.002, -66.402), (58.003, -67.001), (58.003, -67.6), (58.003, -68.199), (58.003, -68.798), (58.003, -69.398), (58.003, -69.997), (58.034, -70.486), (58.132, -71.006), (58.297, -71.509), (58.526, -71.986), (58.695, -72.239), (58.864, -72.491), (59.217, -72.886), (59.618, -73.231), (60.061, -73.521), (60.538, -73.75), (61.041, -73.916), (61.561, -74.014), (62.09, -74.044), (62.617, -74.004), (63.136, -73.896), (63.635, -73.721), (64.108, -73.482), (64.545, -73.184), (64.94, -72.831), (65.285, -72.43), (65.575, -71.987), (65.805, -71.51), (65.97, -71.007), (66.069, -70.486), (66.099, -69.997), (66.099, -69.411), (66.1, -68.826), (66.1, -68.241), (66.1, -67.655), (66.1, -67.07), (66.1, -66.484), (66.1, -65.899), (66.1, -65.313), (66.1, -64.728), (66.1, -64.143), (66.1, -63.557), (66.1, -62.972), (66.1, -62.386), (66.1, -61.801), (66.1, -61.215), (66.1, -60.63), (66.1, -60.044), (66.101, -59.459), (66.101, -58.874), (66.101, -58.288), (66.101, -57.703), (66.101, -57.117), (66.101, -56.532), (66.101, -55.946), (66.101, -55.361), (66.101, -54.776), (66.101, -54.19), (66.101, -53.605), (66.101, -53.019), (66.125, -52.654), (66.193, -52.314), (66.304, -51.986), (66.457, -51.675), (66.65, -51.387), (66.878, -51.127), (67.139, -50.899), (67.427, -50.706), (67.738, -50.553), (68.066, -50.442), (68.405, -50.374), (68.751, -50.351), (69.097, -50.374), (69.437, -50.442), (69.765, -50.553), (70.075, -50.706), (70.363, -50.899), (70.624, -51.127), (70.852, -51.388), (71.045, -51.676), (71.198, -51.987), (71.309, -52.315), (71.377, -52.654), (71.401, -53.02), (71.401, -53.619), (71.401, -54.218), (71.401, -54.817), (71.401, -55.417), (71.401, -56.016), (71.401, -56.615), (71.401, -57.214), (71.401, -57.813), (71.401, -58.413), (71.4, -59.012), (71.4, -59.611), (71.4, -60.21), (71.4, -60.81), (71.4, -61.409), (71.4, -62.008), (71.4, -62.607), (71.4, -63.206), (71.4, -63.806), (71.4, -64.405), (71.4, -65.004), (71.4, -65.603), (71.4, -66.202), (71.4, -66.802), (71.4, -67.401), (71.4, -68), (70.843, -68), (70.286, -68), (69.729, -68), (69.171, -68), (68.614, -68), (68.057, -68), (67.5, -68), (67.5, -68.6), (67.5, -69.2), (67.5, -69.8), (67.5, -70.4), (67.5, -71), (67.5, -71.6), (67.5, -72.2), (67.5, -72.8), (67.5, -73.4), (67.5, -74), (67.5, -74.6), (67.5, -75.2), (67.5, -75.8), (67.5, -76.4), (73.877, -72.185), (73.897, -72.395), (73.897, -72.605), (73.877, -72.815), (73.836, -73.022), (73.774, -73.224), (73.694, -73.419), (73.594, -73.605), (73.477, -73.781), (73.343, -73.944), (73.194, -74.093), (73.031, -74.227), (72.855, -74.344), (72.669, -74.444), (72.474, -74.524), (72.272, -74.586), (72.065, -74.627), (71.855, -74.647), (71.645, -74.647), (71.435, -74.627), (71.228, -74.586), (71.026, -74.524), (70.831, -74.444), (70.645, -74.344), (70.469, -74.227), (70.306, -74.093), (70.157, -73.944), (70.023, -73.781), (69.906, -73.605), (69.806, -73.419), (69.726, -73.224), (69.664, -73.022), (69.623, -72.815), (69.603, -72.605), (69.603, -72.395), (69.623, -72.185), (69.664, -71.978), (69.726, -71.776), (69.806, -71.581), (69.906, -71.395), (70.023, -71.219), (70.157, -71.056), (70.306, -70.907), (70.469, -70.773), (70.645, -70.656), (70.831, -70.556), (71.026, -70.476), (71.228, -70.414), (71.435, -70.373), (71.645, -70.353), (71.855, -70.353), (72.065, -70.373), (72.272, -70.414), (72.474, -70.476), (72.669, -70.556), (72.855, -70.656), (73.031, -70.773), (73.194, -70.907), (73.343, -71.056), (73.477, -71.219), (73.594, -71.395), (73.694, -71.581), (73.774, -71.776), (73.836, -71.978)],
    'T': [(335, 336, 337), (329, 401, 36), (33, 408, 27), (321, 322, 43), (315, 316, 49), (309, 310, 55), (305, 306, 59), (103, 263, 102), (104, 262, 103), (109, 257, 108), (110, 256, 109), (111, 255, 110), (112, 254, 111), (117, 248, 116), (246, 119, 245), (120, 245, 119), (243, 244, 121), (242, 243, 122), (128, 237, 127), (237, 128, 236), (236, 129, 235), (234, 235, 130), (231, 232, 133), (229, 230, 135), (227, 228, 137), (225, 226, 138), (222, 223, 141), (219, 220, 144), (217, 218, 146), (213, 214, 150), (209, 210, 154), (206, 207, 157), (200, 201, 163), (198, 199, 165), (192, 193, 171), (190, 174, 189), (185, 186, 184), (183, 184, 181), (181, 182, 183), (179, 180, 178), (177, 178, 186), (175, 176, 188), (172, 173, 191), (169, 170, 194), (166, 167, 197), (163, 164, 200), (160, 161, 203), (157, 158, 206), (155, 156, 208), (153, 154, 210), (150, 151, 213), (147, 148, 216), (144, 145, 219), (141, 142, 222), (138, 139, 225), (99, 267, 98), (98, 268, 97), (97, 269, 96), (271, 95, 270), (272, 94, 271), (93, 273, 92), (92, 274, 91), (276, 90, 275), (277, 89, 276), (278, 88, 277), (87, 279, 86), (86, 280, 85), (84, 85, 280), (283, 82, 282), (80, 81, 285), (78, 79, 287), (76, 77, 289), (74, 75, 291), (72, 73, 292), (70, 71, 294), (68, 69, 297), (66, 67, 299), (64, 65, 301), (62, 63, 303), (60, 61, 304), (48, 49, 316), (29, 30, 31), (14, 15, 16), (380, 346, 379), (381, 346, 380), (350, 0, 1), (335, 337, 334), (402, 36, 401), (320, 321, 44), (314, 315, 50), (308, 309, 56), (304, 305, 60), (263, 103, 262), (105, 261, 104), (257, 109, 256), (254, 112, 253), (249, 116, 248), (119, 246, 118), (245, 120, 244), (238, 127, 237), (129, 236, 128), (233, 132, 232), (228, 229, 136), (224, 225, 139), (221, 222, 142), (215, 216, 148), (212, 213, 151), (210, 211, 153), (207, 208, 156), (201, 202, 162), (193, 194, 170), (187, 177, 186), (181, 184, 178), (181, 178, 180), (174, 175, 189), (171, 172, 192), (168, 169, 195), (165, 166, 198), (162, 163, 201), (159, 160, 204), (156, 157, 207), (152, 153, 211), (149, 150, 214), (146, 147, 217), (143, 144, 220), (140, 141, 223), (269, 97, 268), (273, 93, 272), (91, 275, 90), (279, 87, 278), (280, 86, 279), (284, 81, 283), (77, 78, 288), (292, 73, 291), (69, 70, 295), (65, 66, 300), (61, 62, 304), (49, 50, 315), (29, 31, 32), (14, 16, 13), (347, 379, 346), (346, 381, 345), (350, 1, 2), (338, 334, 337), (319, 320, 45), (313, 314, 51), (307, 308, 57), (262, 104, 261), (261, 105, 260), (113, 253, 112), (116, 249, 115), (248, 117, 247), (127, 238, 126), (231, 134, 230), (223, 224, 140), (211, 212, 152), (208, 209, 155), (202, 203, 161), (194, 195, 169), (188, 176, 187), (178, 184, 186), (170, 171, 193), (158, 159, 205), (151, 152, 212), (145, 146, 218), (96, 270, 95), (274, 92, 273), (90, 276, 89), (88, 278, 87), (79, 80, 286), (71, 72, 294), (63, 64, 302), (50, 51, 314), (29, 32, 28), (17, 13, 16), (379, 347, 378), (382, 345, 381), (349, 350, 2), (339, 333, 338), (318, 319, 46), (312, 313, 52), (306, 307, 58), (106, 260, 105), (114, 252, 113), (250, 115, 249), (226, 227, 138), (214, 215, 149), (203, 204, 160), (195, 196, 168), (189, 175, 188), (176, 177, 187), (167, 168, 196), (161, 162, 202), (142, 143, 221), (95, 271, 94), (89, 277, 88), (59, 60, 305), (51, 52, 313), (33, 28, 32), (13, 17, 12), (2, 3, 349), (383, 345, 382), (393, 339, 392), (317, 318, 47), (107, 259, 106), (220, 221, 143), (216, 217, 147), (196, 197, 167), (174, 190, 173), (191, 173, 190), (148, 149, 215), (275, 91, 274), (58, 59, 306), (52, 53, 312), (28, 33, 27), (18, 19, 360), (378, 347, 377), (345, 383, 344), (392, 340, 391), (316, 317, 48), (259, 107, 258), (197, 198, 166), (191, 192, 172), (94, 272, 93), (57, 58, 307), (53, 54, 311), (27, 409, 26), (19, 20, 358), (348, 377, 347), (384, 344, 383), (341, 390, 340), (311, 312, 53), (108, 258, 107), (199, 200, 164), (164, 165, 199), (270, 96, 269), (56, 57, 308), (54, 55, 310), (410, 26, 409), (20, 21, 356), (377, 348, 376), (344, 384, 343), (389, 341, 388), (258, 108, 257), (204, 205, 159), (154, 155, 209), (268, 98, 267), (55, 56, 309), (409, 27, 408), (21, 22, 354), (349, 3, 348), (385, 343, 384), (388, 342, 387), (256, 110, 255), (205, 206, 158), (281, 84, 280), (47, 48, 317), (413, 25, 412), (22, 23, 353), (3, 376, 348), (386, 343, 385), (342, 388, 341), (218, 219, 145), (46, 47, 318), (412, 25, 411), (23, 24, 351), (376, 3, 375), (343, 386, 342), (387, 342, 386), (139, 140, 224), (45, 46, 319), (24, 25, 413), (4, 375, 3), (390, 341, 389), (137, 138, 227), (44, 45, 320), (375, 4, 374), (391, 340, 390), (136, 137, 228), (43, 44, 321), (5, 374, 4), (340, 392, 339), (135, 136, 229), (42, 43, 322), (374, 5, 373), (334, 338, 333), (134, 135, 230), (41, 42, 323), (373, 5, 372), (393, 333, 339), (134, 231, 133), (40, 41, 324), (6, 372, 5), (394, 333, 393), (132, 133, 232), (372, 6, 371), (333, 394, 332), (132, 233, 131), (371, 6, 370), (395, 332, 394), (234, 131, 233), (7, 370, 6), (332, 395, 331), (130, 131, 234), (370, 7, 369), (396, 331, 395), (129, 130, 235), (369, 7, 368), (397, 331, 396), (239, 126, 238), (8, 368, 7), (331, 397, 330), (126, 239, 125), (368, 8, 367), (398, 330, 397), (240, 125, 239), (9, 367, 8), (399, 330, 398), (125, 240, 124), (367, 9, 366), (330, 399, 329), (241, 124, 240), (366, 9, 365), (400, 329, 399), (124, 241, 123), (10, 365, 9), (401, 329, 400), (242, 123, 241), (365, 10, 364), (403, 36, 402), (122, 123, 242), (364, 10, 363), (404, 36, 403), (121, 122, 243), (11, 363, 10), (36, 404, 35), (120, 121, 244), (363, 11, 362), (405, 35, 404), (247, 118, 246), (12, 362, 11), (328, 329, 36), (118, 247, 117), (362, 12, 361), (406, 35, 405), (115, 250, 114), (360, 361, 18), (327, 328, 37), (251, 114, 250), (12, 18, 361), (326, 327, 38), (252, 114, 251), (359, 360, 19), (35, 406, 34), (253, 113, 252), (18, 12, 17), (325, 326, 39), (255, 111, 254), (358, 359, 19), (407, 34, 406), (260, 106, 259), (357, 358, 20), (34, 407, 33), (264, 102, 263), (356, 357, 20), (408, 33, 407), (102, 264, 101), (355, 356, 21), (324, 325, 40), (265, 101, 264), (354, 355, 21), (323, 324, 41), (101, 265, 100), (353, 354, 22), (266, 100, 265), (352, 353, 23), (100, 266, 99), (351, 352, 23), (267, 99, 266), (414, 351, 24), (84, 281, 83), (413, 414, 24), (282, 83, 281), (26, 411, 25), (83, 282, 82), (411, 26, 410), (82, 283, 81), (36, 37, 328), (284, 285, 81), (37, 38, 327), (285, 286, 80), (38, 39, 326), (286, 287, 79), (39, 40, 325), (287, 288, 78), (322, 323, 42), (288, 289, 77), (310, 311, 54), (76, 289, 290), (303, 304, 62), (76, 290, 75), (302, 303, 63), (291, 75, 290), (301, 302, 64), (74, 291, 73), (300, 301, 65), (293, 72, 292), (299, 300, 66), (293, 294, 72), (298, 299, 67), (294, 295, 70), (68, 298, 67), (295, 296, 69), (297, 298, 68), (296, 297, 69)],
    'c0': (72.025, -67.6187), 'ds': 0.25037,
    'phi': [1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5484, 1.5274, 1.5611, 1.6125, 1.6753, 1.7708, 1.8651, 1.9255, 1.994, 2.0708, 2.1071, 2.1525, 2.2325, 2.3081, 2.3827, 2.5077, 2.6112, 2.6962, 2.772, 2.8505, 2.8981, 2.9332, 2.9995, 3.0715, 3.1466, 3.2639, 3.3792, 3.4669, 3.5364, 3.6173, 3.6858, 3.7463, 3.8178, 3.889, 3.9596, 4.0357, 4.106, 4.1911, 4.2662, 4.35, 4.4465, 4.523, 4.6048, 4.6633, 4.6962, 4.7104, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.704, 4.6871, 4.6763, 4.6628, 4.6716, 4.6871, 4.6991, 4.7114, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7513, 4.769, 4.7458, 4.7059, 4.6333, 4.5264, 4.4345, 4.3485, 4.2754, 4.2032, 4.1494, 4.1217, 4.0784, 4.0063, 3.9314, 3.8307, 3.7166, 3.617, 3.5425, 3.4762, 3.4091, 3.3502, 3.3353, 3.2716, 3.2067, 3.1367, 3.0366, 2.9192, 2.831, 2.7464, 2.6704, 2.6105, 2.5611, 2.4897, 2.4472, 2.3864, 2.3343, 2.2658, 2.1475, 2.0722, 1.9874, 1.8957, 1.8374, 1.7477, 1.6647, 1.6081, 1.5751, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5725, 1.5715, 1.5684, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5669, 1.567, 1.5707, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5677, 1.5708, 1.5731, 1.5716, 1.5708, 1.5692, 1.5668, 1.5702, 1.5738, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5677, 1.5708, 1.5725, 1.5747, 1.577, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5709, 1.573, 1.5708, 1.5777, 1.5912, 1.5939, 1.6002, 1.5861],
    'k': [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 3, 5, 8, 10, 12, 15, 17, 20, 22, 24, 27, 29, 32, 34, 36, 39, 41, 44, 46, 48, 51, 53, 56, 58, 59, 61, 63, 65, 66, 68, 70, 71, 73, 75, 77, 79, 80, 82, 83, 85, 87, 88, 90, 92, 94, 95, 97, 99, 101, 103, 106, 108, 110, 113, 115, 117, 120, 122, 124, 127, 129, 131, 134, 136, 138, 141, 143, 145, 148, 150, 152, 155, 157, 159, 162, 164, 166, 168, 170, 172, 174, 175, 177, 179, 181, 183, 185, 186, 188, 190, 192, 194, 196, 197, 199, 201, 203, 204, 206, 208, 210, 212, 215, 217, 219, 222, 224, 227, 229, 231, 234, 236, 239, 241, 243, 246, 248, 251, 253, 255, 258, 260, 263, 265, 267, 270, 272, 274, 277, 279, 282, 284, 286, 289, 291, 294, 296, 298, 301, 303, 305, 306, 307, 307, 307, 307, 307, 307, 306, 303, 301, 298, 296, 294, 291, 289, 286, 284, 282, 279, 277, 274, 272, 270, 267, 265, 262, 260, 258, 255, 253, 251, 248, 246, 243, 241, 239, 236, 234, 231, 229, 227, 224, 222, 219, 217, 215, 212, 210, 208, 206, 205, 203, 202, 201, 199, 197, 195, 193, 192, 190, 188, 186, 184, 183, 181, 179, 177, 175, 174, 172, 170, 168, 167, 164, 162, 159, 157, 155, 152, 150, 148, 145, 143, 141, 138, 136, 134, 131, 129, 127, 124, 122, 120, 117, 115, 113, 110, 108, 106, 103, 101, 99, 97, 95, 94, 92, 90, 88, 87, 85, 84, 82, 80, 78, 77, 75, 73, 72, 70, 68, 66, 65, 63, 61, 60, 58, 55, 53, 51, 48, 46, 43, 41, 39, 36, 34, 31, 29, 27, 24, 22, 20, 17, 15, 12, 10, 8, 5, 3, 0, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1],
    'a': [0.294, -0.144, 0.287, -0.112, 0.261, -0.107, 0.341, 0.005, 0.3, -0.016, -9.381, -9.381, -9.381, -9.381, -9.381, -9.381, -8.781, -8.181, -7.581, -6.981, -6.381, -5.781, -5.181, -4.581, -3.981, -3.381, -2.781, -2.181, -1.581, -0.981, -0.381, -0.381, -0.381, -0.381, -0.381, -0.381, -0.381, 0.219, 0.068, 0.167, 0.016, 0.115, 0.214, 0.063, 0.162, 0.011, 0.11, 0.21, 0.059, 0.158, 0.007, 0.106, 0.205, 0.054, 0.153, 0.002, 0.101, 0.201, 0.049, 0.149, 0.022, 0.074, 0.253, 0.147, 0.073, 0.007, 0.232, 0.141, 0.028, 0.222, 0.209, 0.056, -0.003, -0.01, 0.097, -0.019, 0.193, 0.105, 0.104, 0.234, 0.145, 0.13, 0.035, 0.229, 0.134, 0.041, 0.115, 0.2, 0.034, 0.119, 0.204, 0.038, 0.123, 0.207, 0.042, 0.126, 0.211, 0.045, 0.13, 0.215, 0.049, 0.134, 0.218, 0.058, 0.16, 0.247, 0.058, 0.142, 0.227, 0.061, 0.146, 0.23, 0.065, 0.127, 0.214, 0.175, 0.171, 0.14, 0.086, 0.225, 0.165, 0.145, 0.152, 0.109, 0.055, 0.185, 0.133, 0.109, 0.11, 0.08, 0.015, 0.179, 0.11, 0.053, 0.043, 0.217, 0.181, 0.156, 0.1, 0.2, 0.048, 0.146, 0.244, 0.091, 0.189, 0.037, 0.135, 0.232, 0.08, 0.178, 0.026, 0.124, 0.224, 0.069, 0.167, 0.015, 0.113, 0.211, 0.058, 0.156, 0.004, 0.102, 0.199, 0.047, 0.145, 0.244, 0.089, 0.188, 0.036, 0.134, 0.232, 0.08, 0.175, 0.025, 0.123, 0.221, 0.067, 0.162, 0.251, 0.228, 0.182, 0.315, 0.364, 0.322, 0.194, 0.002, 0.032, 0.17, 0.069, 0.219, 0.121, 0.022, 0.177, 0.076, 0.228, 0.129, 0.031, 0.183, 0.086, 0.235, 0.138, 0.04, 0.191, 0.093, 0.245, 0.147, 0.048, 0.2, 0.102, 0.003, 0.155, 0.057, 0.206, 0.11, 0.012, 0.164, 0.065, 0.218, 0.119, 0.02, 0.172, 0.074, 0.226, 0.128, 0.029, 0.181, 0.085, 0.151, 0.226, -0.019, 0.056, 0.046, 0.062, 0.107, 0.143, 0.189, 0.242, 0.013, 0.101, 0.172, 0.222, 0.239, 0, 0.055, 0.148, 0.221, 0.262, 0, 0.048, 0.113, 0.198, 0, 0.193, 0.084, 0.25, 0.165, 0.081, 0.246, 0.162, 0.076, 0.217, 0.136, 0.068, 0.238, 0.153, 0.069, 0.234, 0.15, 0.065, 0.231, 0.146, 0.061, 0.227, 0.142, 0.058, 0.223, 0.139, 0.054, 0.22, 0.135, 0.041, 0.123, 0.185, 0.032, 0.094, 0.158, 0.228, 0.091, 0.169, 0.033, 0.097, 0.126, 0.161, 0.022, 0.117, 0.197, 0.055, 0.093, 0.123, 0.184, 0.061, 0.149, 0.225, 0.071, 0.104, 0.215, 0.131, 0.032, 0.184, 0.086, 0.238, 0.139, 0.041, 0.193, 0.094, 0.246, 0.148, 0.049, 0.201, 0.103, 0.004, 0.156, 0.058, 0.21, 0.111, 0.013, 0.165, 0.066, 0.218, -0.381, -0.381, -0.381, -0.381, -0.381, 0.009, 0.009, 0.009, 0.109, 0.208, 0.124, -0.001, 0.127, 0.264, -0.044, 0.055, 0.168, -0.062, -0.094, 0.362, 0.233, -0.088, -4.566, -4.776, -4.987, -5.197, -5.404, -5.606, -5.8, -5.987, -6.162, -6.325, -6.474, -6.608, -6.725, -6.825, -6.906, -6.967, -7.008, -7.029, -7.029, 0.49, -0.203, -0.158, -0.133, -0.129, -0.146, -0.184, 0.412, 0.321, 0.211, 0.085, -0.058, 0.382, 0.203, 0.014, -0.183, 0.243, 0.033, -0.178, 0.271, -3.776, -3.6, -3.437, -3.288, -3.154, -3.037, -2.938, -2.857, -2.796, -2.755, -2.734, -2.734, -2.755, -2.796, -2.857, -2.938, -3.037, -3.154, -3.288, -3.437, -3.6, -3.776, -3.962, -4.157, -4.359],
    'n': [5.398, 5.758, 6.146, 6.549, 6.97, 7.401, 7.846, 8.302, 8.765, 9.236, -1.142, -1.708, -2.275, -2.842, -3.408, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.408, -2.842, -2.275, -1.708, -1.142, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.57, -0.56, -0.568, -0.589, -0.607, -0.618, -0.608, -0.593, -0.577, -0.586, -0.606, -0.62, -0.613, -0.591, -0.581, -0.586, -0.605, -0.621, -0.629, -0.629, -0.628, -0.622, -0.617, -0.62, -0.628, -0.628, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.625, -0.625, -0.625, -0.625, -0.625, -0.625, -0.624, -0.611, -0.586, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.581, -0.607, -0.62, -0.615, -0.598, -0.581, -0.585, -0.607, -0.627, -0.617, -0.596, -0.58, -0.582, -0.601, -0.623, -0.618, -0.598, -0.58, -0.572, -0.579, -0.599, -0.612, -0.612, -0.602, -0.588, -0.578, -0.579, -0.579, -0.579, -0.579, -0.579, -0.579, -0.579, -0.578, -0.579, -0.578, -0.578, -0.578, -0.578, -0.577, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.575, -0.575, -0.575, -0.575, -0.575, -0.574, -0.574, -0.574, -0.574, -0.574, -0.573, -0.574, -0.576, -0.576, -0.576, -0.576, -0.577, -0.589, -0.55, -0.423, -0.23, -0.002, 0.229, 0.425, 0.558, 0.611, 0.623, 0.624, 0.624, 0.624, 0.624, 0.626, 0.627, 0.626, 0.626, 0.626, 0.626, 0.626, 0.625, 0.625, 0.625, 0.625, 0.625, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.623, 0.622, 0.622, 0.622, 0.622, 0.621, 0.622, 0.621, 0.621, 0.621, 0.621, 0.621, 0.621, 0.621, 0.622, 0.613, 0.598, 0.587, 0.588, 0.579, 0.601, 0.622, 0.628, 0.62, 0.597, 0.579, 0.578, 0.599, 0.619, 0.618, 0.6, 0.579, 0.574, 0.592, 0.615, 0.616, 0.599, 0.584, 0.58, 0.592, 0.617, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.614, 0.589, 0.576, 0.575, 0.575, 0.575, 0.575, 0.575, 0.575, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.572, 0.573, 0.58, 0.583, 0.578, 0.573, 0.572, 0.571, 0.578, 0.594, 0.609, 0.619, 0.604, 0.588, 0.579, 0.594, 0.612, 0.622, 0.607, 0.591, 0.581, 0.591, 0.609, 0.629, 0.639, 0.629, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 1.182, 1.739, 2.296, 2.854, 3.139, 2.582, 2.025, 2.025, 2.025, 1.998, 2.001, 2.073, 2.218, 2.428, 2.692, 2.998, 3.33, 3.688, 4.077, 4.496, 4.935, -1.852, -1.872, -1.872, -1.852, -1.811, -1.749, -1.669, -1.569, -1.452, -1.318, -1.169, -1.006, -0.83, -0.644, -0.449, -0.247, -0.04, 0.17, 0.38, 7.019, 6.818, 6.611, 6.402, 6.191, 5.981, 5.773, 5.573, 5.383, 5.202, 5.033, 4.878, 4.74, 4.628, 4.534, 4.458, 4.42, 4.403, 4.406, 4.447, 2.119, 2.002, 1.868, 1.719, 1.556, 1.38, 1.194, 0.999, 0.797, 0.59, 0.38, 0.17, -0.04, -0.247, -0.449, -0.644, -0.83, -1.006, -1.169, -1.318, -1.452, -1.569, -1.669, -1.749, -1.811],
}
# sear-hoek (graden) -> buiging van de searveer (graden aan de tip), uit de CAD-doorsnede: de veer raakt de sear net
SEARVEER_TABEL = [[0.0, -0.02], [0.5, -0.49], [1.0, -0.95], [1.5, -1.43], [2.0, -1.91], [2.5, -2.41], [3.0, -2.91], [3.5, -3.42], [4.0, -3.94], [4.5, -4.46], [5.0, -5.0], [5.5, -5.54], [6.0, -6.09], [6.5, -6.66], [7.0, -7.23], [7.5, -7.82], [8.0, -8.42], [8.5, -9.04], [9.0, -9.67], [9.5, -10.32], [10.0, -10.99], [10.5, -11.67], [11.0, -12.38], [11.5, -13.11], [12.0, -13.86], [12.5, -14.64], [13.0, -15.44], [13.5, -16.27], [14.0, -17.14], [14.5, -18.04], [15.0, -18.98], [15.5, -19.96], [16.0, -20.99], [16.5, -22.07], [17.0, -23.21], [17.5, -24.41], [18.0, -25.69], [18.5, -27.06], [19.0, -28.53], [19.5, -30.12], [20.0, -31.84], [20.5, -33.75], [21.0, -35.87]]

VEREN = [
    dict(naam='klauwveer_zigzag_geprint', data=KLAUWVEER, rgb=(51, 166, 77), waarde=lambda s: s['stoter'], punten=_klauwveer_punten,
         tekst=lambda s: 'stoter %+.2f mm' % s['stoter']),
    dict(naam='sear_leaf_spring_printed', data=SEARVEER, rgb=(150, 150, 155), waarde=lambda s: s['sear'], punten=_searveer_punten,
         tekst=lambda s: 'sear %.2f graden' % s['sear']),
]
