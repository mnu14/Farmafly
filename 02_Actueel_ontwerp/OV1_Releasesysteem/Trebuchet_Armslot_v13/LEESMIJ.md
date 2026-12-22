# Trebuchet armslot v13, rev. B (14-12-2026)

v13 = v12 met 4 wijzigingen. Al de rest (haak, sear, solenoïde, maten, i = 81, Z_b = 1,5 mm) is gelijk aan v12. De veermomenten uit het GIP-document blijven gelijk: $M_{pv} \approx 1{,}5$ Nmm en $M_{tv} \approx 16$ Nmm. Alle veren zijn nog altijd 3D-geprint.

| Wat | v12 | v13 |
|---|---|---|
| Palveren | 2 kleine spiraalveren op pen Q | 2 geprinte **bladveren** (L-vorm) in de haak, onder de pal |
| Touwveer | spiraalveer op de as van de touw-sear | **hefboom** op de D-as + **zigzagveer met stoter** in een huls (zoals de klauwveer van de kruisboog) |
| Vangpen | stalen pen Ø8 × 60, geperst in fork_R | **schouderbout** Ø8 × 51 met M6 + **borgmoer** ISO 10511 M6 |
| Pen Q | D-pen Ø4 × 16, geperst in de haak | D-pen Ø4 × 19,4 met **2 groeven** + 2 **borgringen DIN 6799-3,2** |
| Kleuren | | alle metalen delen dezelfde staalkleur; geprinte pennen en bussen lichtbeige |

![v13](Beelden/v13_overzicht.png)

## 1. Palveren: bladveren

![palveren](Beelden/v13_pal_bladveren_zijaanzicht.png)

- Elke veer is een platte L: een liggende lat op de bodem van de haak (6 mm), een staande lat (1,25 × 1,9 mm) en een blok achteraan. Het blok zit onder de aanslagpen van de pal (`pen_pawlaanslag_d5`), dus de veer kan niet weg.
- De pal heeft aan beide kanten een **nok Ø2** (op 4 mm van Q, schuin onder Q). De staande lat duwt de nok naar links: zo duwt hij de neus van de pal omhoog, tegen de vangrol.
- De veren zitten naast de pal (tussen pal en haakwang), dus de neus van de pal raakt ze niet als hij wegklapt (75°).

Berekening (balk met een knik, $E \approx 2050$ MPa voor PETG):

$$I = \frac{b\,t^3}{12},\qquad \delta = \frac{F}{E\,I}\left(\frac{h^3}{3} + h^2 L_h\right),\qquad \varepsilon = \frac{F\,h\,t}{2\,E\,I},\qquad M = F \cdot a$$

| | waarde |
|---|---|
| $t \times b$, $L_h$ | 1,25 × 1,9 mm, 6 mm |
| kracht per veer in rust, arm $a$ | 0,207 N × 3,63 mm = 0,75 Nmm |
| $M_{pv}$ (2 veren) in rust | **1,5 Nmm** (zoals in het document) |
| voorspanning in rust | 3,2 mm |
| rek in rust / grootste rek (pal 75° weg) | 0,53 % / 1,24 % (σ ≈ 25 MPa) |
| moment per veer bij 75° | nog 1,2 Nmm terug (de pal springt terug) |

Ter vergelijking: de spiraalveren hadden 1,0 % rek. PETG vloeit pas rond 2,5 %.

## 2. Touwveer: zigzagveer met stoter

![touwveer](Beelden/v13_touwveer_zigzag.png)

- De **hefboom** zit met een D-gat op de D-as van de touw-sear, op de plaats van de oude spiraalveer. De bestaande borgclip houdt hem vast.
- De **stoter** duwt op 12 mm boven de as tegen de hefboom. De **zigzagveer** zit in de **huls** op het touwhuis; een **deksel** sluit de huls. 2 schroeven M3 × 16 in 2 inzetmoeren M3 (heet in het touwhuis drukken) houden huls en deksel vast.
- Tilt de slagpin de tab op (19°), dan duwt de hefboom de stoter 4,5 mm in.

| | waarde |
|---|---|
| zigzagveer | 12 poten, t = 0,8 mm, breedte 14 mm, diepte 8 mm, vrije lengte 27,0 mm |
| $k$ | 0,241 N/mm |
| in rust | 21,5 mm lang, 1,33 N × 12 mm = **16 Nmm** (zoals in het document) |
| tab omhoog (19°) | 17,0 mm lang, 2,42 N, ≈ 29 Nmm |
| buigspanning in rust / max | 10,3 / 18,7 MPa |

## 3. Vangpen als schouderbout

![vangpen](Beelden/v13_vangpen_schouderbout.png)

- Kop Ø13 × 5,5 tegen de buitenkant van fork_R, schouder Ø8 g6 × 51 tot tegen de binnenkant van fork_L, draad M6 × 11 door fork_L, **borgmoer ISO 10511 M6** (laag model met nylon ring).
- De schouder is Ø8, net als de oude vangpen: de berekening in het document (Ø8, W = 50,3 mm³) blijft geldig.
- fork_R: het halve blokje is weg en het gat gaat door. fork_L: gat Ø6,4 voor de draad.
- Werktekening: FF-ST-02 rev. B (in `02_Actueel_ontwerp/Werktekeningen_werkplaats_v3`). Het is een gemaakt stalen onderdeel.

## 4. Pen Q met borgringen

- D-pen Ø4 h9, afvlakking 3,5, nu 19,4 lang met 2 groeven Ø3,2 × 0,64. De groeven liggen 16 mm uit elkaar: precies de buitenkanten van de haak. De borgringen DIN 6799-3,2 liggen tegen de haak.
- De haak is **niet** veranderd (wangen 3,4 mm, $L_Q = 12{,}6$ mm blijven). De berekening van pen Q in het document blijft geldig.
- Het frame heeft aan de binnenkant van beide wanden een ondiepe uitsparing (1,2 mm diep) waar de uiteinden van pen Q langs schuiven als de haak opengaat (0 tot 31°).
- Werktekening: FF-ST-01 rev. B.

## Gekocht (nieuw)

| Aantal | Onderdeel |
|---|---|
| 2 | borgring DIN 6799 - 3,2 (voor pen Q) |
| 1 | borgmoer ISO 10511 - M6 (vangpen) |
| 2 | ISO 4762 M3 × 16 (huls touwveer) |
| 2 | inzetmoer M3 voor 3D-print (heat-set), gat Ø4 |

Niet meer nodig: de spiraalveren (`pawl_spring_printed_L/R`, `rope_spring_printed`) en de oude vangpen Ø8 × 60.

## Printen

| Onderdeel | Hoe |
|---|---|
| `palveer_bladveer_geprint_L/R` | PETG, 100 % infill, **plat op de buitenkant** (zoals de STL ligt). Dan lopen de lijnen langs de lat. Dit is de ontspannen vorm. |
| `touwveer_zigzag_geprint` | PETG, 100 % infill, plat (zoals de STL ligt), lijnbreedte ≤ 0,8 mm. Ontspannen vorm. |
| `pawl`, `frame`, `fork_L`, `fork_R`, `rope_housing` | opnieuw printen (nokken, uitsparing, gaten). De **pal plat** printen met support eronder, nooit rechtop (zie `Printplaten/LEESMIJ.md`) |
| `touwveer_huls`, `touwveer_deksel`, `touwveer_stoter`, `touwveer_hefboom` | nieuw, PETG |

## Monteren

1. **Palveren:** schuif de 2 veren in de haak (onder de pal, blok achteraan) vóór je de aanslagpen van de pal indrukt. Daarna de pal, dan pen Q (afvlakking naar boven) en aan elke kant een borgring (opening naar de afvlakking).
2. **Vangpen:** kop langs fork_R, door de afstandsbussen en de vangrol, borgmoer op fork_L. Aandraaien tot de schouder tegen fork_L zit.
3. **Touwveer:** inzetmoeren met de soldeerbout in het touwhuis. Hefboom op de D-as (vóór de borgclip). Veer en stoter in de huls, huls tegen het touwhuis, deksel erop, 2 schroeven.

## Gecontroleerd

- Overlap in CAD: alleen het bedoelde contact (nok op bladveer, 0,04 mm³) en dezelfde schroeven in het frame als in v12.
- Beweging: haak 0 tot 31° open (pen Q en borgringen raken het frame niet), touw-sear 19° (hefboom raakt huls en touwhuis niet), pal 75° (raakt haak, frame en pen Q niet).
- De bladveren zijn gerekend met een balkmodel, niet gemeten. Test de pal met de hand na het printen.

## Bestanden

- `Trebuchet_Armslot_v13_Assemblage.step` (135 onderdelen, met de oude voet zoals in v12) en `Onderdelen_armslot_v13.csv`
- `CAD_onderdelen/`, `Printbestanden/` (STL + STEP), `Beelden/`, `Script/`, `parameters_v13.json`
- Slot + lier op de basisplaat: `02_Actueel_ontwerp/OV2_Lier/Lier_v4_en_slot_op_basisplaat_v3/`

## Rev. B (14-12-2026, avond)

- **`trip_post`:** de kop rond de aanslagstaaf heeft nu een vlak op x = -9,5 (1,5 mm weg). Als de vork zakt, stak de dwarswand van het touwhuis 1 mm in die kop (16 tot 38 mm boven de eindstand; dat zat al in v12). Nu is er 0,5 mm speling. Rond het gat van 8,5 blijft 3,25 mm wand. Print het trip-paaltje opnieuw (plaat 02). Bestanden: `CAD_onderdelen/trip_post.step` en `Printbestanden/trip_post.stl`.
- Gecontroleerd: de vork zakt van 150 mm tot 0 zonder één botsing. De rest van het slot is niet veranderd (135 onderdelen).
- De vorige toestand staat in `99_Archief/Updates_2026-12-14/Trebuchet_Armslot_v13_revA/`.
- **Nog open:** de zijkant van het touwhuis (vlak y = 58) schuift zonder speling langs de wand van het trip-paaltje (strook van 10 × 40 mm, ook al in v12). Geprint kan dat klemmen. Voorstel: 0,3 mm speling. Niet aangepast.
- Fusion: in `Treb13_1_Joints` zit het lager van de grondkatrol nu vast aan de katrol.
