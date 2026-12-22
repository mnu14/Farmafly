# -*- coding: utf-8 -*-
"""
GIP Kruisboog-release v3  |  Fusion 360 script: PRESENTATIE / VIDEO  (ZONDER joints)

Dit script heeft GEEN joints nodig. Het draait en schuift de onderdelen zelf (occurrence-transformaties),
rechtstreeks met de kinematica uit de CAD-geometrie (reductie i = 4 x 16 x 3 = 192):
  1. gespannen en vergrendeld: de staart rust op de searrol (zelfborgend), veiligheidspin eruit
  2. VUUR: plunjer -> draad C-kap -> hefboom H -> draad L-B -> sear voorbij het dode punt (2,15 graden)
  3. de staart duwt de sear open, de klauw draait open (60 graden), de koord vertrekt, de klauwveer houdt hem open
  4. spannen: de koord duwt de klauw dicht (2,1 graden overslag), de searveer zet de sear terug,
     de draden trekken hefboom H en de plunjer terug; veiligheidspin terug

Gebruik: open Kruisboog_release_v3_Assemblage.step (verschuif niets) en run dit script.
  - Staan er al joints in het design (bv. van Kruisboog_Joints_v3), dan worden ze tijdens de presentatie
    tijdelijk onderdrukt (suppress) en op het einde weer aangezet.
  - Na afloop staat alles terug op zijn STEP-positie.
VIDEO: SAVE_FRAMES = True -> png's in 'video_frames' naast dit script + ondertitels.srt;
       daarna maak_video.py (of zeg 'klaar' tegen Claude).
Log: Kruisboog_Presentatie_v3_log.txt in deze map.
"""
import adsk.core, adsk.fusion, traceback, math, time, os, bisect

# ---------------- instellingen ----------------
FPS = 30              # beelden per seconde
SLOW = 2.0            # vertraging: 2.0 = alles twee keer trager (ook in de video)
SPEED = 1.0           # extra vertraging alleen bij afspelen op het scherm
SAVE_FRAMES = True    # True: png's voor een video (False = enkel afspelen op het scherm)
IMG_W, IMG_H = 1920, 1080
CAMERA = 'rijden'     # 'rijden' = camera beweegt mee; of vast: 'iso', 'zij', 'voor', 'huidig'
CAM_ZOOM = 1.0        # >1 = dichterbij, <1 = verder weg
HIDE_SPRINGS = True   # searveer en klauwveer verbergen (ze buigen niet mee in CAD)
SHOW_KOORD = True     # hulpcilinder voor de koord tonen
KEEP_KOORD = False    # True: de koord-cilinder blijft na afloop staan
GHOST = ('wand_L', 'eindwand')   # half doorzichtig, zodat je het mechanisme ziet
GHOST_OPACITY = 0.3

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

app = adsk.core.Application.get(); ui = app.userInterface
LOG = []
def L(*a): LOG.append(' '.join(str(x) for x in a))

def interp(tab, x, col=1):
    xs = [t[0] for t in tab]
    if x <= xs[0]: return tab[0][col]
    if x >= xs[-1]: return tab[-1][col]
    i = bisect.bisect_right(xs, x) - 1
    a, b = tab[i], tab[i + 1]; u = (x - a[0]) / (b[0] - a[0])
    return a[col] + u * (b[col] - a[col])
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

def sear_min(a): return 0.0 if a <= 0 else interp(SEAR_OF_CLAW, a)
def stoter(a): return interp(STOTER_OF_CLAW, a)
def rotp(p, ang, c):        # draai punt p rond c over ang graden (positief = met de klok mee in het zijaanzicht = open)
    r = math.radians(ang); x, z = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(r) + z * math.sin(r), c[1] - x * math.sin(r) + z * math.cos(r))
def pin_pos(th): return rotp((P2[0], P2[1] + L_L), th, P2)        # linkpen L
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

HIDE = lambda n: n in ('sear_leaf_spring_printed', 'klauwveer_zigzag_geprint')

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

# ---------------- koord (hulpcilinder) en trekdraden (rode lijnen) ----------------
DRAAD_RGB = (220, 38, 38)
def make_koord(design, root):
    for o in [o for o in root.occurrences if o.component.name == 'KB3P_koord']: o.deleteMe()
    tb = adsk.fusion.TemporaryBRepManager.get()
    body = tb.createCylinderOrCone(adsk.core.Point3D.create(0, -4.5, 0), 0.175, adsk.core.Point3D.create(0, 4.5, 0), 0.175)
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component; comp.name = 'KB3P_koord'
    if design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        bf = comp.features.baseFeatures.add(); bf.startEdit(); bb = comp.bRepBodies.add(body, bf); bf.finishEdit()
    else:
        bb = comp.bRepBodies.add(body)
    try:
        lib = app.materialLibraries.itemByName('Fusion Appearance Library') or app.materialLibraries.itemByName('Fusion 360 Appearance Library')
        for nm in ('Paint - Enamel Glossy (Red)', 'Plastic - Glossy (Red)', 'Paint - Metal Flake (Red)'):
            ap = lib.appearances.itemByName(nm) if lib else None
            if ap:
                ap = design.appearances.itemByName(ap.name) or design.appearances.addByCopy(ap, ap.name)
                comp.bRepBodies.item(0).appearance = ap; break
    except Exception: pass
    return occ


def setup_extra(design, root):
    ex = {'hidden': [], 'group': None, 'root': root, 'koord': None}
    for o in root.allOccurrences:
        if o.component.name.startswith('trekdraad') and o.isLightBulbOn:
            o.isLightBulbOn = False; ex['hidden'].append(o)
    if SHOW_KOORD:
        try: ex['koord'] = make_koord(design, root)
        except Exception as e: L('koord maken mislukt:', e)
    move_extra(ex, state(0.0))
    return ex
def _draad(a_pt, c_pt, length, n=30):
    """punten van een draad met vaste lengte tussen a en c: recht als hij strak staat, anders doorhangend"""
    def mk(h): return [(a_pt[0] + (c_pt[0] - a_pt[0]) * k / n, a_pt[1] + (c_pt[1] - a_pt[1]) * k / n - 4 * h * (k / n) * (1 - k / n)) for k in range(n + 1)]
    if math.dist(a_pt, c_pt) >= length - 1e-6: return mk(0.0)
    lo, hi = 0.0, 30.0
    for _ in range(50):
        h = (lo + hi) / 2; pts = mk(h); ln = sum(math.dist(pts[i], pts[i + 1]) for i in range(n))
        lo, hi = (h, hi) if ln < length else (lo, h)
    return mk((lo + hi) / 2)
def _lijnen(s):
    out = []
    pin = pin_pos(s['sear']); Bp = rotp((P3[0], P3[1] - L_B), -s['lever'], P3); Cp = rotp((P3[0], P3[1] - L_C), -s['lever'], P3)
    ang = math.atan2(Bp[1] - pin[1], Bp[0] - pin[0]); a = (pin[0] + R_PEN * math.cos(ang), pin[1] + R_PEN * math.sin(ang))
    out.append(_draad(a, Bp, DRAAD_LB))
    out.append(_draad(Cp, (NOSE[0] + s['plunger'], NOSE[1]), DRAAD_CK, 10))
    return out
def move_extra(ex, s):
    occ = ex.get('koord')
    if occ:
        x, z, vis = s['koord']
        m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(x * 0.1, 0, z * 0.1)
        occ.transform2 = m
        if occ.isLightBulbOn != vis: occ.isLightBulbOn = vis
    try:
        if ex.get('group'): ex['group'].deleteMe()
        g = ex['root'].customGraphicsGroups.add(); ex['group'] = g
        for pts in _lijnen(s):
            flat = []
            for x, z in pts: flat += [x * 0.1, 0.0, z * 0.1]
            lines = g.addLines(adsk.fusion.CustomGraphicsCoordinates.create(flat), [], True)
            lines.weight = 4.0
            lines.color = adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(DRAAD_RGB[0], DRAAD_RGB[1], DRAAD_RGB[2], 255))
    except Exception as e:
        if not ex.get('fout'): ex['fout'] = True; L('draad tekenen mislukt:', e)
def cleanup_extra(ex):
    try:
        if ex.get('group'): ex['group'].deleteMe()
    except Exception: pass
    for o in ex.get('hidden', []):
        try: o.isLightBulbOn = True
        except Exception: pass
    if ex.get('koord') and not KEEP_KOORD:
        try: ex['koord'].deleteMe()
        except Exception: pass

# =====================================================================================
# afspeel-motor (zelfde voor trebuchet en kruisboog)
MM = 0.1
def P(p): return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)

def all_joints(design):
    out = {}
    for comp in design.allComponents:
        for coll in (comp.joints, comp.asBuiltJoints):
            for j in coll: out[j.name] = j
    return out

def setv(j, kind, v):
    if kind == 'rev': j.jointMotion.rotationValue = math.radians(v)
    else: j.jointMotion.slideValue = v * MM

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


# ---------------- welke onderdelen bewegen samen ----------------
# sleutel in state() -> (onderdelen, soort, draaipunt (x, z) mm, teken)
#   'rot': draaien rond de y-as door het punt; positief = met de klok mee in het zijaanzicht (= open)
GROUPS = {
    'klauw':   (['klauw', 'pen_P1_d8', 'borgclip_P1'], 'rot', P1, +1),
    'sear':    (['sear', 'pen_P2_d8', 'borgclip_P2', 'staal_searrolas_8x16', '608_searrol', 'pen_linkpen_d4'], 'rot', P2, +1),
    'lever':   (['hefboom_H'], 'rot', P3, -1),
    'plunger': (['plunger', 'plunjerkap'], 'x', None, +1),
    'stoter':  (['klauwveer_stoter'], 'z', None, +1),
    'safety':  (['safety_handle', 'staal_veiligheidspin_8x55'], 'y', None, -1),
}

def base_name(o):
    return o.component.name.split(' (')[0].split(':')[0].strip()

def motion(kind, c, sign, v):
    m = adsk.core.Matrix3D.create()
    if kind == 'rot':
        m.setToRotation(math.radians(sign * v), adsk.core.Vector3D.create(0, 1, 0), adsk.core.Point3D.create(c[0] * MM, 0, c[1] * MM))
    else:
        d = sign * v * MM
        m.translation = adsk.core.Vector3D.create(d if kind == 'x' else 0, d if kind == 'y' else 0, d if kind == 'z' else 0)
    return m

def run(context):
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design: ui.messageBox('Open eerst Kruisboog_release_v3_Assemblage.step.'); return
    root = design.rootComponent
    here = os.path.dirname(os.path.abspath(__file__))
    logpath = os.path.join(here, 'Kruisboog_Presentatie_v3_log.txt')
    moving, T0, suppressed, ungrounded, hidden, ghosted, jfolders, extra = {}, {}, [], [], [], [], [], {}
    try:
        # 1. onderdelen zoeken
        occs = {}
        for o in root.allOccurrences:
            if o.bRepBodies.count == 0 and o.childOccurrences.count > 0: continue
            occs.setdefault(base_name(o), []).append(o)
        missing = []
        for key, (names, kind, c, sign) in GROUPS.items():
            moving[key] = []
            for n in names:
                if n in occs: moving[key] += occs[n]
                else: missing.append(n)
        L('gevonden:', {k: [o.name for o in v] for k, v in moving.items()})
        if missing: L('niet gevonden:', missing)
        if not moving['klauw'] or not moving['sear']:
            ui.messageBox('Klauw of sear niet gevonden.\nOpen Kruisboog_release_v3_Assemblage.step en run opnieuw.\n\nNiet gevonden: ' + ', '.join(missing)); return
        # 2. joints die iets vastzetten tijdelijk onderdrukken, bewegende onderdelen los van de grond
        for comp in design.allComponents:
            for coll in (comp.joints, comp.asBuiltJoints, comp.rigidGroups):
                for j in coll:
                    try:
                        if not j.isSuppressed: j.isSuppressed = True; suppressed.append(j)
                    except Exception as e: L('kon niet onderdrukken:', j.name, e)
        L('joints onderdrukt:', len(suppressed))
        for key, lst in moving.items():
            for o in lst:
                T0[o.entityToken] = (o, o.transform2.copy())
                try:
                    if o.isGrounded: o.isGrounded = False; ungrounded.append(o); L('los van de grond:', o.name)
                except Exception as e: L('grond', o.name, e)
        adsk.doEvents()
        # 3. test: draait de klauw echt?
        def place(s):
            for key, lst in moving.items():
                names, kind, c, sign = GROUPS[key]
                m = motion(kind, c, sign, s.get(key, 0.0))
                for o in lst:
                    t = T0[o.entityToken][1].copy(); t.transformBy(m); o.transform2 = t
        place({'klauw': 10.0})
        adsk.doEvents()
        k = moving['klauw'][0]; p = adsk.core.Point3D.create(4.0, 0, -0.4)      # punt (40 ; -4) mm op de staart
        p0 = p.copy(); inv = T0[k.entityToken][1].copy(); inv.invert(); p.transformBy(inv); p.transformBy(k.transform2)
        dz = (p.z - p0.z) / MM
        L('test klauw 10 graden: staartpunt verplaatst %.2f mm in z (verwacht -6,9)' % dz)
        if abs(dz) < 1.0:
            info = []
            for comp in design.allComponents:
                for coll in (comp.joints, comp.asBuiltJoints):
                    for j in coll:
                        try:
                            a = j.occurrenceOne.name if j.occurrenceOne else '-'; b = j.occurrenceTwo.name if j.occurrenceTwo else '-'
                            if 'klauw' in a or 'klauw' in b or 'P1' in a or 'P1' in b: info.append('%s: %s - %s (onderdrukt %s)' % (j.name, a, b, j.isSuppressed))
                        except Exception: pass
            L('klauw beweegt niet. Joints rond de klauw:', info, 'gegrond:', k.isGrounded, 'pad:', k.fullPathName)
            ui.messageBox('De klauw laat zich niet verplaatsen in Fusion.\nStuur de log naar Claude:\n' + logpath)
            return
        place({})
        # 4. uiterlijk: veren verbergen, wand doorzichtig, joint-symbolen weg, koord en draden
        for o in root.allOccurrences:
            n = base_name(o)
            if HIDE_SPRINGS and HIDE(n) and o.isLightBulbOn: o.isLightBulbOn = False; hidden.append(o)
            elif n in GHOST:
                try: ghosted.append((o, o.opacity)); o.opacity = GHOST_OPACITY
                except Exception: pass
        for comp in design.allComponents:
            try:
                if comp.isJointsFolderLightBulbOn: comp.isJointsFolderLightBulbOn = False; jfolders.append(comp)
            except Exception: pass
        try: ui.activeSelections.clear()
        except Exception: pass
        extra = setup_extra(design, root)
        vp = app.activeViewport
        rij = CAMERA == 'rijden'
        if not rij: set_camera(vp, CAMERA)
        outdir = os.path.join(here, 'video_frames')
        if SAVE_FRAMES:
            os.makedirs(outdir, exist_ok=True)
            for f in os.listdir(outdir):
                if f.endswith('.png'): os.remove(os.path.join(outdir, f))
            csv = open(os.path.join(outdir, 'standen.csv'), 'w', encoding='utf-8')
            keys = list(GROUPS)
            csv.write('frame;t;fase;' + ';'.join(keys) + '\n')
            open(os.path.join(outdir, 'fps.txt'), 'w').write(str(FPS))
        # 5. afspelen
        n = int(T_END * SLOW * FPS); t0 = time.time(); subs = []
        for f in range(n + 1):
            tv = f / FPS; t = tv / SLOW; s = state(t)
            if rij: apply_cam(vp, *cam_at(t))
            place(s); move_extra(extra, s)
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
        msg = 'Presentatie klaar (%d beelden, %.1f s video).' % (n + 1, T_END * SLOW)
        if SAVE_FRAMES: msg += '\n\nBeelden en ondertitels.srt in:\n' + outdir + '\n\nMaak de mp4 met maak_video.py of zeg "klaar" tegen Claude.'
        ui.messageBox(msg)
    except Exception:
        L(traceback.format_exc()); ui.messageBox('Fout:\n' + traceback.format_exc())
    finally:
        try:
            for tok, (o, t) in T0.items(): o.transform2 = t
        except Exception as e: L('terugzetten mislukt', e)
        for o in ungrounded:
            try: o.isGrounded = True
            except Exception: pass
        for j in suppressed:
            try: j.isSuppressed = False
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
        if extra: cleanup_extra(extra)
        try: open(logpath, 'w').write('\n'.join(str(x) for x in LOG))
        except Exception: pass
