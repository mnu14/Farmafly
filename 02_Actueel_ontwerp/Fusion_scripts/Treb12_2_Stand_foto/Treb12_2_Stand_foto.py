# -*- coding: utf-8 -*-
"""
GIP Farmafly - armslot trebuchet versie 12  |  Fusion 360 script: STAND VOOR EEN FOTO

Zet het armslot in een stand die je kiest (vergrendeld, dode punt, haak open, gelost, ...) en LAAT HET ZO STAAN,
zodat je zelf het beeld kan draaien en een foto kan maken (figuur 1 en 7 van het GIP-document).
  - De veren blijven zichtbaar en bewegen mee: de haakveer (zigzag) rekt uit met de haak, de searveer buigt
    mee met de sear. Het script tekent ze als echte onderdelen 'FOTO_...' en verbergt zolang de stijve CAD-veer.
    De pawlveren en de veer van de touwlossing blijven de gewone CAD-veren (ze staan in rust op deze foto's).
  - De trekdraad wordt strak of doorhangend getekend.
  - Het script blijft van de doorzichtigheid af: het frame zet je zelf doorzichtig
    (rechtsklik op frame -> Opacity Control), of open de STEP ..._Assemblage_transparant.
  - Kies stand 0 om alles terug te zetten (FOTO-onderdelen weg, CAD-veren terug, alles vergrendeld).

Vereist: eerst Treb12_1_Joints gerund op Trebuchet_Armslot_v12_Assemblage (gewone of transparante versie).
Het verandert niets aan de vorm van je onderdelen.
"""
import adsk.core, adsk.fusion, traceback, math, time, os, bisect

# ---------------- instellingen ----------------
MODE = 'stand'
VEREN_MODE = 'buigen'   # 'buigen'    = de veren buigen en rekken mee met de stand (aanrader)
                        # 'vast'      = de CAD-veren blijven zichtbaar maar bewegen niet mee
                        # 'verbergen' = de veren die niet mee kunnen bewegen worden verborgen (zoals vroeger)
DRADEN = True           # trekdraden strak of doorhangend tekenen (de stijve CAD-draden worden dan verborgen)
DRAAD_R = 0.4           # halve dikte van de getekende trekdraad in mm (alleen bij een stand voor een foto)
VERBERG_JOINTS = True   # joint-symbolen verbergen: properder op een foto
GHOST = ()              # onderdelen die het script zelf half doorzichtig zet tijdens de video, bv. ('frame', 'fork_R', 'rope_housing')
                        # leeg = het script blijft van de doorzichtigheid af (je zet de behuizing zelf doorzichtig)
GHOST_OPACITY = 0.3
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
# (armhoogte z [mm], pawlhoek [graden]) tijdens het zakken
ENTRY = [[0.0, 0.0], [0.5, 0.0], [1.0, 73.75], [1.5, 74.25], [2.0, 74.5], [2.5, 74.75], [3.0, 75.0], [3.5, 75.0], [4.0, 75.0], [4.5, 74.75], [5.0, 74.5], [5.5, 74.25], [6.0, 73.75], [6.5, 73.25], [7.0, 72.75], [7.5, 72.0], [8.0, 71.5], [8.5, 70.75], [9.0, 70.0], [9.5, 69.25], [10.0, 68.25], [10.5, 67.5], [11.0, 66.5], [11.5, 65.5], [12.0, 64.5], [12.5, 63.25], [13.0, 62.25], [13.5, 61.0], [14.0, 59.5], [14.5, 58.25], [15.0, 56.75], [15.5, 55.25], [16.0, 53.75], [16.5, 52.0], [17.0, 50.5], [17.5, 48.75], [18.0, 47.0], [18.5, 45.0], [19.0, 43.25], [19.5, 41.25], [20.0, 39.5], [20.5, 37.5], [21.0, 35.5], [21.5, 33.5], [22.0, 31.5], [22.5, 29.5], [23.0, 27.5], [23.5, 25.5], [24.0, 23.5], [24.5, 21.5], [25.0, 19.5], [25.5, 17.75], [26.0, 15.75], [26.5, 13.75], [27.0, 11.75], [27.5, 9.5], [28.0, 7.5], [28.5, 5.5], [29.0, 3.25], [29.5, 1.0], [30.0, 0.0], [30.5, 0.0], [31.0, 0.0], [31.5, 0.0], [32.0, 0.0], [32.5, 0.0], [33.0, 0.0], [33.5, 0.0], [34.0, 0.0], [34.5, 0.0], [35.0, 0.0], [35.5, 0.0], [36.0, 0.0], [36.5, 0.0], [37.0, 0.0], [37.5, 0.0], [38.0, 0.0], [38.5, 0.0], [39.0, 0.0], [39.5, 0.0], [40.0, 0.0], [40.5, 0.0], [41.0, 0.0], [41.5, 0.0], [42.0, 0.0], [42.5, 0.0], [43.0, 0.0], [43.5, 0.0], [44.0, 0.0], [44.5, 0.0], [45.0, 0.0], [45.5, 0.0], [46.0, 0.0], [46.5, 0.0], [47.0, 0.0], [47.5, 0.0], [48.0, 0.0], [48.5, 0.0], [49.0, 0.0], [49.5, 0.0], [50.0, 0.0], [50.5, 0.0], [51.0, 0.0], [51.5, 0.0], [52.0, 0.0], [52.5, 0.0], [53.0, 0.0], [53.5, 0.0], [54.0, 0.0], [54.5, 0.0], [55.0, 0.0], [55.5, 0.0], [56.0, 0.0], [56.5, 0.0], [57.0, 0.0], [57.5, 0.0], [58.0, 0.0], [58.5, 0.0], [59.0, 0.0], [59.5, 0.0], [60.0, 0.0], [60.5, 0.0], [61.0, 0.0], [61.5, 0.0], [62.0, 0.0], [62.5, 0.0], [63.0, 0.0], [63.5, 0.0], [64.0, 0.0], [64.5, 0.0], [65.0, 0.0], [65.5, 0.0], [66.0, 0.0], [66.5, 0.0], [67.0, 0.0], [67.5, 0.0], [68.0, 0.0], [68.5, 0.0], [69.0, 0.0], [69.5, 0.0], [70.0, 0.0], [70.5, 0.0], [71.0, 0.0], [71.5, 0.0], [72.0, 0.0], [72.5, 0.0], [73.0, 0.0], [73.5, 0.0], [74.0, 0.0], [74.5, 0.0], [75.0, 0.0], [75.5, 0.0], [76.0, 0.0], [76.5, 0.0], [77.0, 0.0], [77.5, 0.0], [78.0, 0.0], [78.5, 0.0], [79.0, 0.0], [79.5, 0.0], [80.0, 0.0], [80.5, 0.0], [81.0, 0.0], [81.5, 0.0], [82.0, 0.0], [82.5, 0.0], [83.0, 0.0], [83.5, 0.0], [84.0, 0.0], [84.5, 0.0], [85.0, 0.0], [85.5, 0.0], [86.0, 0.0], [86.5, 0.0], [87.0, 0.0], [87.5, 0.0], [88.0, 0.0], [88.5, 0.0], [89.0, 0.0], [89.5, 0.0], [90.0, 0.0]]
# (haakhoek, min. searhoek, max. armhoogte) tijdens het lossen
RELEASE = [[0.0, 0.0, 0.5], [0.5, 5.6, 0.5], [1.0, 6.9, 0.5], [1.5, 7.8, 0.5], [2.0, 8.6, 0.5], [2.5, 9.2, 0.5], [3.0, 9.8, 0.5], [3.5, 10.3, 1.0], [4.0, 10.7, 1.0], [4.5, 11.1, 1.0], [5.0, 11.5, 1.0], [5.5, 11.8, 1.0], [6.0, 12.1, 1.5], [6.5, 12.4, 1.5], [7.0, 12.7, 1.5], [7.5, 12.9, 1.5], [8.0, 13.2, 1.5], [8.5, 13.5, 2.0], [9.0, 13.9, 2.0], [9.5, 14.2, 2.0], [10.0, 14.5, 2.0], [10.5, 14.9, 2.5], [11.0, 15.2, 2.5], [11.5, 15.6, 2.5], [12.0, 15.9, 2.5], [12.5, 16.3, 3.0], [13.0, 16.6, 3.0], [13.5, 16.8, 3.0], [14.0, 17.1, 3.0], [14.5, 17.3, 3.5], [15.0, 17.5, 3.5], [15.5, 17.7, 3.5], [16.0, 17.9, 4.0], [16.5, 18.0, 4.0], [17.0, 18.1, 4.5], [17.5, 18.2, 4.5], [18.0, 18.3, 5.0], [18.5, 18.3, 5.0], [19.0, 18.3, 5.5], [19.5, 18.4, 5.5], [20.0, 18.4, 6.0], [20.5, 18.4, 6.5], [21.0, 18.4, 6.5], [21.5, 18.4, 7.0], [22.0, 18.4, 7.5], [22.5, 18.4, 8.0], [23.0, 18.4, 9.0], [23.5, 18.4, 9.5], [24.0, 18.5, 10.5], [24.5, 18.5, 12.0], [25.0, 18.6, 120.0], [25.5, 18.6, 120.0], [26.0, 18.7, 120.0], [26.5, 18.7, 120.0], [27.0, 18.8, 120.0], [27.5, 18.8, 120.0], [28.0, 18.9, 120.0], [28.5, 18.9, 120.0], [29.0, 18.9, 120.0], [29.5, 18.9, 120.0], [30.0, 18.8, 120.0], [30.5, 18.7, 120.0], [31.0, 18.7, 120.0], [31.5, 18.5, 120.0], [32.0, 18.4, 120.0], [32.5, 18.3, 120.0], [33.0, 18.1, 120.0], [33.5, 17.9, 120.0], [34.0, 17.7, 120.0], [34.5, 17.5, 120.0], [35.0, 17.2, 120.0], [35.5, 16.9, 120.0], [36.0, 16.6, 120.0]]
# (vingerhoek, min. touw-searhoek)
ROPE = [[0.0, 0.0], [0.5, 6.1], [1.0, 7.3], [1.5, 8.2], [2.0, 8.9], [2.5, 9.6], [3.0, 10.2], [3.5, 10.7], [4.0, 11.1], [4.5, 11.6], [5.0, 12.0], [5.5, 12.3], [6.0, 12.7], [6.5, 13.0], [7.0, 13.3], [7.5, 13.6], [8.0, 13.8], [8.5, 14.1], [9.0, 14.4], [9.5, 14.7], [10.0, 15.0], [10.5, 15.4], [11.0, 15.7], [11.5, 16.0], [12.0, 16.2], [12.5, 16.5], [13.0, 16.7], [13.5, 17.0], [14.0, 17.2], [14.5, 17.3], [15.0, 17.5], [15.5, 17.7], [16.0, 17.8], [16.5, 18.0], [17.0, 18.1], [17.5, 18.2], [18.0, 18.3], [18.5, 18.4], [19.0, 18.5], [19.5, 18.5], [20.0, 18.6], [20.5, 18.6], [21.0, 18.6], [21.5, 18.6], [22.0, 18.7], [22.5, 18.7], [23.0, 18.6], [23.5, 18.6], [24.0, 18.6], [24.5, 18.6], [25.0, 18.6], [25.5, 18.6], [26.0, 18.6], [26.5, 18.6], [27.0, 18.6], [27.5, 18.6], [28.0, 18.6], [28.5, 18.6], [29.0, 18.6], [29.5, 18.7], [30.0, 18.7], [30.5, 18.7], [31.0, 18.8], [31.5, 18.8], [32.0, 18.9], [32.5, 18.9], [33.0, 19.0], [33.5, 19.0], [34.0, 19.0], [34.5, 19.0], [35.0, 19.0], [35.5, 19.0], [36.0, 19.0], [36.5, 18.9], [37.0, 18.9], [37.5, 18.8], [38.0, 18.8], [38.5, 18.7], [39.0, 18.6], [39.5, 18.5], [40.0, 18.4], [40.5, 18.3], [41.0, 18.2], [41.5, 18.0], [42.0, 17.9], [42.5, 17.7], [43.0, 17.5], [43.5, 17.4], [44.0, 17.2], [44.5, 17.0], [45.0, 16.8], [45.5, 16.5], [46.0, 16.3], [46.5, 16.1], [47.0, 15.8], [47.5, 15.6], [48.0, 15.3], [48.5, 15.0], [49.0, 14.8], [49.5, 14.5], [50.0, 14.2]]

def nb(tab, x, col, pick):
    """waarde uit de tabel zonder lineair te interpoleren: neem de veilige buur (geen doordringing)"""
    xs = [t[0] for t in tab]
    if x <= xs[0]: return tab[0][col]
    if x >= xs[-1]: return tab[-1][col]
    i = bisect.bisect_right(xs, x) - 1
    return pick(tab[i][col], tab[i + 1][col])

def pawl_at(z):            # pawl blijft weggeklapt tot de rol er echt onder is
    return 0.0 if z > ENTRY[-1][0] or z <= 0.5 else nb(ENTRY, z, 1, max)
def sear_rel(h): return nb(RELEASE, h, 1, max)     # sear minstens zo ver weg als de haak vraagt
def zmax_rel(h): return nb(RELEASE, h, 2, min)     # arm nooit hoger dan wat de haak al vrijgeeft
def rope_sear(a): return nb(ROPE, a, 1, max)

# ---------------- tijdlijn (s) -> standen ----------------
# z: arm omhoog +, pawl: wegklappen +, hook: open +, sear: weg van de haak +, rsear: tab omhoog +,
# finger: open +, safety: eruit +, plunger: de spoel in +
# (met pauzes waarin de camera naar het volgende bewegende onderdeel rijdt)
T = dict(down=(0.0, 2.6), over=(3.4, 3.9), finger=(3.9, 4.3), back=(4.3, 4.7), hold=(4.7, 6.9),
         pin_out=(5.7, 6.3), sol=(6.9, 7.2), open=(7.2, 7.7), fly=(7.7, 8.3), ret=(8.7, 9.3),
         pin_in=(9.6, 10.1), end=(10.1, 10.8))
Z_TOP = 120.0
HMAX = 31.4            # haak opent tot tegen zijn aanslagpen (31,5 graden)
SNAP = 0.15            # s: zo snel klapt de veer de touw-sear + vinger terug
def _t_leave():
    a, b = T['back']; lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if -3.5 * (1 - ease(m)) < -0.5: lo = m
        else: hi = m
    return a + lo * (b - a)
T_LEAVE = _t_leave()

# trekdraad: lus rond de linkpen L (57 ; -63) op de sear, naar de neus van de plunjerkap (72,5 ; -63)
P2_ = (45.5, -90.0); LINKPIN = (57.0, -63.0); NOSE = (72.5, -63.0); PLUNGER_STROKE = 4.5; R_PEN = 2.0
DRAAD = NOSE[0] - LINKPIN[0] - R_PEN          # vrije draadlengte (strak in rust)
TH_DODE = 2.0                                  # dode punt van de sear (graden)
def pin_pos(th):
    a = math.radians(th); x, z = LINKPIN[0] - P2_[0], LINKPIN[1] - P2_[1]
    return (P2_[0] + x * math.cos(a) + z * math.sin(a), P2_[1] - x * math.sin(a) + z * math.cos(a))
def pin_dx(th): return pin_pos(th)[0] - LINKPIN[0]

def state(t):
    s = dict(z=0.0, pawl=0.0, hook=0.0, sear=0.0, rsear=0.0, finger=0.0, phase='')
    def u(key): a, b = T[key]; return (t - a) / (b - a)
    s['safety'] = 40.0 * (ease(u('pin_out')) if t < T['pin_in'][0] else 1 - ease(u('pin_in')))
    if t < T['down'][1]:
        s['z'] = Z_TOP * (1 - ease(u('down'))); s['pawl'] = pawl_at(s['z']); s['phase'] = '1 Arm zakt: vangrol duwt de pawl weg, pawl klikt terug'
    elif t < T['over'][0]:
        s['phase'] = '1 Pawl is ingeklikt: de arm rust op de pawl'
    elif t < T['over'][1]:
        s['z'] = -3.5 * ease(u('over')); lift = max(0.0, -s['z'] - 0.5)
        s['rsear'] = math.degrees(math.asin(min(1, lift / 36.5))); s['phase'] = '2 Overtravel: slagpin tilt de touw-sear'
    elif t < T['finger'][1]:
        s['z'] = -3.5; s['finger'] = 50 * ease(u('finger')); s['rsear'] = max(4.7, rope_sear(s['finger'])); s['phase'] = '2 Vinger klapt open: hijstouw los'
    elif t < T['back'][1]:
        s['z'] = -3.5 * (1 - ease(u('back'))); s['finger'] = 50; s['rsear'] = rope_sear(50); s['phase'] = '3 Arm rust op de pawl'
    elif t < T['hold'][1]:
        s['finger'] = 50; s['rsear'] = rope_sear(50)
        s['phase'] = '3 Veiligheidspin eruit' if T['pin_out'][0] <= t < T['pin_out'][1] else '3 VERGRENDELD: sear op zijn aanslag, zelfborgend'
    elif t < T['sol'][1]:
        s['finger'] = 50; s['rsear'] = rope_sear(50); v = u('sol')
        if v < 0.6:
            s['sear'] = TH_DODE * ease(v / 0.6); s['phase'] = '4 VUUR: solenoide trekt via de trekdraad de sear naar het dode punt'
        else:
            s['sear'] = TH_DODE + (sear_rel(2.0) - TH_DODE) * ease((v - 0.6) / 0.4); s['phase'] = '4 Voorbij het dode punt: de haak duwt de sear open, de draad hangt slap'
    elif t < T['open'][1]:
        h = HMAX * ease(u('open')); s.update(finger=50, rsear=rope_sear(50), hook=h, sear=max(sear_rel(2.0), sear_rel(h)))
        s['z'] = min(zmax_rel(h), 36.0 * (max(0.0, u('open') - 0.7) / 0.3) ** 2); s['phase'] = '4 Haak draait open, arm komt vrij (draad slap)'
    elif t < T['fly'][1]:
        s.update(finger=50, rsear=rope_sear(50), hook=HMAX, sear=sear_rel(HMAX)); s['z'] = 36 + 114 * ease(u('fly')); s['phase'] = '4 Arm vertrekt (worp)'
    elif t < T['ret'][0]:
        s.update(finger=50, rsear=rope_sear(50), hook=HMAX, sear=sear_rel(HMAX), z=150); s['phase'] = '5 Veren zetten haak en sear terug'
    elif t < T['ret'][1]:
        h = HMAX * (1 - ease(u('ret'))); s.update(finger=50, rsear=rope_sear(50), hook=h, sear=sear_rel(h) if h > 0.01 else 0.0, z=150); s['phase'] = '5 Searveer zet de sear terug, de draad trekt de plunjer mee uit'
    else:
        s.update(z=150)
        s['phase'] = '5 Veiligheidspin terug' if T['pin_in'][0] <= t < T['pin_in'][1] else '5 Klaar voor de volgende worp'
    # touwlos: zolang de tab op de slagpin staat blijft alles open; zodra de arm terugveert
    # (z > -0.5 mm) drukt de veer de touw-sear terug en die duwt de vinger dicht
    if t >= T['finger'][1]:
        if t < T_LEAVE:
            s['finger'], s['rsear'] = 50.0, rope_sear(50.0)
        else:
            v = ease((t - T_LEAVE) / SNAP)
            s['finger'] = 50.0 * (1 - v); s['rsear'] = rope_sear(s['finger'])
            if v < 1 and s['phase'].startswith('3'): s['phase'] = '3 Tab los van de slagpin: veer zet het touwlos terug'
    s['plunger'] = max(0.0, min(plunger_free(t), pin_dx(s['sear'])))   # de draad kan niet uitrekken
    return s
def plunger_free(t):
    """waar de plunjer zou staan zonder draad: solenoide trekt tot 4,5 mm en laat hem daar liggen.
    Terug naar buiten gaat hij alleen doordat de draad hem meetrekt als de sear terugdraait (min met pin_dx)."""
    a, b = T['sol']; t_dode = a + 0.6 * (b - a)
    if t < a: return 0.0
    if t < t_dode: return PLUNGER_STROKE
    if t < T['open'][1]:
        x0 = pin_dx(TH_DODE); return x0 + (PLUNGER_STROKE - x0) * ease((t - t_dode) / (T['open'][1] - t_dode))
    return PLUNGER_STROKE
T_END = T['end'][1]

# joint-naam -> sleutel in state(), soort, testpunt (mm) en (as, teken) van de positieve beweging
JMAP = [('AL_slide_fork_L', 'z', 'slide', (0, 25, 30), ('z', +1)),
        ('AL_rev_pawl', 'pawl', 'rev', (0, 0, 15), ('z', -1)),
        ('AL_rev_hook', 'hook', 'rev', (24, 0, -36), ('z', -1)),
        ('AL_rev_sear', 'sear', 'rev', (45.5, 0, -60), ('x', +1)),
        ('AL_rev_rope_sear', 'rsear', 'rev', (0, 44, 60), ('z', +1)),
        ('AL_rev_rope_finger', 'finger', 'rev', (-90, 44, 10), ('z', -1)),
        ('AL_slide_plunger', 'plunger', 'slide', (85, 0, -63), ('x', +1)),
        ('AL_slide_safety_handle', 'safety', 'slide', (30, -55, -4), ('y', -1))]
MUST = ('z', 'hook', 'sear')
SCRIPT_JOINTS = 'Treb12_1_Joints'
TITEL = 'Armslot v12'
P1_ = (8.0, -30.0)

# standen voor de foto's: (naam, tijd in de animatie in s). Stand 0 zet alles terug.
STANDEN = [
    ('ALLES TERUG: ruststand, FOTO-onderdelen weg, joint-symbolen weer aan', None),
    ('vergrendeld, veiligheidspin erin  (figuur 1 en figuur 7a)', 5.2),
    ('vergrendeld, veiligheidspin eruit: klaar om te schieten', 6.6),
    ('dode punt: de solenoide trekt de sear 2 graden weg  (figuur 7b)', 7.08),
    ('haak draait open, arm komt vrij  (figuur 7c)', 7.57),
    ('gelost: haak helemaal open, arm weg', 8.5),
    ('arm zakt: de vangrol duwt de pawl weg', 2.06),
    ('overtravel: slagpin tilt de touw-sear, vinger open, hijstouw los', 4.25),
]

# rijdende camera: (tijd s, doelpunt (x, y, z) mm, azimut, elevatie, beeldhoogte mm)
#   azimut -90 = vanaf de voorkant (-y, kant van de veiligheidspin), +90 / -270 = achterkant (+y, touwlos)
CAM_KEYS = [
    (0.0,  (0, 0, 150),    -60,  20, 520),   # overzicht: arm komt naar beneden
    (1.3,  (5, 0, 10),     -65,  18, 180),   # inzoomen op vangrol, pawl en haak
    (2.7,  (5, 0, 10),     -65,  18, 180),   #   pawl klikt weg en terug
    (3.4,  (-45, 44, 35),  -250, 15, 170),   # rond naar de achterkant: touwlos
    (4.9,  (-45, 44, 35),  -250, 15, 170),   #   touw-sear, vinger open, touw los, terugzetten
    (5.7,  (25, -35, -15), -60,  25, 200),   # terug naar voor: veiligheidspin
    (6.3,  (25, -35, -15), -60,  25, 200),
    (6.8,  (55, 0, -55),   -85,  8,  190),   # dicht bij haak, sear, trekdraad en plunjer
    (7.7,  (55, 0, -55),   -85,  8,  190),   #   vuren: sear voorbij dode punt, haak open
    (8.3,  (0, 0, 150),    -55,  18, 480),   # uitzoomen: arm vertrekt
    (8.7,  (35, 0, -35),   -75,  12, 200),   # haak en sear veren terug
    (9.4,  (35, 0, -35),   -75,  12, 200),
    (9.8,  (25, -35, -15), -60,  25, 200),   # veiligheidspin terug
    (10.1, (25, -35, -15), -60,  25, 200),
    (10.8, (10, 0, 40),    -55,  20, 330),   # slotbeeld
]

# ---------------- trekdraad ----------------
DRAAD_RGB = (220, 38, 38)
def draad_lijnen(s, n=40):
    p = pin_pos(s['sear']); c = (NOSE[0] + s['plunger'], NOSE[1])
    ang = math.atan2(c[1] - p[1], c[0] - p[0]); a = (p[0] + R_PEN * math.cos(ang), p[1] + R_PEN * math.sin(ang))
    def mk(h): return [(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n - 4 * h * (k / n) * (1 - k / n)) for k in range(n + 1)]
    if math.dist(a, c) >= DRAAD - 1e-6: return [mk(0.0)]
    lo, hi = 0.0, 30.0
    for _ in range(50):
        h = (lo + hi) / 2; pts = mk(h); ln = sum(math.dist(pts[i], pts[i + 1]) for i in range(n))
        lo, hi = (h, hi) if ln < DRAAD else (lo, h)
    return [mk((lo + hi) / 2)]

# ---------------- veren die meebuigen ----------------
def _haakveer_punten(s):
    sp = HAAKVEER; return vervorm_harmonica(sp, rot_cw(sp['B'], s['hook'], P1_))
def _searveer_punten(s):
    return vervorm_blad(SEARVEER, interp(SEARVEER_TABEL, s['sear']))

# =====================================================================================
# GEGEVENS VAN DE VEREN (uit de STEP berekend; niet aanpassen)
#   V = omtrekpunten (x, z) in mm, T = driehoeken, w = aandeel van de verlenging per punt (zigzagveer),
#   phi / k / a / n = hartlijn en plaats van elk punt t.o.v. de hartlijn (bladveer)
# =====================================================================================
HAAKVEER = {
    'y': (-7.5, 7.5), 'loops': [1120, 64, 64],
    'V': [(-7.422, -104.161), (-7.303, -103.652), (-7.259, -103.262), (-7.252, -102.869), (-7.284, -102.478), (-7.327, -102.22), (-7.422, -101.839), (-7.554, -101.469), (-7.722, -101.114), (-7.903, -100.811), (-7.404, -100.843), (-6.904, -100.875), (-6.853, -100.077), (-6.801, -99.279), (-6.75, -98.48), (-6.698, -97.682), (-7.63, -97.622), (-8.561, -97.562), (-9.492, -97.502), (-10.424, -97.442), (-11.355, -97.382), (-12.287, -97.321), (-13.218, -97.261), (-14.149, -97.201), (-15.081, -97.141), (-15.929, -97.092), (-16.778, -97.042), (-17.626, -96.993), (-18.474, -96.944), (-19.323, -96.894), (-20.027, -96.858), (-20.731, -96.822), (-21.435, -96.787), (-22.282, -96.753), (-23.128, -96.72), (-23.975, -96.687), (-24.822, -96.653), (-25.669, -96.62), (-26.373, -96.603), (-27.076, -96.585), (-27.78, -96.568), (-28.473, -96.558), (-29.167, -96.549), (-29.86, -96.54), (-30.09, -96.508), (-30.265, -96.435), (-30.416, -96.318), (-30.532, -96.167), (-30.606, -95.992), (-30.632, -95.803), (-30.608, -95.614), (-30.537, -95.437), (-30.423, -95.285), (-30.273, -95.167), (-30.099, -95.091), (-29.87, -95.056), (-28.885, -95.031), (-27.901, -95.006), (-27.233, -94.981), (-26.565, -94.956), (-25.897, -94.931), (-25.229, -94.9), (-24.561, -94.869), (-23.894, -94.838), (-23.094, -94.791), (-22.295, -94.744), (-21.495, -94.697), (-20.696, -94.65), (-19.896, -94.603), (-19.097, -94.547), (-18.297, -94.491), (-17.497, -94.434), (-16.698, -94.378), (-15.898, -94.322), (-14.901, -94.245), (-13.904, -94.168), (-12.907, -94.092), (-11.91, -94.015), (-10.913, -93.938), (-9.917, -93.861), (-8.92, -93.785), (-7.923, -93.708), (-6.926, -93.631), (-5.929, -93.554), (-4.933, -93.485), (-3.936, -93.415), (-2.94, -93.346), (-1.944, -93.276), (-0.948, -93.215), (0.048, -93.154), (1.044, -93.105), (2.04, -93.055), (3.037, -93.006), (4.033, -92.956), (4.845, -92.931), (5.658, -92.906), (6.47, -92.881), (7.283, -92.856), (8.095, -92.831), (8.438, -92.78), (8.588, -92.737), (8.906, -92.6), (9.04, -92.52), (9.313, -92.306), (9.421, -92.195), (9.63, -91.917), (9.706, -91.782), (9.836, -91.46), (9.875, -91.31), (9.919, -90.966), (9.918, -90.811), (9.872, -90.467), (9.831, -90.317), (9.698, -89.996), (9.621, -89.862), (9.41, -89.586), (9.3, -89.476), (9.026, -89.264), (8.891, -89.186), (8.572, -89.051), (8.422, -89.01), (8.078, -88.962), (7.266, -88.944), (6.453, -88.926), (5.64, -88.908), (4.828, -88.89), (4.015, -88.872), (3.018, -88.832), (2.022, -88.791), (1.025, -88.751), (0.028, -88.71), (-0.968, -88.658), (-1.965, -88.606), (-2.962, -88.545), (-3.958, -88.485), (-4.955, -88.424), (-5.952, -88.364), (-6.95, -88.296), (-7.947, -88.229), (-8.945, -88.161), (-9.942, -88.094), (-10.94, -88.026), (-11.938, -87.959), (-12.935, -87.891), (-13.933, -87.824), (-14.93, -87.756), (-15.928, -87.688), (-16.728, -87.64), (-17.528, -87.591), (-18.329, -87.542), (-19.129, -87.494), (-19.929, -87.445), (-20.729, -87.406), (-21.529, -87.366), (-22.329, -87.327), (-23.128, -87.288), (-23.928, -87.249), (-24.596, -87.224), (-25.264, -87.199), (-25.932, -87.175), (-26.6, -87.157), (-27.269, -87.139), (-27.937, -87.121), (-28.922, -87.105), (-29.907, -87.089), (-30.136, -87.057), (-30.311, -86.983), (-30.462, -86.866), (-30.577, -86.715), (-30.65, -86.539), (-30.676, -86.35), (-30.652, -86.161), (-30.58, -85.985), (-30.466, -85.833), (-30.316, -85.715), (-30.141, -85.64), (-29.912, -85.606), (-28.928, -85.583), (-27.943, -85.56), (-27.277, -85.537), (-26.61, -85.514), (-25.944, -85.491), (-25.142, -85.451), (-24.34, -85.412), (-23.538, -85.373), (-22.736, -85.334), (-21.934, -85.295), (-21.267, -85.255), (-20.6, -85.215), (-19.934, -85.174), (-19.135, -85.12), (-18.336, -85.065), (-17.538, -85.01), (-16.739, -84.955), (-15.94, -84.901), (-15.034, -84.832), (-14.127, -84.763), (-13.22, -84.695), (-12.314, -84.626), (-11.407, -84.558), (-10.501, -84.489), (-9.594, -84.421), (-8.687, -84.352), (-7.781, -84.284), (-6.874, -84.215), (-5.968, -84.147), (-4.971, -84.078), (-3.975, -84.009), (-2.979, -83.941), (-1.983, -83.872), (-0.986, -83.816), (0.01, -83.759), (1.006, -83.702), (2.002, -83.645), (2.999, -83.601), (3.995, -83.556), (4.991, -83.521), (5.987, -83.486), (6.985, -83.463), (7.983, -83.439), (8.401, -83.381), (8.55, -83.339), (8.869, -83.201), (9.002, -83.122), (9.275, -82.907), (9.383, -82.796), (9.592, -82.519), (9.668, -82.384), (9.799, -82.062), (9.838, -81.912), (9.881, -81.567), (9.881, -81.412), (9.834, -81.068), (9.794, -80.918), (9.661, -80.598), (9.583, -80.463), (9.372, -80.188), (9.263, -80.078), (8.988, -79.865), (8.854, -79.787), (8.534, -79.652), (8.384, -79.611), (8.041, -79.563), (7.228, -79.545), (6.415, -79.527), (5.603, -79.51), (4.79, -79.492), (3.977, -79.474), (2.981, -79.438), (1.984, -79.402), (0.987, -79.354), (-0.009, -79.306), (-1.006, -79.258), (-2.003, -79.21), (-3, -79.151), (-3.996, -79.091), (-4.993, -79.031), (-5.99, -78.971), (-6.897, -78.911), (-7.805, -78.851), (-8.712, -78.79), (-9.619, -78.73), (-10.526, -78.67), (-11.433, -78.609), (-12.341, -78.549), (-13.248, -78.489), (-14.155, -78.428), (-15.062, -78.368), (-15.969, -78.308), (-16.769, -78.26), (-17.568, -78.213), (-18.367, -78.166), (-19.166, -78.118), (-19.965, -78.071), (-20.632, -78.037), (-21.299, -78.003), (-21.966, -77.969), (-22.769, -77.938), (-23.571, -77.906), (-24.374, -77.875), (-25.176, -77.843), (-25.979, -77.812), (-26.645, -77.795), (-27.312, -77.779), (-27.978, -77.762), (-28.963, -77.749), (-29.947, -77.735), (-30.177, -77.703), (-30.352, -77.63), (-30.503, -77.514), (-30.619, -77.363), (-30.693, -77.187), (-30.719, -76.998), (-30.695, -76.809), (-30.624, -76.632), (-30.51, -76.48), (-30.36, -76.362), (-30.186, -76.286), (-29.957, -76.251), (-28.972, -76.226), (-27.988, -76.2), (-27.321, -76.175), (-26.655, -76.15), (-25.989, -76.125), (-25.187, -76.084), (-24.385, -76.043), (-23.583, -76.001), (-22.781, -75.96), (-21.979, -75.918), (-21.312, -75.876), (-20.646, -75.834), (-19.979, -75.791), (-19.181, -75.734), (-18.382, -75.676), (-17.584, -75.619), (-16.785, -75.561), (-15.987, -75.504), (-15.08, -75.432), (-14.174, -75.36), (-13.267, -75.288), (-12.361, -75.216), (-11.455, -75.144), (-10.548, -75.072), (-9.642, -75), (-8.736, -74.928), (-7.829, -74.856), (-6.923, -74.784), (-6.016, -74.712), (-5.02, -74.639), (-4.024, -74.567), (-3.028, -74.494), (-2.032, -74.421), (-1.036, -74.36), (-0.04, -74.299), (0.956, -74.237), (1.952, -74.176), (2.948, -74.127), (3.944, -74.077), (4.94, -74.038), (5.936, -73.998), (6.934, -73.969), (7.932, -73.941), (8.349, -73.881), (8.498, -73.838), (8.816, -73.699), (8.949, -73.619), (9.221, -73.403), (9.329, -73.291), (9.536, -73.012), (9.611, -72.877), (9.74, -72.555), (9.779, -72.404), (9.82, -72.06), (9.819, -71.904), (9.771, -71.561), (9.729, -71.411), (9.595, -71.091), (9.516, -70.957), (9.304, -70.682), (9.194, -70.573), (8.918, -70.362), (8.784, -70.284), (8.463, -70.151), (8.313, -70.111), (7.969, -70.065), (7.156, -70.051), (6.343, -70.038), (5.531, -70.025), (4.718, -70.012), (3.905, -69.998), (2.908, -69.968), (1.911, -69.938), (0.914, -69.895), (-0.083, -69.853), (-1.08, -69.811), (-2.077, -69.769), (-3.074, -69.715), (-4.071, -69.662), (-5.068, -69.608), (-6.066, -69.555), (-6.973, -69.5), (-7.881, -69.446), (-8.789, -69.392), (-9.696, -69.338), (-10.604, -69.283), (-11.511, -69.229), (-12.419, -69.175), (-13.327, -69.12), (-14.234, -69.066), (-15.142, -69.012), (-16.05, -68.958), (-16.849, -68.916), (-17.649, -68.874), (-18.448, -68.833), (-19.248, -68.791), (-20.047, -68.749), (-20.714, -68.72), (-21.382, -68.691), (-22.049, -68.662), (-22.852, -68.637), (-23.654, -68.612), (-24.457, -68.586), (-25.26, -68.561), (-26.063, -68.536), (-26.729, -68.524), (-27.396, -68.513), (-28.062, -68.502), (-29.047, -68.496), (-30.032, -68.49), (-30.262, -68.461), (-30.438, -68.388), (-30.59, -68.273), (-30.707, -68.123), (-30.782, -67.948), (-30.809, -67.759), (-30.787, -67.57), (-30.718, -67.393), (-30.605, -67.24), (-30.456, -67.12), (-30.282, -67.043), (-30.053, -67.006), (-29.069, -66.973), (-28.085, -66.939), (-27.419, -66.908), (-26.753, -66.877), (-26.087, -66.847), (-25.285, -66.798), (-24.483, -66.75), (-23.682, -66.701), (-22.88, -66.652), (-22.078, -66.604), (-21.412, -66.555), (-20.746, -66.507), (-20.08, -66.459), (-19.282, -66.394), (-18.484, -66.329), (-17.686, -66.264), (-16.888, -66.199), (-16.09, -66.134), (-15.184, -66.053), (-14.279, -65.972), (-13.373, -65.891), (-12.467, -65.81), (-11.562, -65.729), (-10.656, -65.648), (-9.75, -65.567), (-8.845, -65.486), (-7.939, -65.405), (-7.033, -65.324), (-6.128, -65.243), (-5.133, -65.16), (-4.137, -65.077), (-3.142, -64.993), (-2.147, -64.91), (-1.151, -64.838), (-0.156, -64.766), (0.839, -64.694), (1.835, -64.622), (2.83, -64.561), (3.826, -64.501), (4.638, -64.463), (5.45, -64.425), (6.262, -64.387), (7.074, -64.349), (7.886, -64.311), (8.228, -64.254), (8.377, -64.209), (8.693, -64.066), (8.825, -63.984), (9.094, -63.765), (9.201, -63.652), (9.405, -63.371), (9.479, -63.235), (9.604, -62.911), (9.641, -62.76), (9.678, -62.415), (9.675, -62.26), (9.623, -61.917), (9.58, -61.768), (9.441, -61.449), (9.361, -61.316), (9.146, -61.044), (9.034, -60.936), (8.756, -60.728), (8.621, -60.653), (8.299, -60.523), (8.148, -60.485), (7.73, -60.438), (7.027, -60.439), (6.324, -60.441), (5.622, -60.442), (4.92, -60.436), (4.219, -60.429), (3.517, -60.423), (2.815, -60.409), (2.114, -60.396), (1.412, -60.382), (0.569, -60.356), (-0.273, -60.33), (-1.115, -60.304), (-1.958, -60.278), (-2.8, -60.252), (-3.647, -60.217), (-4.494, -60.182), (-5.341, -60.146), (-6.188, -60.111), (-7.035, -60.076), (-6.988, -59.077), (-6.941, -58.079), (-7.674, -58.045), (-8.406, -58.01), (-9.139, -57.976), (-9.095, -57.031), (-9.05, -56.087), (-9.006, -55.142), (-8.962, -54.197), (-8.917, -53.252), (-8.873, -52.308), (-8.829, -51.363), (-8.784, -50.418), (-8.74, -49.473), (-8.696, -48.529), (-8.652, -47.584), (-8.607, -46.639), (-8.563, -45.694), (-8.519, -44.75), (-8.474, -43.805), (-8.43, -42.86), (-8.153, -42.704), (-7.936, -42.558), (-7.531, -42.226), (-7.174, -41.844), (-6.869, -41.419), (-6.622, -40.958), (-6.438, -40.468), (-6.319, -39.958), (-6.268, -39.438), (-6.285, -38.915), (-6.37, -38.399), (-6.522, -37.898), (-6.738, -37.421), (-7.014, -36.977), (-7.346, -36.572), (-7.728, -36.215), (-8.153, -35.91), (-8.496, -35.719), (-8.857, -35.563), (-9.23, -35.443), (-9.614, -35.36), (-10.004, -35.315), (-10.397, -35.309), (-10.788, -35.341), (-11.174, -35.411), (-11.551, -35.519), (-11.916, -35.663), (-12.266, -35.843), (-12.596, -36.055), (-12.903, -36.299), (-13.185, -36.572), (-13.439, -36.872), (-13.662, -37.195), (-13.853, -37.538), (-14.009, -37.898), (-14.129, -38.272), (-14.212, -38.655), (-14.257, -39.045), (-14.263, -39.438), (-14.231, -39.829), (-14.161, -40.215), (-14.053, -40.593), (-13.909, -40.958), (-13.73, -41.307), (-13.517, -41.637), (-13.273, -41.944), (-13, -42.226), (-12.701, -42.48), (-12.426, -42.673), (-12.47, -43.618), (-12.514, -44.562), (-12.559, -45.507), (-12.603, -46.452), (-12.647, -47.397), (-12.691, -48.341), (-12.736, -49.286), (-12.78, -50.231), (-12.824, -51.175), (-12.869, -52.12), (-12.913, -53.065), (-12.957, -54.01), (-13.002, -54.954), (-13.046, -55.899), (-13.09, -56.844), (-13.135, -57.789), (-13.867, -57.754), (-14.6, -57.72), (-15.332, -57.686), (-15.37, -58.485), (-15.407, -59.284), (-15.445, -60.083), (-15.482, -60.882), (-14.55, -60.926), (-13.617, -60.97), (-12.685, -61.013), (-11.753, -61.057), (-10.82, -61.101), (-9.888, -61.144), (-8.956, -61.188), (-8.024, -61.232), (-7.091, -61.276), (-6.183, -61.311), (-5.275, -61.347), (-4.366, -61.382), (-3.458, -61.418), (-2.55, -61.453), (-1.641, -61.489), (-0.733, -61.524), (0.114, -61.544), (0.961, -61.563), (1.809, -61.583), (2.656, -61.603), (3.503, -61.623), (4.207, -61.629), (4.91, -61.636), (5.614, -61.642), (6.308, -61.641), (7.001, -61.64), (7.695, -61.638), (7.925, -61.666), (8.101, -61.737), (8.254, -61.851), (8.372, -62), (8.448, -62.175), (8.477, -62.363), (8.456, -62.552), (8.388, -62.73), (8.276, -62.884), (8.128, -63.005), (7.955, -63.083), (7.726, -63.121), (6.743, -63.16), (5.759, -63.2), (5.091, -63.234), (4.423, -63.269), (3.756, -63.303), (3.089, -63.343), (2.421, -63.384), (1.754, -63.424), (0.956, -63.482), (0.157, -63.54), (-0.642, -63.598), (-1.441, -63.656), (-2.239, -63.714), (-3.038, -63.78), (-3.837, -63.847), (-4.635, -63.914), (-5.434, -63.981), (-6.233, -64.048), (-7.229, -64.137), (-8.225, -64.226), (-9.221, -64.315), (-10.216, -64.404), (-11.212, -64.493), (-12.208, -64.582), (-13.204, -64.671), (-14.2, -64.76), (-15.196, -64.849), (-16.191, -64.938), (-17.187, -65.019), (-18.182, -65.1), (-19.177, -65.181), (-20.172, -65.262), (-21.168, -65.335), (-22.163, -65.407), (-23.159, -65.467), (-24.154, -65.528), (-25.15, -65.588), (-26.145, -65.648), (-26.957, -65.682), (-27.769, -65.715), (-28.581, -65.749), (-29.393, -65.782), (-30.206, -65.816), (-30.548, -65.87), (-30.697, -65.914), (-31.014, -66.055), (-31.147, -66.136), (-31.417, -66.353), (-31.525, -66.465), (-31.731, -66.745), (-31.806, -66.881), (-31.933, -67.204), (-31.97, -67.354), (-32.01, -67.699), (-32.008, -67.854), (-31.958, -68.198), (-31.916, -68.347), (-31.78, -68.666), (-31.701, -68.8), (-31.487, -69.074), (-31.377, -69.183), (-31.1, -69.392), (-30.965, -69.469), (-30.644, -69.601), (-30.494, -69.64), (-30.076, -69.69), (-29.078, -69.696), (-28.079, -69.701), (-27.083, -69.718), (-26.086, -69.735), (-25.089, -69.767), (-24.092, -69.798), (-23.096, -69.83), (-22.099, -69.861), (-21.102, -69.905), (-20.105, -69.948), (-19.108, -70), (-18.11, -70.052), (-17.113, -70.104), (-16.116, -70.156), (-15.118, -70.215), (-14.12, -70.275), (-13.122, -70.335), (-12.124, -70.395), (-11.126, -70.454), (-10.128, -70.514), (-9.13, -70.574), (-8.131, -70.633), (-7.133, -70.693), (-6.135, -70.753), (-5.335, -70.796), (-4.535, -70.839), (-3.734, -70.882), (-2.934, -70.925), (-2.133, -70.968), (-1.333, -71.002), (-0.533, -71.035), (0.267, -71.069), (1.067, -71.103), (1.867, -71.137), (2.535, -71.157), (3.203, -71.178), (3.871, -71.198), (4.54, -71.212), (5.208, -71.226), (5.877, -71.24), (6.861, -71.249), (7.846, -71.259), (8.075, -71.29), (8.251, -71.363), (8.403, -71.479), (8.519, -71.629), (8.593, -71.805), (8.619, -71.993), (8.597, -72.182), (8.526, -72.359), (8.412, -72.512), (8.263, -72.631), (8.089, -72.707), (7.86, -72.742), (6.876, -72.771), (5.891, -72.799), (5.223, -72.826), (4.555, -72.852), (3.887, -72.879), (3.22, -72.912), (2.552, -72.945), (1.885, -72.978), (1.085, -73.027), (0.286, -73.076), (-0.513, -73.125), (-1.313, -73.175), (-2.112, -73.224), (-2.911, -73.282), (-3.711, -73.341), (-4.51, -73.399), (-5.31, -73.457), (-6.109, -73.516), (-7.106, -73.595), (-8.103, -73.674), (-9.1, -73.753), (-10.096, -73.832), (-11.093, -73.912), (-12.09, -73.991), (-13.086, -74.07), (-14.083, -74.149), (-15.08, -74.228), (-16.077, -74.307), (-17.073, -74.379), (-18.069, -74.451), (-19.065, -74.522), (-20.061, -74.594), (-21.057, -74.657), (-22.053, -74.72), (-23.049, -74.772), (-24.045, -74.823), (-25.041, -74.875), (-26.037, -74.926), (-26.849, -74.953), (-27.662, -74.98), (-28.474, -75.006), (-29.286, -75.033), (-30.099, -75.059), (-30.442, -75.111), (-30.591, -75.154), (-30.91, -75.292), (-31.043, -75.372), (-31.315, -75.587), (-31.424, -75.698), (-31.631, -75.976), (-31.708, -76.111), (-31.837, -76.433), (-31.876, -76.583), (-31.919, -76.928), (-31.918, -77.083), (-31.871, -77.427), (-31.83, -77.577), (-31.697, -77.897), (-31.619, -78.031), (-31.407, -78.307), (-31.298, -78.416), (-31.023, -78.628), (-30.889, -78.706), (-30.569, -78.84), (-30.419, -78.881), (-30.001, -78.935), (-29.003, -78.948), (-28.005, -78.962), (-27.008, -78.987), (-26.012, -79.011), (-25.015, -79.05), (-24.018, -79.089), (-23.022, -79.129), (-22.025, -79.168), (-21.028, -79.218), (-20.032, -79.269), (-19.035, -79.328), (-18.038, -79.387), (-17.041, -79.446), (-16.044, -79.505), (-15.047, -79.572), (-14.049, -79.638), (-13.051, -79.704), (-12.054, -79.771), (-11.056, -79.837), (-10.058, -79.904), (-9.06, -79.97), (-8.063, -80.036), (-7.065, -80.103), (-6.067, -80.169), (-5.267, -80.217), (-4.467, -80.265), (-3.667, -80.313), (-2.867, -80.361), (-2.067, -80.409), (-1.267, -80.447), (-0.467, -80.486), (0.333, -80.524), (1.133, -80.563), (1.933, -80.601), (2.601, -80.625), (3.269, -80.65), (3.937, -80.674), (4.605, -80.691), (5.274, -80.709), (5.942, -80.726), (6.927, -80.741), (7.911, -80.756), (8.141, -80.789), (8.316, -80.862), (8.467, -80.979), (8.582, -81.13), (8.655, -81.306), (8.681, -81.495), (8.657, -81.684), (8.586, -81.86), (8.471, -82.013), (8.322, -82.13), (8.147, -82.206), (7.918, -82.24), (6.933, -82.263), (5.949, -82.287), (5.281, -82.31), (4.612, -82.334), (3.944, -82.357), (3.276, -82.387), (2.609, -82.417), (1.941, -82.447), (1.141, -82.493), (0.342, -82.538), (-0.458, -82.584), (-1.257, -82.629), (-2.057, -82.675), (-2.857, -82.73), (-3.656, -82.785), (-4.456, -82.84), (-5.256, -82.895), (-6.056, -82.95), (-7.053, -83.025), (-8.05, -83.101), (-9.047, -83.176), (-10.044, -83.251), (-11.041, -83.327), (-12.038, -83.402), (-13.035, -83.478), (-14.032, -83.553), (-15.029, -83.628), (-16.026, -83.704), (-17.022, -83.772), (-18.019, -83.84), (-19.015, -83.909), (-20.011, -83.977), (-21.007, -84.037), (-22.004, -84.097), (-23, -84.146), (-23.996, -84.194), (-24.992, -84.243), (-25.989, -84.291), (-26.801, -84.316), (-27.614, -84.34), (-28.426, -84.364), (-29.239, -84.389), (-30.051, -84.413), (-30.394, -84.464), (-30.544, -84.507), (-30.863, -84.644), (-30.996, -84.723), (-31.269, -84.938), (-31.378, -85.049), (-31.586, -85.326), (-31.663, -85.461), (-31.793, -85.783), (-31.832, -85.933), (-31.876, -86.277), (-31.876, -86.432), (-31.829, -86.776), (-31.789, -86.926), (-31.656, -87.247), (-31.579, -87.381), (-31.368, -87.657), (-31.258, -87.767), (-30.984, -87.98), (-30.85, -88.058), (-30.53, -88.193), (-30.38, -88.234), (-29.963, -88.289), (-28.965, -88.304), (-27.966, -88.32), (-26.97, -88.347), (-25.973, -88.374), (-24.977, -88.411), (-23.98, -88.448), (-22.984, -88.497), (-21.987, -88.545), (-20.99, -88.594), (-19.994, -88.643), (-18.997, -88.704), (-18, -88.765), (-17.003, -88.825), (-16.007, -88.886), (-15.099, -88.947), (-14.192, -89.009), (-13.285, -89.07), (-12.378, -89.132), (-11.471, -89.193), (-10.564, -89.254), (-9.657, -89.316), (-8.75, -89.377), (-7.843, -89.439), (-6.935, -89.5), (-6.028, -89.561), (-5.229, -89.61), (-4.43, -89.658), (-3.631, -89.707), (-2.832, -89.755), (-2.033, -89.804), (-1.366, -89.839), (-0.699, -89.873), (-0.032, -89.908), (0.77, -89.941), (1.573, -89.974), (2.375, -90.006), (3.178, -90.039), (3.98, -90.072), (4.646, -90.09), (5.313, -90.107), (5.979, -90.125), (6.964, -90.14), (7.949, -90.155), (8.178, -90.187), (8.353, -90.261), (8.504, -90.378), (8.62, -90.529), (8.693, -90.705), (8.718, -90.894), (8.695, -91.083), (8.623, -91.259), (8.509, -91.411), (8.359, -91.529), (8.184, -91.605), (7.955, -91.639), (6.971, -91.663), (5.986, -91.686), (5.32, -91.71), (4.654, -91.734), (3.987, -91.757), (3.185, -91.797), (2.383, -91.837), (1.581, -91.877), (0.779, -91.916), (-0.023, -91.956), (-0.69, -91.997), (-1.356, -92.038), (-2.023, -92.079), (-2.822, -92.135), (-3.62, -92.19), (-4.419, -92.246), (-5.217, -92.302), (-6.016, -92.357), (-6.923, -92.427), (-7.829, -92.497), (-8.736, -92.567), (-9.642, -92.637), (-10.549, -92.706), (-11.455, -92.776), (-12.362, -92.846), (-13.268, -92.916), (-14.175, -92.986), (-15.081, -93.055), (-15.988, -93.125), (-16.984, -93.195), (-17.98, -93.265), (-18.976, -93.336), (-19.973, -93.406), (-20.969, -93.464), (-21.965, -93.523), (-22.961, -93.581), (-23.957, -93.64), (-24.953, -93.686), (-25.95, -93.733), (-26.762, -93.759), (-27.575, -93.785), (-28.387, -93.812), (-29.2, -93.838), (-30.012, -93.864), (-30.355, -93.916), (-30.504, -93.959), (-30.823, -94.097), (-30.956, -94.177), (-31.228, -94.392), (-31.337, -94.503), (-31.545, -94.781), (-31.621, -94.916), (-31.751, -95.238), (-31.789, -95.389), (-31.832, -95.733), (-31.831, -95.888), (-31.784, -96.232), (-31.743, -96.382), (-31.609, -96.702), (-31.532, -96.836), (-31.32, -97.112), (-31.21, -97.222), (-30.935, -97.433), (-30.801, -97.511), (-30.481, -97.645), (-30.331, -97.686), (-29.913, -97.739), (-29.211, -97.748), (-28.508, -97.758), (-27.806, -97.767), (-27.105, -97.785), (-26.403, -97.802), (-25.702, -97.82), (-25.001, -97.844), (-24.299, -97.869), (-23.598, -97.893), (-22.756, -97.933), (-21.914, -97.973), (-21.073, -98.013), (-20.231, -98.052), (-19.389, -98.092), (-18.543, -98.142), (-17.697, -98.192), (-16.851, -98.241), (-16.004, -98.291), (-15.158, -98.341), (-15.223, -99.338), (-15.287, -100.335), (-14.788, -100.367), (-14.288, -100.399), (-14.576, -100.778), (-14.837, -101.231), (-15.038, -101.714), (-15.173, -102.22), (-15.241, -102.738), (-15.241, -103.262), (-15.173, -103.78), (-15.038, -104.286), (-14.893, -104.651), (-14.647, -105.112), (-14.342, -105.538), (-13.984, -105.919), (-13.685, -106.173), (-13.25, -106.464), (-12.901, -106.643), (-12.411, -106.828), (-12.03, -106.923), (-11.642, -106.981), (-11.25, -107), (-10.728, -106.966), (-10.342, -106.896), (-9.841, -106.744), (-9.481, -106.587), (-9.138, -106.397), (-8.815, -106.173), (-8.516, -105.919), (-8.158, -105.538), (-7.924, -105.222), (-7.722, -104.886), (-7.554, -104.531), (-9.123, -102.685), (-9.103, -102.895), (-9.103, -103.105), (-9.123, -103.315), (-9.164, -103.522), (-9.226, -103.724), (-9.306, -103.919), (-9.406, -104.105), (-9.523, -104.281), (-9.657, -104.444), (-9.806, -104.593), (-9.969, -104.727), (-10.145, -104.844), (-10.331, -104.944), (-10.526, -105.024), (-10.728, -105.086), (-10.935, -105.127), (-11.145, -105.147), (-11.355, -105.147), (-11.565, -105.127), (-11.772, -105.086), (-11.974, -105.024), (-12.169, -104.944), (-12.355, -104.844), (-12.531, -104.727), (-12.694, -104.593), (-12.843, -104.444), (-12.977, -104.281), (-13.094, -104.105), (-13.194, -103.919), (-13.274, -103.724), (-13.336, -103.522), (-13.377, -103.315), (-13.397, -103.105), (-13.397, -102.895), (-13.377, -102.685), (-13.336, -102.478), (-13.274, -102.276), (-13.194, -102.081), (-13.094, -101.895), (-12.977, -101.719), (-12.843, -101.556), (-12.694, -101.407), (-12.531, -101.273), (-12.355, -101.156), (-12.169, -101.056), (-11.974, -100.976), (-11.772, -100.914), (-11.565, -100.873), (-11.355, -100.853), (-11.145, -100.853), (-10.935, -100.873), (-10.728, -100.914), (-10.526, -100.976), (-10.331, -101.056), (-10.145, -101.156), (-9.969, -101.273), (-9.806, -101.407), (-9.657, -101.556), (-9.523, -101.719), (-9.406, -101.895), (-9.306, -102.081), (-9.226, -102.276), (-9.164, -102.478), (-8.126, -39.096), (-8.116, -39.307), (-8.126, -39.518), (-8.157, -39.726), (-8.208, -39.931), (-8.279, -40.13), (-8.37, -40.32), (-8.478, -40.501), (-8.604, -40.671), (-8.745, -40.827), (-8.902, -40.969), (-9.071, -41.094), (-9.252, -41.203), (-9.443, -41.293), (-9.642, -41.364), (-9.846, -41.415), (-10.055, -41.446), (-10.266, -41.457), (-10.476, -41.446), (-10.685, -41.415), (-10.89, -41.364), (-11.088, -41.293), (-11.279, -41.203), (-11.46, -41.094), (-11.63, -40.969), (-11.786, -40.827), (-11.928, -40.671), (-12.053, -40.501), (-12.162, -40.32), (-12.252, -40.13), (-12.323, -39.931), (-12.374, -39.726), (-12.405, -39.518), (-12.416, -39.307), (-12.405, -39.096), (-12.374, -38.887), (-12.323, -38.683), (-12.252, -38.484), (-12.162, -38.293), (-12.053, -38.112), (-11.928, -37.943), (-11.786, -37.787), (-11.63, -37.645), (-11.46, -37.519), (-11.279, -37.411), (-11.088, -37.32), (-10.89, -37.249), (-10.685, -37.198), (-10.476, -37.167), (-10.266, -37.157), (-10.055, -37.167), (-9.846, -37.198), (-9.642, -37.249), (-9.443, -37.32), (-9.252, -37.411), (-9.071, -37.519), (-8.902, -37.645), (-8.745, -37.787), (-8.604, -37.943), (-8.478, -38.112), (-8.37, -38.293), (-8.279, -38.484), (-8.208, -38.683), (-8.157, -38.887)],
    'T': [(1117, 1118, 1127), (1115, 1116, 1129), (1132, 1113, 1131), (1112, 1113, 1132), (1109, 1110, 1136), (1107, 1108, 1138), (1106, 1107, 1139), (1104, 1105, 1141), (1100, 1147, 1099), (1149, 1098, 1148), (1150, 1098, 1149), (1098, 1150, 1097), (1152, 1096, 1151), (1153, 1095, 1152), (1156, 1093, 1155), (1092, 1158, 1091), (1089, 1090, 1160), (1087, 1088, 1086), (1082, 1083, 27), (1075, 1076, 34), (41, 1069, 40), (1068, 42, 1067), (1066, 43, 1065), (44, 1065, 43), (1063, 1064, 44), (1061, 1062, 45), (1059, 1060, 46), (1057, 1058, 47), (1055, 1056, 48), (51, 1052, 50), (1051, 51, 1050), (1049, 1050, 52), (1045, 54, 1044), (1044, 54, 1043), (55, 1043, 54), (1041, 57, 1040), (1038, 61, 1037), (1028, 73, 1027), (1022, 79, 1021), (82, 1019, 81), (1017, 83, 1016), (85, 1015, 84), (1013, 87, 1012), (1014, 86, 1013), (91, 1007, 90), (1011, 1012, 87), (1008, 1009, 89), (1004, 93, 1003), (94, 1003, 93), (1000, 1001, 96), (125, 984, 124), (981, 982, 126), (978, 130, 977), (976, 977, 130), (973, 974, 132), (972, 973, 133), (968, 969, 136), (964, 965, 140), (962, 963, 142), (959, 960, 145), (956, 957, 148), (950, 951, 155), (943, 944, 164), (941, 942, 165), (939, 940, 166), (937, 938, 167), (935, 936, 168), (933, 934, 169), (172, 930, 171), (929, 172, 928), (927, 928, 173), (924, 175, 923), (923, 175, 922), (921, 922, 175), (918, 179, 917), (915, 183, 914), (910, 190, 909), (201, 900, 200), (204, 897, 203), (205, 896, 204), (894, 207, 893), (892, 209, 891), (209, 892, 208), (210, 890, 209), (890, 210, 889), (885, 214, 884), (214, 885, 213), (882, 883, 215), (880, 881, 217), (879, 880, 217), (862, 247, 861), (860, 248, 859), (250, 857, 249), (855, 856, 251), (852, 853, 253), (848, 849, 257), (847, 848, 258), (842, 843, 263), (834, 835, 272), (831, 278, 830), (287, 823, 286), (288, 289, 819), (821, 822, 287), (820, 821, 288), (818, 819, 289), (816, 817, 290), (814, 815, 291), (809, 294, 808), (295, 808, 294), (807, 295, 806), (296, 806, 295), (803, 297, 802), (801, 802, 297), (800, 801, 298), (798, 799, 300), (796, 797, 302), (792, 793, 307), (326, 777, 325), (774, 329, 773), (771, 331, 770), (332, 770, 331), (766, 335, 765), (767, 335, 766), (760, 339, 759), (763, 337, 762), (761, 339, 760), (759, 340, 758), (341, 758, 340), (743, 744, 367), (740, 741, 369), (737, 738, 371), (736, 737, 372), (732, 733, 375), (728, 729, 379), (727, 728, 380), (724, 725, 383), (720, 721, 387), (714, 715, 394), (406, 706, 405), (409, 703, 408), (701, 702, 409), (699, 700, 410), (697, 698, 411), (695, 696, 412), (693, 694, 413), (690, 691, 415), (688, 689, 416), (687, 688, 417), (684, 419, 683), (683, 419, 682), (681, 682, 419), (677, 678, 423), (674, 675, 427), (448, 657, 447), (452, 653, 451), (651, 453, 650), (648, 456, 647), (652, 453, 651), (459, 644, 458), (456, 648, 455), (642, 460, 641), (460, 642, 459), (462, 640, 461), (467, 637, 466), (622, 491, 621), (619, 620, 494), (615, 616, 498), (614, 615, 499), (612, 613, 501), (610, 611, 503), (607, 608, 506), (603, 592, 602), (600, 601, 597), (598, 599, 600), (594, 595, 596), (588, 589, 515), (582, 583, 521), (579, 580, 524), (1212, 571, 1211), (1213, 570, 1212), (571, 1212, 570), (1214, 569, 1213), (1217, 566, 1216), (1218, 565, 1217), (564, 1219, 563), (1220, 563, 1219), (561, 562, 1221), (559, 560, 1223), (557, 558, 1225), (555, 556, 1227), (1233, 550, 1232), (550, 1233, 549), (1235, 548, 1234), (546, 547, 1236), (544, 545, 1238), (543, 544, 1239), (541, 542, 1242), (539, 540, 1245), (1190, 533, 1189), (534, 1189, 533), (531, 1193, 530), (1193, 531, 1192), (528, 529, 1195), (527, 528, 1196), (525, 526, 578), (522, 523, 581), (519, 520, 584), (515, 516, 588), (512, 513, 591), (509, 510, 507), (507, 508, 509), (503, 504, 610), (500, 501, 613), (497, 498, 616), (496, 497, 617), (490, 624, 489), (626, 488, 625), (627, 486, 626), (485, 486, 627), (483, 484, 628), (481, 482, 629), (479, 480, 630), (477, 478, 631), (634, 473, 633), (473, 634, 472), (470, 471, 635), (469, 470, 635), (465, 637, 464), (638, 464, 637), (640, 462, 639), (645, 458, 644), (659, 446, 658), (662, 443, 661), (664, 441, 663), (667, 437, 666), (435, 669, 434), (669, 435, 668), (672, 431, 671), (432, 671, 431), (429, 430, 672), (426, 676, 425), (424, 425, 676), (421, 422, 679), (708, 404, 707), (709, 402, 708), (398, 399, 712), (397, 398, 712), (394, 395, 714), (392, 393, 716), (389, 390, 718), (384, 385, 723), (380, 381, 727), (375, 376, 732), (371, 372, 737), (367, 744, 366), (746, 365, 745), (363, 364, 747), (362, 363, 747), (360, 361, 748), (358, 359, 749), (356, 357, 750), (354, 355, 751), (754, 350, 753), (350, 754, 349), (347, 348, 755), (346, 347, 755), (344, 757, 343), (342, 343, 757), (340, 759, 339), (768, 334, 767), (780, 323, 779), (783, 320, 782), (318, 785, 317), (787, 315, 786), (789, 313, 788), (314, 788, 313), (792, 309, 791), (310, 791, 309), (307, 308, 792), (302, 303, 796), (299, 300, 799), (298, 299, 800), (283, 827, 282), (829, 280, 828), (279, 280, 829), (275, 276, 832), (272, 273, 834), (270, 271, 836), (267, 268, 838), (265, 266, 840), (263, 264, 842), (261, 262, 844), (259, 260, 846), (257, 258, 848), (255, 256, 850), (246, 863, 245), (867, 242, 866), (241, 242, 867), (239, 240, 867), (237, 238, 868), (235, 236, 869), (233, 234, 870), (231, 232, 871), (228, 229, 873), (226, 227, 874), (225, 226, 875), (222, 877, 221), (220, 221, 877), (219, 220, 878), (888, 212, 887), (896, 205, 895), (197, 904, 196), (907, 193, 906), (191, 909, 190), (188, 911, 187), (189, 910, 188), (184, 914, 183), (914, 184, 913), (916, 182, 915), (917, 180, 916), (919, 178, 918), (177, 920, 176), (161, 162, 946), (158, 159, 948), (155, 156, 950), (153, 154, 952), (150, 151, 954), (149, 150, 955), (145, 146, 959), (142, 143, 962), (139, 140, 965), (137, 138, 967), (133, 134, 972), (125, 126, 983), (988, 121, 987), (120, 121, 988), (118, 119, 988), (116, 117, 989), (114, 115, 990), (112, 113, 991), (110, 111, 992), (107, 108, 994), (105, 106, 995), (104, 105, 996), (101, 998, 100), (100, 998, 99), (98, 99, 998), (96, 97, 1000), (87, 1013, 86), (1026, 75, 1025), (73, 1028, 72), (70, 1031, 69), (1033, 67, 1032), (65, 1035, 64), (1035, 65, 1034), (61, 1038, 60), (60, 1038, 59), (1040, 58, 1039), (1043, 55, 1042), (1071, 38, 1070), (1070, 39, 1069), (36, 37, 1073), (34, 35, 1075), (31, 32, 1078), (28, 29, 1080), (26, 27, 1083), (23, 24, 1085), (1172, 19, 1171), (13, 17, 9), (14, 15, 16), (10, 11, 12), (7, 8, 1181), (5, 6, 1183), (2, 3, 1122), (1, 2, 1123), (1118, 1119, 1126), (1114, 1131, 1113), (1110, 1111, 1134), (1108, 1109, 1137), (1147, 1100, 1146), (1099, 1148, 1098), (1151, 1097, 1150), (1154, 1095, 1153), (1094, 1155, 1093), (1090, 1091, 1159), (1089, 1086, 1088), (1081, 1082, 27), (1073, 1074, 36), (1067, 43, 1066), (1062, 1063, 45), (1058, 1059, 47), (1054, 1055, 49), (1052, 51, 1051), (1046, 54, 1045), (1042, 56, 1041), (1036, 64, 1035), (75, 1026, 74), (80, 1021, 79), (83, 1018, 82), (86, 1014, 85), (88, 1011, 87), (1011, 88, 1010), (1009, 1010, 89), (1002, 1003, 94), (1001, 1002, 95), (984, 125, 983), (982, 983, 126), (975, 976, 131), (974, 975, 132), (969, 970, 136), (965, 966, 139), (960, 961, 144), (954, 955, 150), (948, 949, 158), (945, 164, 944), (940, 941, 166), (936, 937, 168), (932, 933, 170), (930, 172, 929), (175, 924, 174), (920, 921, 176), (908, 192, 907), (900, 201, 899), (207, 894, 206), (893, 208, 892), (211, 889, 210), (215, 884, 214), (881, 882, 216), (878, 879, 218), (861, 247, 860), (859, 249, 858), (858, 249, 857), (853, 854, 253), (846, 847, 259), (841, 842, 264), (835, 836, 271), (287, 288, 821), (819, 820, 288), (815, 816, 290), (810, 294, 809), (808, 295, 807), (804, 297, 803), (799, 800, 299), (793, 794, 306), (778, 325, 777), (329, 774, 328), (772, 331, 771), (770, 332, 769), (335, 767, 334), (339, 761, 338), (338, 762, 337), (334, 768, 333), (369, 742, 368), (739, 740, 370), (738, 739, 371), (733, 734, 375), (726, 727, 381), (725, 726, 382), (721, 722, 386), (713, 714, 396), (707, 405, 706), (704, 408, 703), (700, 701, 410), (696, 697, 412), (692, 693, 414), (689, 690, 416), (419, 684, 418), (680, 681, 420), (676, 677, 424), (658, 447, 657), (654, 451, 653), (453, 652, 452), (649, 455, 648), (458, 645, 457), (646, 457, 645), (641, 461, 640), (463, 639, 462), (639, 463, 638), (493, 621, 492), (621, 493, 620), (613, 614, 500), (609, 505, 608), (606, 607, 506), (592, 603, 511), (597, 601, 593), (597, 598, 600), (594, 596, 593), (589, 590, 514), (583, 584, 520), (580, 581, 523), (572, 1211, 571), (569, 1214, 568), (570, 1213, 569), (565, 1218, 564), (563, 1220, 562), (560, 561, 1222), (556, 557, 1226), (1234, 549, 1233), (549, 1234, 548), (542, 543, 1241), (1237, 1238, 545), (1189, 534, 1188), (533, 1190, 532), (529, 530, 1194), (523, 524, 580), (520, 521, 583), (516, 517, 587), (513, 514, 590), (507, 510, 506), (502, 503, 611), (494, 495, 619), (487, 626, 486), (629, 482, 628), (631, 478, 630), (474, 633, 473), (472, 634, 471), (466, 637, 465), (461, 641, 460), (657, 448, 656), (443, 662, 442), (666, 439, 665), (438, 666, 437), (434, 670, 433), (670, 434, 669), (428, 429, 673), (431, 672, 430), (423, 424, 677), (422, 423, 678), (404, 708, 403), (403, 708, 402), (396, 397, 713), (395, 396, 714), (390, 391, 718), (385, 386, 722), (381, 382, 726), (376, 377, 731), (365, 746, 364), (749, 359, 748), (751, 355, 750), (351, 753, 350), (349, 754, 348), (757, 344, 756), (762, 338, 761), (779, 324, 778), (786, 317, 785), (790, 312, 789), (313, 789, 312), (306, 307, 793), (309, 792, 308), (301, 302, 797), (300, 301, 798), (282, 828, 281), (281, 828, 280), (274, 275, 833), (273, 274, 834), (268, 269, 838), (264, 265, 841), (258, 259, 847), (253, 254, 852), (243, 866, 242), (238, 239, 868), (234, 235, 870), (230, 231, 872), (227, 228, 874), (877, 222, 876), (218, 219, 878), (905, 196, 904), (195, 906, 194), (909, 191, 908), (912, 187, 911), (185, 913, 184), (183, 915, 182), (178, 919, 177), (920, 177, 919), (948, 160, 947), (157, 158, 949), (156, 157, 950), (151, 152, 954), (146, 147, 958), (140, 141, 964), (131, 132, 975), (985, 124, 984), (122, 987, 121), (117, 118, 989), (113, 114, 991), (109, 110, 993), (106, 107, 995), (998, 101, 997), (97, 98, 999), (89, 90, 1008), (76, 1025, 75), (1029, 72, 1028), (69, 1032, 68), (66, 1034, 65), (63, 1036, 62), (1039, 59, 1038), (59, 1039, 58), (56, 1042, 55), (35, 36, 1074), (37, 38, 1072), (30, 31, 1079), (29, 30, 1080), (24, 25, 1085), (18, 9, 17), (14, 16, 13), (10, 12, 9), (6, 7, 1182), (3, 4, 1121), (0, 1125, 1119), (1111, 1112, 1133), (1148, 1099, 1147), (1097, 1151, 1096), (1155, 1094, 1154), (1085, 1086, 1089), (43, 1067, 42), (1060, 1061, 46), (1053, 50, 1052), (54, 1046, 53), (84, 1016, 83), (1015, 85, 1014), (1007, 1008, 90), (999, 1000, 97), (1005, 93, 1004), (128, 980, 127), (130, 978, 129), (971, 972, 134), (967, 968, 137), (963, 964, 141), (164, 945, 163), (938, 939, 167), (931, 171, 930), (925, 174, 924), (206, 895, 205), (886, 213, 885), (887, 213, 886), (884, 215, 883), (249, 859, 248), (856, 857, 250), (851, 852, 254), (849, 850, 256), (840, 841, 265), (825, 286, 824), (817, 818, 289), (294, 810, 293), (297, 804, 296), (330, 773, 329), (331, 772, 330), (764, 337, 763), (757, 758, 342), (333, 769, 332), (742, 369, 741), (735, 736, 373), (731, 732, 376), (729, 730, 378), (719, 720, 388), (705, 408, 704), (698, 699, 411), (691, 692, 415), (686, 418, 685), (451, 654, 450), (455, 649, 454), (647, 457, 646), (643, 459, 642), (650, 454, 649), (618, 619, 495), (493, 494, 620), (616, 617, 497), (505, 506, 608), (602, 592, 601), (597, 593, 596), (590, 591, 513), (581, 582, 522), (1211, 572, 1210), (1215, 568, 1214), (1221, 562, 1220), (558, 559, 1224), (545, 546, 1237), (548, 1235, 547), (1188, 534, 1187), (517, 518, 586), (506, 510, 606), (488, 626, 487), (630, 480, 629), (475, 633, 474), (464, 638, 463), (440, 665, 439), (436, 668, 435), (671, 432, 670), (420, 421, 680), (433, 670, 432), (710, 401, 709), (400, 711, 399), (393, 394, 715), (388, 389, 719), (386, 387, 721), (382, 383, 725), (366, 745, 365), (750, 357, 749), (352, 753, 351), (341, 342, 758), (788, 314, 787), (312, 790, 311), (791, 310, 790), (303, 304, 796), (830, 279, 829), (276, 277, 832), (271, 272, 835), (266, 267, 839), (866, 243, 865), (236, 237, 869), (229, 230, 873), (224, 876, 223), (192, 908, 191), (190, 910, 189), (180, 917, 179), (182, 916, 181), (179, 918, 178), (160, 948, 159), (154, 155, 951), (148, 149, 956), (144, 145, 960), (138, 139, 966), (987, 122, 986), (115, 116, 990), (108, 109, 994), (103, 997, 102), (71, 1030, 70), (68, 1032, 67), (67, 1033, 66), (64, 1036, 63), (57, 1041, 56), (1037, 62, 1036), (1071, 1072, 38), (32, 33, 1077), (27, 28, 1081), (22, 23, 1085), (9, 18, 1175), (17, 13, 16), (13, 9, 12), (4, 5, 1120), (1130, 1115, 1129), (1101, 1146, 1100), (1096, 1152, 1095), (1158, 1092, 1157), (42, 1068, 41), (1057, 48, 1056), (58, 1040, 57), (1019, 82, 1018), (88, 89, 1010), (981, 127, 980), (970, 971, 135), (165, 943, 164), (935, 169, 934), (181, 916, 180), (897, 204, 896), (212, 888, 211), (248, 860, 247), (850, 851, 255), (839, 840, 266), (286, 825, 285), (797, 798, 301), (775, 328, 774), (337, 764, 336), (743, 368, 742), (730, 731, 377), (408, 705, 407), (695, 413, 694), (679, 680, 421), (655, 450, 654), (637, 467, 636), (492, 621, 491), (611, 612, 502), (604, 511, 603), (592, 593, 601), (584, 585, 519), (573, 1210, 572), (568, 1215, 567), (1221, 1222, 561), (540, 541, 1243), (1192, 531, 1191), (514, 515, 589), (489, 625, 488), (632, 476, 631), (644, 459, 643), (668, 436, 667), (676, 426, 675), (402, 709, 401), (391, 392, 717), (745, 366, 744), (752, 353, 751), (336, 765, 335), (316, 786, 315), (305, 306, 794), (304, 305, 795), (278, 279, 830), (269, 270, 837), (244, 865, 243), (233, 871, 232), (217, 218, 879), (193, 907, 192), (186, 912, 185), (175, 176, 921), (161, 947, 160), (147, 148, 957), (123, 986, 122), (112, 992, 111), (95, 96, 1001), (1031, 70, 1030), (1047, 53, 1046), (39, 1070, 38), (25, 26, 1084), (1174, 18, 1173), (1146, 1101, 1145), (1095, 1154, 1094), (1034, 66, 1033), (81, 1020, 80), (1006, 92, 1005), (129, 979, 128), (913, 185, 912), (898, 203, 897), (891, 209, 890), (854, 855, 252), (838, 839, 267), (826, 285, 825), (795, 796, 304), (776, 327, 775), (765, 336, 764), (734, 735, 374), (678, 679, 422), (656, 449, 655), (617, 618, 496), (591, 592, 512), (585, 586, 518), (1210, 573, 1209), (1216, 567, 1215), (625, 489, 624), (457, 647, 456), (441, 664, 440), (427, 428, 674), (711, 400, 710), (746, 747, 364), (769, 333, 768), (785, 318, 784), (311, 790, 310), (278, 831, 277), (216, 217, 881), (906, 195, 905), (187, 912, 186), (152, 153, 953), (94, 95, 1002), (72, 1029, 71), (62, 1037, 61), (33, 34, 1076), (19, 1173, 18), (1102, 1145, 1101), (1093, 1156, 1092), (1032, 69, 1031), (1021, 80, 1020), (966, 967, 138), (911, 188, 910), (899, 202, 898), (845, 846, 260), (285, 826, 284), (794, 795, 305), (327, 776, 326), (723, 724, 384), (427, 675, 426), (449, 656, 448), (605, 511, 604), (586, 587, 517), (574, 1209, 573), (567, 1216, 566), (624, 490, 623), (454, 650, 453), (442, 663, 441), (387, 388, 720), (773, 330, 772), (784, 319, 783), (262, 263, 843), (215, 216, 882), (196, 905, 195), (143, 144, 961), (93, 1005, 92), (74, 1027, 73), (1182, 7, 1181), (1145, 1102, 1144), (1157, 1092, 1156), (1030, 71, 1029), (79, 1022, 78), (961, 962, 143), (194, 906, 193), (202, 899, 201), (844, 845, 261), (284, 826, 283), (315, 787, 314), (325, 778, 324), (722, 723, 385), (673, 674, 428), (447, 658, 446), (587, 588, 516), (1209, 574, 1208), (566, 1217, 565), (623, 490, 622), (653, 452, 652), (663, 442, 662), (383, 384, 724), (328, 775, 327), (320, 783, 319), (260, 261, 845), (213, 887, 212), (198, 903, 197), (141, 142, 963), (92, 1006, 91), (1027, 74, 1026), (1144, 1102, 1143), (1158, 1159, 1091), (1025, 76, 1024), (1023, 78, 1022), (958, 959, 146), (904, 197, 903), (877, 878, 220), (843, 844, 262), (827, 283, 826), (317, 786, 316), (324, 779, 323), (718, 719, 389), (672, 673, 429), (446, 659, 445), (577, 578, 526), (1219, 564, 1218), (450, 655, 449), (419, 420, 681), (379, 380, 728), (777, 326, 776), (321, 782, 320), (256, 257, 849), (889, 211, 888), (903, 198, 902), (136, 137, 968), (1007, 91, 1006), (77, 1024, 76), (1103, 1143, 1102), (1159, 1160, 1090), (1024, 77, 1023), (957, 958, 147), (199, 902, 198), (837, 838, 269), (319, 784, 318), (717, 718, 391), (437, 667, 436), (575, 1208, 574), (1222, 1223, 560), (660, 445, 659), (378, 379, 729), (323, 780, 322), (782, 321, 781), (252, 253, 854), (208, 893, 207), (135, 136, 970), (1016, 84, 1015), (1143, 1103, 1142), (1089, 1160, 1161), (953, 954, 152), (200, 901, 199), (833, 834, 274), (716, 717, 392), (439, 666, 438), (1208, 575, 1207), (1223, 1224, 559), (661, 444, 660), (374, 375, 734), (781, 322, 780), (895, 206, 894), (134, 135, 971), (1018, 83, 1017), (1104, 1142, 1103), (1089, 1161, 1162), (665, 440, 664), (576, 1207, 575), (1224, 1225, 558), (203, 898, 202), (1020, 81, 1019), (1142, 1104, 1141), (1089, 1162, 1163), (1207, 576, 1206), (1225, 1226, 557), (1141, 1105, 1140), (1089, 1163, 1164), (1206, 576, 1205), (1226, 1227, 556), (1106, 1140, 1105), (1089, 1164, 1165), (1205, 576, 1204), (555, 1227, 1228), (1139, 1140, 1106), (1089, 1165, 1166), (1204, 576, 1203), (555, 1228, 554), (1138, 1139, 1107), (1089, 1166, 21), (1203, 576, 1202), (1229, 554, 1228), (1137, 1138, 1108), (1085, 1089, 22), (577, 1202, 576), (554, 1229, 553), (1136, 1137, 1109), (22, 1089, 21), (1202, 577, 1201), (1230, 553, 1229), (1135, 1136, 1110), (1167, 21, 1166), (1201, 577, 526), (553, 1230, 552), (1134, 1135, 1110), (1168, 21, 1167), (578, 579, 525), (1231, 552, 1230), (1133, 1134, 1111), (21, 1168, 20), (552, 1231, 551), (1132, 1133, 1112), (1169, 20, 1168), (1232, 551, 1231), (1131, 1114, 1130), (1170, 20, 1169), (551, 1232, 550), (1115, 1130, 1114), (20, 1170, 19), (1235, 1236, 547), (1129, 1116, 1128), (1171, 19, 1170), (1236, 1237, 546), (1117, 1128, 1116), (1238, 1239, 544), (1128, 1117, 1127), (1239, 1240, 543), (1126, 1127, 1118), (1240, 1241, 543), (1125, 1126, 1119), (1241, 1242, 542), (1125, 0, 1124), (1242, 1243, 541), (1, 1124, 0), (1243, 1244, 540), (1123, 1124, 1), (1244, 1245, 540), (1122, 1123, 2), (539, 1245, 1246), (1121, 1122, 3), (539, 1246, 538), (1120, 1121, 4), (1247, 538, 1246), (1183, 1120, 5), (538, 1247, 537), (1182, 1183, 6), (1184, 537, 1247), (1181, 8, 1180), (1185, 537, 1184), (9, 1180, 8), (537, 1185, 536), (1180, 9, 1179), (1186, 536, 1185), (1179, 9, 1178), (536, 1186, 535), (1178, 9, 1177), (1187, 535, 1186), (1177, 9, 1176), (535, 1187, 534), (1176, 9, 1175), (1191, 532, 1190), (1174, 1175, 18), (532, 1191, 531), (1173, 19, 1172), (1193, 1194, 530), (1084, 1085, 25), (1194, 1195, 529), (1083, 1084, 26), (1195, 1196, 528), (1080, 1081, 28), (527, 1196, 1197), (1079, 1080, 30), (527, 1197, 1198), (1078, 1079, 31), (527, 1198, 1199), (1077, 1078, 32), (527, 1199, 1200), (1076, 1077, 33), (527, 1200, 1201), (1074, 1075, 35), (527, 1201, 526), (1072, 1073, 37), (524, 525, 579), (40, 1069, 39), (521, 522, 582), (1069, 41, 1068), (518, 519, 585), (1065, 44, 1064), (511, 512, 592), (45, 1063, 44), (606, 511, 605), (46, 1061, 45), (511, 606, 510), (47, 1059, 46), (505, 609, 504), (48, 1057, 47), (610, 504, 609), (48, 49, 1055), (501, 502, 612), (49, 50, 1054), (499, 500, 614), (1054, 50, 1053), (498, 499, 615), (51, 52, 1050), (495, 496, 618), (1049, 52, 1048), (491, 622, 490), (53, 1048, 52), (485, 627, 484), (1048, 53, 1047), (628, 484, 627), (78, 1023, 77), (483, 628, 482), (998, 999, 98), (481, 629, 480), (102, 997, 101), (479, 630, 478), (997, 103, 996), (477, 631, 476), (104, 996, 103), (476, 632, 475), (995, 996, 105), (633, 475, 632), (994, 995, 107), (634, 635, 471), (993, 994, 109), (469, 635, 636), (992, 993, 110), (469, 636, 468), (992, 112, 991), (468, 636, 467), (990, 991, 114), (445, 660, 444), (989, 990, 116), (444, 661, 443), (988, 989, 118), (685, 418, 684), (120, 988, 119), (418, 686, 417), (986, 123, 985), (687, 417, 686), (124, 985, 123), (416, 417, 688), (127, 981, 126), (415, 416, 690), (980, 128, 979), (414, 415, 692), (979, 129, 978), (413, 414, 693), (130, 131, 976), (413, 695, 412), (132, 133, 973), (411, 412, 697), (955, 956, 149), (410, 411, 699), (952, 953, 153), (409, 410, 701), (951, 952, 154), (703, 409, 702), (949, 950, 157), (706, 407, 705), (947, 161, 946), (407, 706, 406), (163, 946, 162), (405, 707, 404), (946, 163, 945), (401, 710, 400), (943, 165, 942), (711, 712, 399), (166, 941, 165), (712, 713, 397), (167, 939, 166), (715, 716, 393), (168, 937, 167), (377, 378, 730), (169, 935, 168), (373, 374, 735), (169, 170, 933), (372, 373, 736), (170, 171, 932), (370, 371, 739), (932, 171, 931), (369, 370, 740), (172, 173, 928), (368, 743, 367), (927, 173, 926), (362, 747, 361), (174, 926, 173), (748, 361, 747), (926, 174, 925), (360, 748, 359), (902, 199, 901), (358, 749, 357), (901, 200, 900), (356, 750, 355), (223, 876, 222), (354, 751, 353), (876, 224, 875), (353, 752, 352), (225, 875, 224), (753, 352, 752), (874, 875, 226), (754, 755, 348), (873, 874, 228), (346, 755, 756), (872, 873, 230), (346, 756, 345), (871, 872, 231), (345, 756, 344), (871, 233, 870), (322, 781, 321), (869, 870, 235), (297, 298, 801), (868, 869, 237), (805, 296, 804), (867, 868, 239), (806, 296, 805), (241, 867, 240), (811, 293, 810), (865, 244, 864), (812, 293, 811), (245, 864, 244), (293, 812, 292), (864, 245, 863), (813, 292, 812), (863, 246, 862), (292, 813, 291), (247, 862, 246), (814, 291, 813), (250, 251, 856), (290, 291, 815), (251, 252, 855), (289, 290, 817), (254, 255, 851), (823, 287, 822), (836, 837, 270), (824, 286, 823), (832, 833, 275), (828, 282, 827), (831, 832, 277)],
    'A': (-11.25, -103), 'B': (-10.266, -39.307),
    'w': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0004, 0.0019, 0.0029, 0.0044, 0.0061, 0.0079, 0.0065, 0.0054, 0.0045, 0.0039, 0.0039, 0.0043, 0.0054, 0.0069, 0.0081, 0.0095, 0.0115, 0.014, 0.0165, 0.019, 0.0211, 0.0232, 0.0253, 0.0277, 0.0302, 0.0328, 0.0352, 0.0378, 0.0398, 0.0419, 0.0439, 0.0459, 0.048, 0.05, 0.0508, 0.0513, 0.0521, 0.0526, 0.0531, 0.0538, 0.0544, 0.0549, 0.0555, 0.0562, 0.0566, 0.0575, 0.0603, 0.0632, 0.0653, 0.0672, 0.0691, 0.071, 0.0731, 0.0751, 0.0774, 0.0798, 0.082, 0.0845, 0.0869, 0.0891, 0.0917, 0.0941, 0.0965, 0.0989, 0.1019, 0.1048, 0.1079, 0.1108, 0.1138, 0.1168, 0.1198, 0.1228, 0.1258, 0.1287, 0.1318, 0.1346, 0.1374, 0.1406, 0.1435, 0.1465, 0.1494, 0.1524, 0.1554, 0.1583, 0.1607, 0.163, 0.1655, 0.1679, 0.1702, 0.1713, 0.1716, 0.1728, 0.1734, 0.1743, 0.1747, 0.1757, 0.1761, 0.1768, 0.1771, 0.1777, 0.1779, 0.1781, 0.1782, 0.1787, 0.179, 0.1795, 0.1796, 0.18, 0.18, 0.1805, 0.1806, 0.1812, 0.1823, 0.1844, 0.1868, 0.1891, 0.1914, 0.1944, 0.1974, 0.2005, 0.2032, 0.2062, 0.2091, 0.2122, 0.2151, 0.2181, 0.221, 0.2241, 0.227, 0.23, 0.233, 0.236, 0.2389, 0.2418, 0.2448, 0.2477, 0.2507, 0.2531, 0.2555, 0.2579, 0.2602, 0.2626, 0.2649, 0.2673, 0.2697, 0.2721, 0.2745, 0.2765, 0.2784, 0.2803, 0.2824, 0.2843, 0.2863, 0.2891, 0.292, 0.2928, 0.2933, 0.2941, 0.2946, 0.2951, 0.2958, 0.2964, 0.2969, 0.2975, 0.2982, 0.2986, 0.2995, 0.3025, 0.3052, 0.3073, 0.3092, 0.3111, 0.3134, 0.3158, 0.3182, 0.3206, 0.3231, 0.325, 0.3269, 0.329, 0.3314, 0.3336, 0.336, 0.3384, 0.3408, 0.3437, 0.3463, 0.3491, 0.3517, 0.3544, 0.3571, 0.3598, 0.3625, 0.3653, 0.368, 0.3707, 0.3737, 0.3767, 0.3797, 0.3826, 0.3854, 0.3884, 0.3914, 0.3944, 0.3973, 0.4002, 0.4032, 0.4062, 0.4091, 0.412, 0.4132, 0.4135, 0.4147, 0.4153, 0.4162, 0.4167, 0.4177, 0.418, 0.4189, 0.419, 0.4196, 0.4198, 0.4201, 0.4201, 0.4206, 0.4209, 0.4214, 0.4216, 0.4219, 0.4219, 0.4224, 0.4226, 0.4231, 0.4242, 0.4262, 0.4287, 0.4311, 0.4334, 0.4363, 0.4392, 0.4422, 0.4452, 0.4481, 0.4511, 0.4541, 0.4571, 0.46, 0.463, 0.4656, 0.4685, 0.471, 0.4737, 0.4764, 0.479, 0.4819, 0.4846, 0.4873, 0.4899, 0.4926, 0.495, 0.4974, 0.4997, 0.5021, 0.5045, 0.5064, 0.5087, 0.5104, 0.5128, 0.5151, 0.5175, 0.5199, 0.5222, 0.5243, 0.5262, 0.528, 0.531, 0.5339, 0.5347, 0.5352, 0.5359, 0.5365, 0.537, 0.5376, 0.5383, 0.5388, 0.5393, 0.5401, 0.5404, 0.5414, 0.5443, 0.5471, 0.5492, 0.5511, 0.553, 0.5554, 0.5579, 0.5601, 0.5626, 0.565, 0.5669, 0.5689, 0.571, 0.5733, 0.5757, 0.5781, 0.5805, 0.5827, 0.5856, 0.5883, 0.591, 0.5937, 0.5964, 0.5991, 0.6017, 0.6045, 0.6073, 0.61, 0.6127, 0.6157, 0.6186, 0.6217, 0.6246, 0.6274, 0.6302, 0.6334, 0.6364, 0.6393, 0.6423, 0.6453, 0.6482, 0.6511, 0.6541, 0.6553, 0.6556, 0.6568, 0.6573, 0.6583, 0.6587, 0.6598, 0.6601, 0.6609, 0.6611, 0.6617, 0.6618, 0.6621, 0.6621, 0.6626, 0.663, 0.6634, 0.6637, 0.664, 0.664, 0.6645, 0.6647, 0.6652, 0.6662, 0.6684, 0.6707, 0.673, 0.6756, 0.6785, 0.6814, 0.6844, 0.6871, 0.6901, 0.6931, 0.696, 0.699, 0.7019, 0.7049, 0.7078, 0.7103, 0.7131, 0.7158, 0.7185, 0.7211, 0.7238, 0.7265, 0.7291, 0.7319, 0.7346, 0.737, 0.7394, 0.7417, 0.7441, 0.7465, 0.7484, 0.7503, 0.7524, 0.7547, 0.7571, 0.7594, 0.7618, 0.7641, 0.766, 0.7681, 0.7699, 0.7729, 0.7757, 0.7766, 0.7771, 0.7777, 0.7783, 0.7788, 0.7794, 0.78, 0.7805, 0.781, 0.7818, 0.7823, 0.7831, 0.786, 0.789, 0.7909, 0.7928, 0.7945, 0.7973, 0.7994, 0.8018, 0.8043, 0.8067, 0.8087, 0.8106, 0.8127, 0.8151, 0.8175, 0.8198, 0.8221, 0.8246, 0.8274, 0.8301, 0.8329, 0.8355, 0.8383, 0.8408, 0.8436, 0.8464, 0.849, 0.8519, 0.8547, 0.8576, 0.8605, 0.8635, 0.8665, 0.8695, 0.8724, 0.8755, 0.8784, 0.8814, 0.8843, 0.8867, 0.8891, 0.8915, 0.8938, 0.8963, 0.8974, 0.8979, 0.8989, 0.8993, 0.9005, 0.9009, 0.9018, 0.9021, 0.9029, 0.9033, 0.9037, 0.9039, 0.9041, 0.9042, 0.9047, 0.9051, 0.9055, 0.9057, 0.9059, 0.906, 0.9065, 0.9068, 0.9074, 0.9082, 0.91, 0.9121, 0.9141, 0.9161, 0.9181, 0.9202, 0.9224, 0.9244, 0.9268, 0.9293, 0.9317, 0.9343, 0.9369, 0.9393, 0.9418, 0.9443, 0.9468, 0.9491, 0.9522, 0.9551, 0.9559, 0.9568, 0.9579, 0.9606, 0.9634, 0.9663, 0.969, 0.9718, 0.9746, 0.9775, 0.9803, 0.9831, 0.9858, 0.9886, 0.9914, 0.9941, 0.997, 0.9998, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0.998, 0.9954, 0.9927, 0.99, 0.9873, 0.9846, 0.9819, 0.9794, 0.9767, 0.9739, 0.9726, 0.9716, 0.9706, 0.9696, 0.9718, 0.974, 0.9761, 0.9753, 0.9743, 0.9735, 0.9727, 0.9701, 0.9673, 0.9644, 0.9618, 0.959, 0.9564, 0.9535, 0.9507, 0.9481, 0.9452, 0.9426, 0.94, 0.9373, 0.9346, 0.932, 0.9292, 0.9269, 0.9244, 0.9219, 0.9194, 0.9169, 0.9149, 0.9128, 0.9108, 0.9088, 0.9068, 0.9047, 0.9039, 0.9034, 0.9029, 0.9021, 0.9016, 0.901, 0.9002, 0.8997, 0.8992, 0.8986, 0.8979, 0.8973, 0.8943, 0.8913, 0.8895, 0.8875, 0.8854, 0.8835, 0.8816, 0.8795, 0.8771, 0.8748, 0.8724, 0.8699, 0.8676, 0.8652, 0.8628, 0.8604, 0.8581, 0.8557, 0.8527, 0.8497, 0.8467, 0.8437, 0.8407, 0.8377, 0.8347, 0.8316, 0.8286, 0.8257, 0.8227, 0.8198, 0.8168, 0.8138, 0.8108, 0.8078, 0.8049, 0.8019, 0.7989, 0.796, 0.7936, 0.7912, 0.7889, 0.7867, 0.7856, 0.785, 0.7847, 0.7844, 0.7844, 0.7842, 0.7838, 0.7834, 0.7831, 0.7827, 0.7827, 0.7823, 0.7821, 0.7817, 0.7813, 0.7805, 0.7803, 0.7794, 0.7788, 0.7778, 0.7773, 0.7763, 0.7758, 0.7744, 0.7715, 0.7686, 0.7657, 0.7629, 0.7599, 0.757, 0.7541, 0.7511, 0.7482, 0.7453, 0.7423, 0.7393, 0.7363, 0.7334, 0.7304, 0.7275, 0.7245, 0.7215, 0.7185, 0.7156, 0.7126, 0.7096, 0.7067, 0.7038, 0.7013, 0.699, 0.6966, 0.6942, 0.6918, 0.6894, 0.6871, 0.6847, 0.6824, 0.68, 0.6781, 0.6762, 0.6742, 0.6722, 0.6704, 0.6683, 0.6656, 0.6626, 0.6619, 0.6613, 0.6608, 0.66, 0.6597, 0.6589, 0.6582, 0.6578, 0.657, 0.6564, 0.6559, 0.6552, 0.6523, 0.6494, 0.6475, 0.6454, 0.6435, 0.6416, 0.6396, 0.6376, 0.6352, 0.6328, 0.6305, 0.6281, 0.6257, 0.6233, 0.621, 0.6186, 0.6161, 0.6138, 0.6108, 0.6078, 0.6048, 0.6018, 0.5988, 0.5958, 0.5928, 0.59, 0.587, 0.5839, 0.581, 0.578, 0.575, 0.572, 0.569, 0.5661, 0.5631, 0.5602, 0.5572, 0.5542, 0.5519, 0.5495, 0.5472, 0.545, 0.5439, 0.5434, 0.543, 0.5427, 0.5426, 0.5424, 0.5422, 0.5416, 0.5412, 0.5408, 0.5408, 0.5405, 0.5403, 0.5398, 0.5395, 0.5389, 0.5384, 0.5375, 0.537, 0.5359, 0.5356, 0.5344, 0.5339, 0.5327, 0.5298, 0.5268, 0.5239, 0.521, 0.518, 0.5151, 0.5121, 0.5092, 0.5062, 0.5033, 0.5003, 0.4975, 0.4945, 0.4915, 0.4885, 0.4856, 0.4826, 0.4796, 0.4767, 0.4736, 0.4707, 0.4677, 0.4647, 0.4617, 0.4594, 0.457, 0.4546, 0.4522, 0.4498, 0.4475, 0.4451, 0.4428, 0.4404, 0.438, 0.4361, 0.434, 0.4321, 0.4303, 0.4282, 0.4263, 0.4234, 0.4206, 0.4198, 0.4191, 0.4185, 0.4181, 0.4176, 0.4168, 0.4161, 0.4156, 0.4152, 0.4145, 0.4138, 0.4133, 0.4103, 0.4074, 0.4055, 0.4034, 0.4015, 0.3996, 0.3975, 0.3956, 0.3932, 0.3909, 0.3885, 0.3861, 0.3837, 0.3813, 0.379, 0.3766, 0.3742, 0.3718, 0.3688, 0.3658, 0.3628, 0.3598, 0.3568, 0.3538, 0.351, 0.348, 0.345, 0.342, 0.3391, 0.3361, 0.3331, 0.3301, 0.3272, 0.3242, 0.3212, 0.3183, 0.3153, 0.3124, 0.31, 0.3077, 0.3053, 0.3032, 0.3021, 0.3015, 0.3012, 0.3009, 0.3008, 0.3005, 0.3003, 0.2996, 0.2994, 0.299, 0.2989, 0.2987, 0.2985, 0.2979, 0.2976, 0.297, 0.2965, 0.2956, 0.2952, 0.2941, 0.2937, 0.2925, 0.292, 0.2908, 0.2878, 0.2849, 0.282, 0.2791, 0.2761, 0.2732, 0.2703, 0.2675, 0.2645, 0.2615, 0.2585, 0.2556, 0.2526, 0.2496, 0.247, 0.2442, 0.2416, 0.2388, 0.2361, 0.2334, 0.2307, 0.228, 0.2253, 0.2227, 0.2198, 0.2174, 0.215, 0.2127, 0.2103, 0.2079, 0.206, 0.2041, 0.202, 0.1997, 0.1973, 0.1949, 0.1926, 0.1902, 0.1883, 0.1864, 0.1844, 0.1816, 0.1786, 0.1779, 0.1774, 0.1768, 0.176, 0.1757, 0.1749, 0.1743, 0.1738, 0.173, 0.1725, 0.1719, 0.1712, 0.1684, 0.1655, 0.1635, 0.1615, 0.1595, 0.1572, 0.1549, 0.1525, 0.1501, 0.1477, 0.1457, 0.1437, 0.1418, 0.1394, 0.137, 0.1347, 0.1322, 0.1298, 0.1272, 0.1245, 0.1216, 0.119, 0.1162, 0.1136, 0.1109, 0.1082, 0.1055, 0.1028, 0.0999, 0.0971, 0.0941, 0.0912, 0.0881, 0.0852, 0.0822, 0.0793, 0.0763, 0.0733, 0.0704, 0.068, 0.0657, 0.0632, 0.0612, 0.0601, 0.0595, 0.0592, 0.0589, 0.0588, 0.0585, 0.0582, 0.0576, 0.0575, 0.0571, 0.0569, 0.0567, 0.0565, 0.0559, 0.0556, 0.0549, 0.0545, 0.0536, 0.0532, 0.0522, 0.0517, 0.0505, 0.05, 0.0488, 0.0468, 0.0447, 0.0427, 0.0406, 0.0385, 0.0365, 0.0345, 0.0324, 0.0304, 0.0278, 0.0253, 0.0228, 0.0203, 0.018, 0.0154, 0.0129, 0.0104, 0.0079, 0.0051, 0.0032, 0.0019, 0.0006, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
}
SEARVEER = {
    'y': (-7.5, 7.5), 'loops': [351, 64],
    'V': [(71.5, -108), (72.067, -108), (72.633, -108), (73.2, -108), (73.767, -108), (74.333, -108), (74.9, -108), (75.467, -108), (76.033, -108), (76.6, -108), (77.167, -108), (77.733, -108), (78.3, -108), (78.867, -108), (79.433, -108), (80, -108), (80, -107.4), (80, -106.8), (80, -106.2), (80, -105.6), (80, -105), (80, -104.4), (80, -103.8), (80, -103.2), (80, -102.6), (80, -102), (80, -101.4), (80, -100.8), (80, -100.2), (80, -99.6), (80, -99), (79.433, -99), (78.867, -99), (78.3, -99), (77.733, -99), (77.167, -99), (76.6, -99), (76.6, -98.4), (76.6, -97.8), (76.6, -97.2), (76.6, -96.6), (76.6, -96), (76.6, -95.4), (76.6, -94.8), (76.6, -94.2), (76.6, -93.6), (76.6, -93), (76.6, -92.4), (76.6, -91.8), (76.6, -91.2), (76.6, -90.6), (76.6, -90), (76.601, -89.4), (76.601, -88.8), (76.601, -88.2), (76.601, -87.6), (76.601, -87), (76.601, -86.4), (76.601, -85.8), (76.601, -85.2), (76.601, -84.6), (76.601, -84), (76.572, -83.537), (76.479, -83.042), (76.322, -82.564), (76.104, -82.11), (75.828, -81.688), (75.5, -81.307), (75.125, -80.971), (74.709, -80.687), (74.188, -80.429), (73.785, -80.293), (73.293, -80.189), (72.712, -80.151), (72.288, -80.179), (71.793, -80.272), (71.315, -80.429), (70.861, -80.647), (70.377, -80.97), (70.058, -81.251), (69.722, -81.626), (69.399, -82.109), (69.181, -82.563), (69.024, -83.041), (68.93, -83.536), (68.901, -84), (68.901, -84.585), (68.901, -85.17), (68.901, -85.756), (68.901, -86.341), (68.901, -86.927), (68.901, -87.512), (68.901, -88.098), (68.901, -88.683), (68.901, -89.268), (68.901, -89.854), (68.901, -90.439), (68.9, -91.025), (68.9, -91.61), (68.9, -92.196), (68.9, -92.781), (68.9, -93.366), (68.9, -93.952), (68.9, -94.537), (68.9, -95.123), (68.9, -95.708), (68.9, -96.294), (68.9, -96.879), (68.9, -97.464), (68.9, -98.05), (68.9, -98.635), (68.9, -99.221), (68.9, -99.806), (68.899, -100.392), (68.899, -100.977), (68.874, -101.368), (68.801, -101.734), (68.681, -102.086), (68.516, -102.42), (68.309, -102.73), (68.064, -103.01), (67.784, -103.256), (67.474, -103.462), (67.14, -103.627), (66.787, -103.747), (66.422, -103.819), (66.05, -103.844), (65.679, -103.819), (65.314, -103.747), (64.961, -103.627), (64.627, -103.462), (64.318, -103.255), (64.038, -103.01), (63.792, -102.73), (63.585, -102.42), (63.421, -102.086), (63.301, -101.734), (63.228, -101.368), (63.203, -100.977), (63.203, -100.379), (63.203, -99.78), (63.203, -99.181), (63.203, -98.583), (63.203, -97.984), (63.202, -97.385), (63.202, -96.786), (63.202, -96.188), (63.202, -95.589), (63.202, -94.99), (63.202, -94.392), (63.202, -93.793), (63.202, -93.194), (63.202, -92.596), (63.202, -91.997), (63.202, -91.398), (63.202, -90.8), (63.202, -90.201), (63.202, -89.602), (63.201, -89.003), (63.201, -88.405), (63.201, -87.806), (63.201, -87.207), (63.201, -86.609), (63.201, -86.01), (63.201, -85.411), (63.201, -84.813), (63.201, -84.214), (63.201, -83.615), (63.201, -83.017), (63.201, -82.418), (63.201, -81.819), (63.201, -81.22), (63.2, -80.622), (63.2, -80.023), (63.2, -79.424), (63.2, -78.826), (63.2, -78.227), (63.2, -77.628), (63.2, -77.03), (63.154, -76.8), (63.024, -76.605), (62.829, -76.475), (62.6, -76.43), (62.37, -76.476), (62.176, -76.606), (62.046, -76.8), (62, -77.03), (62, -77.629), (62, -78.228), (62, -78.827), (62, -79.427), (62, -80.026), (62, -80.625), (62.001, -81.224), (62.001, -81.823), (62.001, -82.423), (62.001, -83.022), (62.001, -83.621), (62.001, -84.22), (62.001, -84.819), (62.001, -85.418), (62.001, -86.018), (62.001, -86.617), (62.001, -87.216), (62.001, -87.815), (62.001, -88.414), (62.001, -89.013), (62.002, -89.613), (62.002, -90.212), (62.002, -90.811), (62.002, -91.41), (62.002, -92.009), (62.002, -92.608), (62.002, -93.208), (62.002, -93.807), (62.002, -94.406), (62.002, -95.005), (62.002, -95.604), (62.002, -96.203), (62.002, -96.803), (62.002, -97.402), (62.003, -98.001), (62.003, -98.6), (62.003, -99.199), (62.003, -99.798), (62.003, -100.398), (62.003, -100.997), (62.034, -101.486), (62.132, -102.006), (62.297, -102.509), (62.526, -102.986), (62.695, -103.239), (62.864, -103.491), (63.217, -103.886), (63.618, -104.231), (64.061, -104.521), (64.538, -104.75), (65.041, -104.916), (65.561, -105.014), (66.09, -105.044), (66.617, -105.004), (67.136, -104.896), (67.635, -104.721), (68.108, -104.482), (68.545, -104.184), (68.94, -103.831), (69.285, -103.43), (69.575, -102.987), (69.805, -102.51), (69.97, -102.007), (70.069, -101.486), (70.099, -100.997), (70.099, -100.411), (70.1, -99.826), (70.1, -99.241), (70.1, -98.655), (70.1, -98.07), (70.1, -97.484), (70.1, -96.899), (70.1, -96.313), (70.1, -95.728), (70.1, -95.143), (70.1, -94.557), (70.1, -93.972), (70.1, -93.386), (70.1, -92.801), (70.1, -92.215), (70.1, -91.63), (70.1, -91.044), (70.101, -90.459), (70.101, -89.874), (70.101, -89.288), (70.101, -88.703), (70.101, -88.117), (70.101, -87.532), (70.101, -86.946), (70.101, -86.361), (70.101, -85.776), (70.101, -85.19), (70.101, -84.605), (70.101, -84.019), (70.125, -83.654), (70.193, -83.314), (70.304, -82.986), (70.457, -82.675), (70.65, -82.387), (70.878, -82.127), (71.139, -81.899), (71.427, -81.706), (71.738, -81.553), (72.066, -81.442), (72.405, -81.374), (72.751, -81.351), (73.097, -81.374), (73.437, -81.442), (73.765, -81.553), (74.075, -81.706), (74.363, -81.899), (74.624, -82.127), (74.852, -82.388), (75.045, -82.676), (75.198, -82.987), (75.309, -83.315), (75.377, -83.654), (75.401, -84.02), (75.401, -84.619), (75.401, -85.218), (75.401, -85.817), (75.401, -86.417), (75.401, -87.016), (75.401, -87.615), (75.401, -88.214), (75.401, -88.813), (75.401, -89.413), (75.4, -90.012), (75.4, -90.611), (75.4, -91.21), (75.4, -91.81), (75.4, -92.409), (75.4, -93.008), (75.4, -93.607), (75.4, -94.206), (75.4, -94.806), (75.4, -95.405), (75.4, -96.004), (75.4, -96.603), (75.4, -97.202), (75.4, -97.802), (75.4, -98.401), (75.4, -99), (74.843, -99), (74.286, -99), (73.729, -99), (73.171, -99), (72.614, -99), (72.057, -99), (71.5, -99), (71.5, -99.6), (71.5, -100.2), (71.5, -100.8), (71.5, -101.4), (71.5, -102), (71.5, -102.6), (71.5, -103.2), (71.5, -103.8), (71.5, -104.4), (71.5, -105), (71.5, -105.6), (71.5, -106.2), (71.5, -106.8), (71.5, -107.4), (77.877, -103.185), (77.897, -103.395), (77.897, -103.605), (77.877, -103.815), (77.836, -104.022), (77.774, -104.224), (77.694, -104.419), (77.594, -104.605), (77.477, -104.781), (77.343, -104.944), (77.194, -105.093), (77.031, -105.227), (76.855, -105.344), (76.669, -105.444), (76.474, -105.524), (76.272, -105.586), (76.065, -105.627), (75.855, -105.647), (75.645, -105.647), (75.435, -105.627), (75.228, -105.586), (75.026, -105.524), (74.831, -105.444), (74.645, -105.344), (74.469, -105.227), (74.306, -105.093), (74.157, -104.944), (74.023, -104.781), (73.906, -104.605), (73.806, -104.419), (73.726, -104.224), (73.664, -104.022), (73.623, -103.815), (73.603, -103.605), (73.603, -103.395), (73.623, -103.185), (73.664, -102.978), (73.726, -102.776), (73.806, -102.581), (73.906, -102.395), (74.023, -102.219), (74.157, -102.056), (74.306, -101.907), (74.469, -101.773), (74.645, -101.656), (74.831, -101.556), (75.026, -101.476), (75.228, -101.414), (75.435, -101.373), (75.645, -101.353), (75.855, -101.353), (76.065, -101.373), (76.272, -101.414), (76.474, -101.476), (76.669, -101.556), (76.855, -101.656), (77.031, -101.773), (77.194, -101.907), (77.343, -102.056), (77.477, -102.219), (77.594, -102.395), (77.694, -102.581), (77.774, -102.776), (77.836, -102.978)],
    'T': [(335, 336, 337), (320, 321, 44), (309, 310, 55), (104, 262, 103), (106, 260, 105), (109, 257, 108), (254, 112, 253), (114, 252, 113), (115, 250, 114), (120, 245, 119), (245, 120, 244), (244, 121, 243), (242, 243, 122), (128, 237, 127), (237, 128, 236), (236, 129, 235), (234, 235, 130), (231, 232, 133), (229, 230, 135), (227, 228, 137), (225, 226, 138), (222, 223, 141), (219, 220, 144), (217, 218, 146), (154, 210, 153), (157, 207, 156), (207, 157, 206), (158, 206, 157), (162, 202, 161), (163, 201, 162), (199, 200, 164), (197, 198, 166), (195, 196, 168), (191, 192, 172), (189, 190, 174), (187, 188, 176), (184, 186, 178), (184, 185, 186), (182, 183, 181), (180, 181, 178), (178, 179, 180), (175, 176, 188), (172, 173, 191), (169, 170, 194), (167, 168, 196), (164, 165, 199), (206, 158, 205), (209, 155, 208), (212, 152, 211), (151, 213, 150), (149, 215, 148), (146, 147, 217), (144, 145, 219), (141, 142, 222), (138, 139, 225), (99, 267, 98), (98, 268, 97), (270, 96, 269), (95, 271, 94), (94, 272, 93), (274, 92, 273), (91, 275, 90), (90, 276, 89), (278, 88, 277), (87, 279, 86), (86, 280, 85), (84, 85, 280), (283, 82, 282), (80, 81, 285), (78, 79, 287), (76, 77, 289), (74, 75, 291), (72, 73, 292), (70, 71, 294), (68, 69, 297), (66, 67, 299), (64, 65, 301), (62, 63, 303), (60, 61, 304), (48, 49, 316), (29, 30, 31), (14, 15, 16), (380, 346, 379), (381, 346, 380), (350, 0, 1), (335, 337, 334), (319, 320, 45), (308, 309, 56), (262, 104, 261), (260, 106, 259), (257, 109, 256), (113, 253, 112), (252, 114, 251), (251, 114, 250), (246, 119, 245), (121, 244, 120), (238, 127, 237), (129, 236, 128), (233, 132, 232), (228, 229, 136), (224, 225, 139), (221, 222, 142), (216, 217, 147), (210, 154, 209), (161, 203, 160), (194, 195, 169), (186, 187, 177), (183, 184, 181), (177, 178, 186), (174, 175, 189), (171, 172, 192), (166, 167, 197), (201, 163, 200), (156, 208, 155), (153, 211, 152), (152, 212, 151), (150, 214, 149), (216, 148, 215), (143, 144, 220), (140, 141, 223), (97, 269, 96), (271, 95, 270), (93, 273, 92), (275, 91, 274), (89, 277, 88), (279, 87, 278), (280, 86, 279), (284, 81, 283), (77, 78, 288), (292, 73, 291), (69, 70, 295), (65, 66, 300), (61, 62, 304), (49, 50, 315), (29, 31, 32), (14, 16, 13), (347, 379, 346), (346, 381, 345), (350, 1, 2), (338, 334, 337), (318, 319, 46), (307, 308, 57), (105, 261, 104), (107, 259, 106), (110, 256, 109), (253, 113, 252), (119, 246, 118), (127, 238, 126), (226, 227, 138), (223, 224, 140), (218, 219, 145), (155, 209, 154), (204, 160, 203), (197, 167, 196), (188, 189, 175), (184, 178, 181), (173, 174, 190), (168, 169, 195), (214, 150, 213), (145, 146, 218), (272, 94, 271), (276, 90, 275), (88, 278, 87), (79, 80, 286), (71, 72, 294), (63, 64, 302), (50, 51, 314), (29, 32, 28), (17, 13, 16), (379, 347, 378), (382, 345, 381), (349, 350, 2), (339, 333, 338), (317, 318, 47), (306, 307, 58), (261, 105, 260), (256, 110, 255), (112, 254, 111), (134, 135, 230), (160, 204, 159), (199, 165, 198), (190, 191, 173), (176, 177, 187), (165, 166, 198), (215, 149, 214), (142, 143, 221), (96, 270, 95), (92, 274, 91), (277, 89, 276), (59, 60, 305), (51, 52, 313), (33, 28, 32), (13, 17, 12), (2, 3, 349), (383, 345, 382), (348, 349, 3), (393, 339, 392), (316, 317, 48), (305, 306, 59), (259, 107, 258), (111, 255, 110), (255, 111, 254), (220, 221, 143), (205, 159, 204), (164, 200, 163), (193, 171, 192), (171, 193, 170), (273, 93, 272), (58, 59, 306), (52, 53, 312), (28, 33, 27), (18, 19, 360), (378, 347, 377), (345, 383, 344), (392, 340, 391), (315, 316, 49), (304, 305, 60), (108, 258, 107), (258, 108, 257), (202, 162, 201), (193, 194, 170), (269, 97, 268), (57, 58, 307), (53, 54, 311), (27, 409, 26), (19, 20, 358), (348, 377, 347), (384, 344, 383), (341, 390, 340), (314, 315, 50), (263, 103, 262), (203, 161, 202), (268, 98, 267), (56, 57, 308), (54, 55, 310), (410, 26, 409), (20, 21, 356), (377, 348, 376), (344, 384, 343), (389, 341, 388), (313, 314, 51), (103, 263, 102), (159, 205, 158), (281, 84, 280), (55, 56, 309), (411, 26, 410), (21, 22, 354), (3, 376, 348), (385, 343, 384), (388, 342, 387), (312, 313, 52), (264, 102, 263), (208, 156, 207), (47, 48, 317), (25, 26, 411), (22, 23, 353), (376, 3, 375), (386, 343, 385), (342, 388, 341), (311, 312, 53), (102, 264, 101), (211, 153, 210), (46, 47, 318), (412, 25, 411), (23, 24, 351), (4, 375, 3), (343, 386, 342), (387, 342, 386), (265, 101, 264), (213, 151, 212), (45, 46, 319), (24, 25, 413), (375, 4, 374), (390, 341, 389), (148, 216, 147), (44, 45, 320), (5, 374, 4), (391, 340, 390), (139, 140, 224), (43, 44, 321), (374, 5, 373), (340, 392, 339), (137, 138, 227), (42, 43, 322), (373, 5, 372), (334, 338, 333), (136, 137, 228), (41, 42, 323), (6, 372, 5), (393, 333, 339), (135, 136, 229), (40, 41, 324), (372, 6, 371), (394, 333, 393), (231, 134, 230), (371, 6, 370), (333, 394, 332), (134, 231, 133), (7, 370, 6), (395, 332, 394), (132, 133, 232), (370, 7, 369), (332, 395, 331), (132, 233, 131), (369, 7, 368), (396, 331, 395), (234, 131, 233), (8, 368, 7), (397, 331, 396), (130, 131, 234), (368, 8, 367), (331, 397, 330), (129, 130, 235), (9, 367, 8), (398, 330, 397), (239, 126, 238), (367, 9, 366), (399, 330, 398), (126, 239, 125), (366, 9, 365), (330, 399, 329), (240, 125, 239), (10, 365, 9), (400, 329, 399), (125, 240, 124), (365, 10, 364), (401, 329, 400), (241, 124, 240), (364, 10, 363), (329, 401, 36), (124, 241, 123), (11, 363, 10), (402, 36, 401), (242, 123, 241), (363, 11, 362), (403, 36, 402), (122, 123, 242), (12, 362, 11), (404, 36, 403), (121, 122, 243), (362, 12, 361), (36, 404, 35), (247, 118, 246), (360, 361, 18), (405, 35, 404), (118, 247, 117), (12, 18, 361), (328, 329, 36), (248, 117, 247), (359, 360, 19), (406, 35, 405), (117, 248, 116), (18, 12, 17), (327, 328, 37), (249, 116, 248), (358, 359, 19), (326, 327, 38), (116, 249, 115), (357, 358, 20), (35, 406, 34), (250, 115, 249), (356, 357, 20), (325, 326, 39), (101, 265, 100), (355, 356, 21), (407, 34, 406), (266, 100, 265), (354, 355, 21), (324, 325, 40), (100, 266, 99), (353, 354, 22), (323, 324, 41), (267, 99, 266), (352, 353, 23), (34, 407, 33), (84, 281, 83), (351, 352, 23), (408, 33, 407), (282, 83, 281), (414, 351, 24), (33, 408, 27), (83, 282, 82), (413, 414, 24), (82, 283, 81), (412, 413, 25), (284, 285, 81), (409, 27, 408), (285, 286, 80), (36, 37, 328), (286, 287, 79), (37, 38, 327), (287, 288, 78), (38, 39, 326), (288, 289, 77), (39, 40, 325), (76, 289, 290), (322, 323, 42), (76, 290, 75), (321, 322, 43), (291, 75, 290), (310, 311, 54), (74, 291, 73), (303, 304, 62), (293, 72, 292), (302, 303, 63), (293, 294, 72), (301, 302, 64), (294, 295, 70), (300, 301, 65), (295, 296, 69), (299, 300, 66), (296, 297, 69), (298, 299, 67), (68, 297, 298), (68, 298, 67)],
    'c0': (76.025, -98.6188), 'ds': 0.25037,
    'phi': [1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5484, 1.5274, 1.5611, 1.6125, 1.6753, 1.7708, 1.8651, 1.9255, 1.994, 2.0708, 2.1071, 2.1525, 2.2325, 2.3081, 2.3827, 2.5077, 2.6112, 2.6962, 2.772, 2.8505, 2.8981, 2.9332, 2.9995, 3.0715, 3.1466, 3.2639, 3.3792, 3.4669, 3.5364, 3.6173, 3.6858, 3.7463, 3.8178, 3.889, 3.9596, 4.0357, 4.106, 4.1911, 4.2662, 4.35, 4.4465, 4.523, 4.6048, 4.6633, 4.6962, 4.7104, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.704, 4.6871, 4.6763, 4.6628, 4.6716, 4.6871, 4.6991, 4.7114, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7124, 4.7513, 4.769, 4.7458, 4.7059, 4.6333, 4.5264, 4.4345, 4.3485, 4.2754, 4.2032, 4.1494, 4.1217, 4.0784, 4.0063, 3.9314, 3.8307, 3.7166, 3.617, 3.5425, 3.4762, 3.4091, 3.3502, 3.3353, 3.2716, 3.2067, 3.1367, 3.0366, 2.9192, 2.831, 2.7464, 2.6704, 2.6105, 2.5611, 2.4897, 2.4472, 2.3864, 2.3343, 2.2658, 2.1475, 2.0722, 1.9874, 1.8957, 1.8374, 1.7477, 1.6647, 1.6081, 1.5751, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5725, 1.5715, 1.5684, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5669, 1.567, 1.5707, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5677, 1.5708, 1.5731, 1.5716, 1.5708, 1.5692, 1.5668, 1.5702, 1.5738, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5677, 1.5708, 1.5725, 1.5747, 1.577, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5708, 1.5709, 1.573, 1.5708, 1.5777, 1.5912, 1.5939, 1.6002, 1.5861],
    'k': [-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 3, 5, 8, 10, 12, 15, 17, 20, 22, 24, 27, 29, 32, 34, 36, 39, 41, 44, 46, 48, 51, 53, 56, 58, 59, 61, 63, 65, 66, 68, 70, 71, 73, 75, 77, 79, 80, 82, 83, 85, 87, 88, 90, 92, 94, 95, 97, 99, 101, 103, 106, 108, 110, 113, 115, 117, 120, 122, 124, 127, 129, 131, 134, 136, 138, 141, 143, 145, 148, 150, 152, 155, 157, 159, 162, 164, 166, 168, 170, 172, 174, 175, 177, 179, 181, 183, 185, 186, 188, 190, 192, 194, 196, 197, 199, 201, 203, 204, 206, 208, 210, 212, 215, 217, 219, 222, 224, 227, 229, 231, 234, 236, 239, 241, 243, 246, 248, 251, 253, 255, 258, 260, 263, 265, 267, 270, 272, 274, 277, 279, 282, 284, 286, 289, 291, 294, 296, 298, 301, 303, 305, 306, 307, 307, 307, 307, 307, 307, 306, 303, 301, 298, 296, 294, 291, 289, 286, 284, 282, 279, 277, 274, 272, 270, 267, 265, 262, 260, 258, 255, 253, 251, 248, 246, 243, 241, 239, 236, 234, 231, 229, 227, 224, 222, 219, 217, 215, 212, 210, 208, 206, 205, 203, 202, 201, 199, 197, 195, 193, 192, 190, 188, 186, 184, 183, 181, 179, 177, 175, 174, 172, 170, 168, 167, 164, 162, 159, 157, 155, 152, 150, 148, 145, 143, 141, 138, 136, 134, 131, 129, 127, 124, 122, 120, 117, 115, 113, 110, 108, 106, 103, 101, 99, 97, 95, 94, 92, 90, 88, 87, 85, 84, 82, 80, 78, 77, 75, 73, 72, 70, 68, 66, 65, 63, 61, 60, 58, 55, 53, 51, 48, 46, 43, 41, 39, 36, 34, 31, 29, 27, 24, 22, 20, 17, 15, 12, 10, 8, 5, 3, 0, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1],
    'a': [0.294, -0.144, 0.287, -0.112, 0.261, -0.107, 0.341, 0.005, 0.3, -0.016, -9.381, -9.381, -9.381, -9.381, -9.381, -9.381, -8.781, -8.181, -7.581, -6.981, -6.381, -5.781, -5.181, -4.581, -3.981, -3.381, -2.781, -2.181, -1.581, -0.981, -0.381, -0.381, -0.381, -0.381, -0.381, -0.381, -0.381, 0.219, 0.068, 0.167, 0.016, 0.115, 0.214, 0.063, 0.162, 0.011, 0.11, 0.21, 0.059, 0.158, 0.007, 0.106, 0.205, 0.054, 0.153, 0.002, 0.101, 0.201, 0.049, 0.149, 0.022, 0.074, 0.253, 0.147, 0.073, 0.007, 0.232, 0.141, 0.028, 0.222, 0.209, 0.056, -0.003, -0.01, 0.097, -0.019, 0.193, 0.105, 0.104, 0.234, 0.145, 0.13, 0.035, 0.229, 0.134, 0.041, 0.115, 0.2, 0.034, 0.119, 0.204, 0.038, 0.123, 0.207, 0.042, 0.126, 0.211, 0.045, 0.13, 0.215, 0.049, 0.134, 0.218, 0.058, 0.16, 0.247, 0.058, 0.142, 0.227, 0.061, 0.146, 0.23, 0.065, 0.127, 0.214, 0.175, 0.171, 0.14, 0.086, 0.225, 0.165, 0.145, 0.152, 0.109, 0.055, 0.185, 0.133, 0.109, 0.11, 0.08, 0.015, 0.179, 0.11, 0.053, 0.043, 0.217, 0.181, 0.156, 0.1, 0.2, 0.048, 0.146, 0.244, 0.091, 0.189, 0.037, 0.135, 0.232, 0.08, 0.178, 0.026, 0.124, 0.224, 0.069, 0.167, 0.015, 0.113, 0.211, 0.058, 0.156, 0.004, 0.102, 0.199, 0.047, 0.145, 0.244, 0.089, 0.188, 0.036, 0.134, 0.232, 0.08, 0.175, 0.025, 0.123, 0.221, 0.067, 0.162, 0.251, 0.228, 0.182, 0.315, 0.364, 0.322, 0.194, 0.002, 0.032, 0.17, 0.069, 0.219, 0.121, 0.022, 0.177, 0.076, 0.228, 0.129, 0.031, 0.183, 0.086, 0.235, 0.138, 0.04, 0.191, 0.093, 0.245, 0.147, 0.048, 0.2, 0.102, 0.003, 0.155, 0.057, 0.206, 0.11, 0.012, 0.164, 0.065, 0.218, 0.119, 0.02, 0.172, 0.074, 0.226, 0.128, 0.029, 0.181, 0.085, 0.151, 0.226, -0.019, 0.056, 0.046, 0.062, 0.107, 0.143, 0.189, 0.242, 0.013, 0.101, 0.172, 0.222, 0.239, 0, 0.055, 0.148, 0.221, 0.262, 0, 0.048, 0.113, 0.198, 0, 0.193, 0.084, 0.25, 0.165, 0.081, 0.246, 0.162, 0.076, 0.217, 0.136, 0.068, 0.238, 0.153, 0.069, 0.234, 0.15, 0.065, 0.231, 0.146, 0.061, 0.227, 0.142, 0.058, 0.223, 0.139, 0.054, 0.22, 0.135, 0.041, 0.123, 0.185, 0.032, 0.094, 0.158, 0.228, 0.091, 0.169, 0.033, 0.097, 0.126, 0.161, 0.022, 0.117, 0.197, 0.055, 0.093, 0.123, 0.184, 0.061, 0.149, 0.225, 0.071, 0.104, 0.215, 0.131, 0.032, 0.184, 0.086, 0.238, 0.139, 0.041, 0.193, 0.094, 0.246, 0.148, 0.049, 0.201, 0.103, 0.004, 0.156, 0.058, 0.21, 0.111, 0.013, 0.165, 0.066, 0.218, -0.381, -0.381, -0.381, -0.381, -0.381, 0.009, 0.009, 0.009, 0.109, 0.208, 0.124, -0.001, 0.127, 0.264, -0.044, 0.055, 0.168, -0.062, -0.094, 0.362, 0.233, -0.088, -4.566, -4.776, -4.987, -5.197, -5.404, -5.606, -5.8, -5.987, -6.162, -6.325, -6.474, -6.608, -6.725, -6.825, -6.906, -6.967, -7.008, -7.029, -7.029, 0.49, -0.203, -0.158, -0.133, -0.129, -0.146, -0.184, 0.412, 0.321, 0.211, 0.085, -0.058, 0.382, 0.203, 0.014, -0.183, 0.243, 0.033, -0.178, 0.271, -3.776, -3.6, -3.437, -3.288, -3.154, -3.037, -2.938, -2.857, -2.796, -2.755, -2.734, -2.734, -2.755, -2.796, -2.857, -2.938, -3.037, -3.154, -3.288, -3.437, -3.6, -3.776, -3.962, -4.157, -4.359],
    'n': [5.398, 5.758, 6.146, 6.549, 6.97, 7.401, 7.846, 8.302, 8.765, 9.236, -1.142, -1.708, -2.275, -2.842, -3.408, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.975, -3.408, -2.842, -2.275, -1.708, -1.142, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.57, -0.56, -0.568, -0.589, -0.607, -0.618, -0.608, -0.593, -0.577, -0.586, -0.606, -0.62, -0.613, -0.591, -0.581, -0.586, -0.605, -0.621, -0.629, -0.629, -0.628, -0.622, -0.617, -0.62, -0.628, -0.628, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.624, -0.625, -0.625, -0.625, -0.625, -0.625, -0.625, -0.624, -0.611, -0.586, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.575, -0.581, -0.607, -0.62, -0.615, -0.598, -0.581, -0.585, -0.607, -0.627, -0.617, -0.596, -0.58, -0.582, -0.601, -0.623, -0.618, -0.598, -0.58, -0.572, -0.579, -0.599, -0.612, -0.612, -0.602, -0.588, -0.578, -0.579, -0.579, -0.579, -0.579, -0.579, -0.579, -0.579, -0.578, -0.579, -0.578, -0.578, -0.578, -0.578, -0.577, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.576, -0.575, -0.575, -0.575, -0.575, -0.575, -0.574, -0.574, -0.574, -0.574, -0.574, -0.573, -0.574, -0.576, -0.576, -0.576, -0.576, -0.577, -0.589, -0.55, -0.423, -0.23, -0.002, 0.229, 0.425, 0.558, 0.611, 0.623, 0.624, 0.624, 0.624, 0.624, 0.626, 0.627, 0.626, 0.626, 0.626, 0.626, 0.626, 0.625, 0.625, 0.625, 0.625, 0.625, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.623, 0.622, 0.622, 0.622, 0.622, 0.621, 0.622, 0.621, 0.621, 0.621, 0.621, 0.621, 0.621, 0.621, 0.622, 0.613, 0.598, 0.587, 0.588, 0.579, 0.601, 0.622, 0.628, 0.62, 0.597, 0.579, 0.578, 0.599, 0.619, 0.618, 0.6, 0.579, 0.574, 0.592, 0.615, 0.616, 0.599, 0.584, 0.58, 0.592, 0.617, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.614, 0.589, 0.576, 0.575, 0.575, 0.575, 0.575, 0.575, 0.575, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.576, 0.572, 0.573, 0.58, 0.583, 0.578, 0.573, 0.572, 0.571, 0.578, 0.594, 0.609, 0.619, 0.604, 0.588, 0.579, 0.594, 0.612, 0.622, 0.607, 0.591, 0.581, 0.591, 0.609, 0.629, 0.639, 0.629, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.624, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 0.625, 1.182, 1.739, 2.296, 2.854, 3.139, 2.582, 2.025, 2.025, 2.025, 1.998, 2.001, 2.073, 2.218, 2.428, 2.692, 2.998, 3.33, 3.688, 4.077, 4.496, 4.935, -1.852, -1.872, -1.872, -1.852, -1.811, -1.749, -1.669, -1.569, -1.452, -1.318, -1.169, -1.006, -0.83, -0.644, -0.449, -0.247, -0.04, 0.17, 0.38, 7.019, 6.818, 6.611, 6.402, 6.191, 5.981, 5.773, 5.573, 5.383, 5.202, 5.033, 4.878, 4.74, 4.628, 4.534, 4.458, 4.42, 4.403, 4.406, 4.447, 2.119, 2.002, 1.868, 1.719, 1.556, 1.38, 1.194, 0.999, 0.797, 0.59, 0.38, 0.17, -0.04, -0.247, -0.449, -0.644, -0.83, -1.006, -1.169, -1.318, -1.452, -1.569, -1.669, -1.749, -1.811],
}
# sear-hoek (graden) -> buiging van de searveer (graden aan de tip), uit de CAD-doorsnede: de veer raakt de sear net
SEARVEER_TABEL = [[0.0, -0.0], [0.5, -0.45], [1.0, -0.94], [1.5, -1.42], [2.0, -1.91], [2.5, -2.41], [3.0, -2.91], [3.5, -3.42], [4.0, -3.94], [4.5, -4.46], [5.0, -5.0], [5.5, -5.54], [6.0, -6.09], [6.5, -6.66], [7.0, -7.23], [7.5, -7.82], [8.0, -8.42], [8.5, -9.03], [9.0, -9.66], [9.5, -10.3], [10.0, -10.96], [10.5, -11.63], [11.0, -12.32], [11.5, -13.04], [12.0, -13.77], [12.5, -14.52], [13.0, -15.3], [13.5, -16.11], [14.0, -16.94], [14.5, -17.8], [15.0, -18.69], [15.5, -19.61], [16.0, -20.58], [16.5, -21.58], [17.0, -22.64], [17.5, -23.74], [18.0, -24.9], [18.5, -26.12], [19.0, -27.41]]

VEREN = [
    dict(naam='hook_spring_printed', data=HAAKVEER, rgb=(214, 69, 61), waarde=lambda s: s['hook'], punten=_haakveer_punten,
         tekst=lambda s: 'haak %.1f graden' % s['hook']),
    dict(naam='sear_leaf_spring_printed', data=SEARVEER, rgb=(47, 127, 214), waarde=lambda s: s['sear'], punten=_searveer_punten,
         tekst=lambda s: 'sear %.1f graden' % s['sear']),
]
