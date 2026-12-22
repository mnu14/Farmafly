# Kruisboog-release v4: geprinte klauwveer (alle veren 3D-geprint)

**Nieuw in v4 (17-11-2026):** de gekochte drukveer Ø6 × 40 van de klauw is vervangen door een **3D-geprinte zigzagveer**. Al de rest is gelijk aan v3.2 (map `../Kruisboog_release_v3`, niet aangepast). De maten, de reductie i = 192 en alle formules blijven dezelfde: de veer is zo berekend dat ze in de vergrendelde stand weer **2,4 N op 15,5 mm = 37 Nmm** geeft.

![doorsnede](klauwveer_v4_doorsnede.png)
*Doorsnede uit het CAD-model: overslag, vergrendeld en klauw open. Groen = zigzagveer, oranje = stoter, grijs = huis.*

## Kleuren en doorschijnende behuizing (17-11-2026, laatste versie)
`Kruisboog_release_v4_Assemblage.step` heeft nu dezelfde kleuren als het armslot van de trebuchet, en een doorschijnende behuizing voor de foto in de inleiding van het GIP-document.

![voorbeeld](voorbeeld_kleuren_v4.png)
*Voorbeeld uit het CAD-model (niet voor het document: daar komt een eigen beeld uit Fusion).*

| Onderdeel | Kleur |
|---|---|
| wand_L, wand_R, eindwand | doorschijnend rookgrijs-blauw (28 % dekking) |
| klauwveerhuis | doorschijnend geel (40 % dekking), zodat de zigzagveer zichtbaar is |
| klauw | oranjerood (zoals de haak) |
| sear en searveer | blauw |
| hefboom H | paars |
| zigzagveer | rood (zoals de haakveer) |
| pennen / borgclips | lichtgrijs / oranje |
| stalen delen, bouten, lagers | staalgrijs |
| solenoïdeslede, plunjerkap | oranje |
| trekdraden, handvat veiligheidspin | rood |

**In Fusion:** File → Open → `Kruisboog_release_v4_Assemblage.step`. Neemt Fusion de doorschijnendheid niet over, klik dan rechts op `wand_L`, `wand_R`, `eindwand` en `klauwveer_huls` → **Opacity Control** → 30 %.

**Solenoïde (nieuw, uit de grafiek van de datasheet):** bij 4,5 mm luchtspleet 0,20 N op 12 V en 1,41 N op 24 V. Daarmee lost de solenoïde op 24 V tot ongeveer 158 N peeskracht (marge 1,5); op 12 V is hij te zwak (ongeveer 2 N). De getallen 143 N en 18 N verderop in deze LEESMIJ zijn de oude schatting.

## Waarom geen geprinte drukveer in de oude huls
Een geprinte veer van Ø6 mm kan geen 16 mm slag maken zonder te breken: de spanning wordt veel te groot. Daarom zit de veer nu in een bredere kamer van 21 mm, waar de poten lang genoeg zijn om te buigen.

## Wat is er veranderd
| Onderdeel | v3.2 | **v4** |
|---|---|---|
| `drukveer_klauw_6x40` (gekocht) | stalen drukveer Ø6 × 40 | **weg** |
| `klauwveer_zigzag_geprint` | – | **nieuw**: zigzagveer, 14 poten van 0,8 mm dik en 15 mm diep, vrije lengte 38,82 mm |
| `klauwveer_huls` | blok met boring Ø7 | **nieuw huis** met een kamer van 21 mm voor de veer; zelfde 2 bouten M4 op (−19 ; −52) en (−9 ; −52), zelfde bovenvlak (overslag-aanslag op z = −6,66) |
| `klauwveer_stoter` | pen Ø6,5 × 24 | **pen Ø6,5 met een voetplaat** van 20,4 × 15 × 1,2 mm; zelfde kop, dus dezelfde beweging van de klauw |
| wanden, klauw, sear, hefboom H, pennen | – | **ongewijzigd** (geen nieuwe gaten) |

De namen `klauwveer_huls` en `klauwveer_stoter` zijn behouden, zodat de Fusion-scripts blijven werken. In de scripts in deze map is alleen `drukveer_klauw_6x40` vervangen door `klauwveer_zigzag_geprint`.

## Berekening van de veer
Elke poot is een balk die aan beide kanten ingeklemd is in een bocht. De veer is nagerekend met een raamwerkmodel (balkelementen) op de echte vorm, met E = 2050 MPa (PETG/ABS).

| Stand | Hoogte veer | Kracht | Moment op de klauw | Buigspanning |
|---|---|---|---|---|
| vrij (zoals geprint) | 38,82 mm | 0 | 0 | 0 |
| klauw open (60°) | 36,54 mm | 0,29 N | 4,5 Nmm | 1,8 MPa |
| vergrendeld | 20,22 mm | 2,40 N | **37 Nmm** | 14,6 MPa |
| overslag (−2,1°) | 19,58 mm | 2,48 N | 38,4 Nmm | 15,1 MPa |

- Veerstijfheid k = 0,129 N/mm (de stalen veer had ± 0,1 N/mm).
- Tussen de poten blijft bij overslag nog 0,37 mm vrij; de veer loopt dus niet op blok.
- Het gewicht van de klauw helpt bij het openen (0,3 tot 0,8 Nmm), dus 4,5 Nmm volstaat om de klauw open te houden.
- **Onzekerheden (meten na het printen):** de stijfheid hangt af van de echte wanddikte en van E (± 20 %). Geprinte kunststof kruipt: laat de kruisboog niet lang gespannen staan. Is de veer te slap, print ze dan met poten van 0,9 mm; te stijf, dan 0,7 mm.
- De overslag-aanslag is nu een brug van 3,2 mm dik boven de veerkamer (gesteund door de linkerwand en de achterplaat van het huis), geen massief blok meer. Controleer die brug als de laadmotor hard tegen de overslag trekt.

## Printen
| Bestand (`Printbestanden/`) | Hoe |
|---|---|
| `klauwveer_zigzag_geprint.stl` | plat op het bed (de zigzag ligt in het printvlak), 15 mm hoog, 2 wanden van 0,4 mm, PETG of ABS |
| `klauwveer_huls.stl` | met de achterplaat op het bed, de open kant naar boven |
| `klauwveer_stoter.stl` | rechtop, voetplaat op het bed, 100 % vulling |

## Monteren
1. Leg de zigzagveer in de kamer van het huis en schuif de stoter erboven, met de pen door het gat in de brug. De veer wordt daarbij 2,3 mm ingedrukt.
2. Zet het huis tussen de wanden, met de open kant tegen `wand_R`, en draai de 2 bouten M4 aan.

## In Fusion (bestaand design KruisboogV4)
1. Verwijder `drukveer_klauw_6x40`, `klauwveer_huls` en `klauwveer_stoter`.
2. **Insert → Insert Derive / Upload** `Klauwveer_update_v4.step` en verschuif niets: de 3 nieuwe onderdelen staan al op hun plaats.
3. Run daarna `Fusion_scripts/Kruisboog_Joints_v3` uit deze map.
4. De werktekening is klaar: `Kruisboog_release_v4_Werktekening.pdf` in deze map (17/11/2026, in Fusion bewaard onder dezelfde naam). Doorsnede A-A 1:2, detail B 1:1, alle onderdelen met naam, maten 40, 40, 24, 1,5, 10, 30 en 12°.

## Controle in CAD
- De 3 nieuwe onderdelen overlappen niets (wanden, klauw, pennen, clips, afstandsbussen), ook niet onderling.
- De klauw is van −2,1° tot 60° gedraaid: hij raakt het huis nergens. De stoter volgt de hiel van −0,64 tot +16,32 mm, precies zoals de oude stoter.
- `Kruisboog_release_v4_Assemblage.step`: 52 onderdelen (vergrendelde stand, veer ingedrukt getekend). `CAD_onderdelen/klauwveer_zigzag_geprint_vrij.step` is de veer zoals ze geprint wordt.

---

# (v3.2, ongewijzigd behalve de klauwveer)

# Kruisboog-release v3: zoveel mogelijk onderdelen van het trebuchetslot, ronde maten en i = 192

Kruisboog_release_v2 is niet aangepast. v3 staat in een nieuwe map.

![overzicht](renders/1_iso_vergrendeld.png)

## Wat is er anders dan v2
- **Hergebruik.** De pennen, borgclips, veiligheidspin, searrol, linkpen, searveer, solenoïdegroep en plunjerkap zijn **dezelfde onderdelen (en STL's) als bij het trebuchetslot v12**. Ze staan alleen op een andere plaats.
- **Trekdraden in plaats van een link.** Dat is hetzelfde principe als v12: een draad kan trekken maar niet klemmen. Er zijn 2 draden:
  - L → B: van de linkpen op de sear naar hefboom H;
  - C → kap: van hefboom H naar de plunjerkap.
- **Ronde maten.** Elke hefboomverhouding is een geheel getal.
- **Breder.** Klauw, sear en hefboom H zijn 16 mm breed, de wanden 8 mm dik. Dat is hetzelfde als het trebuchetframe, zodat de pennen en lagers van de trebuchet passen. Bij P1 zijn er sinds v3.1 geen lagers meer.
- **Nieuwe klauwveer.** Bij het nakijken bleek dat de klauwveer van v2 de hiel alleen raakte bij de overslag (vanaf 1,95°). Hij kon de klauw dus niet open houden. In v3 duwt een drukveer met een geprinte stoter tegen de onderkant van de hiel, over de volle 0–60°. De huls van die veer is meteen ook de overslag-aanslag. Daardoor is de overslagpen weg.

![hergebruik](renders/5_hergebruik.png)
*Blauw = onderdeel van het trebuchetslot, oranje = nieuw.*

## Maten en reductie
x = naar de boog, z = omhoog, P1 is de oorsprong (mm).

| Punt | Plaats | Betekenis |
|---|---|---|
| P1 | (0 ; 0) | draaipunt klauw |
| koord | middelpunt (−2,75 ; 9,42) | moment van de koord op de klauw = F · 10 mm (zie v3.2) |
| S (searrol) | (40 ; −19) | arm van F_t op de klauw: 40 |
| P2 | (41,5 ; −59) | draaipunt sear, 1,5 rechts van S (zelfborging) en 40 onder S |
| L (linkpen) | 24 boven P2 | arm van de draad op de sear |
| P3 | (82 ; −25) | draaipunt hefboom H |
| B, C | 10 en 30 onder P3 | draad naar L, draad naar de plunjer |

| Stap | Verhouding | i |
|---|---|---|
| klauw | 40 / 10 | **4** |
| sear | 24 / 1,5 | **16** |
| hefboom H | 30 / 10 | **3** |
| **totaal** | 4 · 16 · 3 | **i = 192** |

## Update v3.2: de koord zit vast in de klauw (en de klauw laadt vanzelf)
![klauw v3.2](renders/6_klauw_v32.png)

**Waarom.** In v3.1 stonden beide vingers recht en lag de koord los boven de wanden. Hij kon dus in twee richtingen wegglippen: omhoog over de voorvinger, en bij het laden achteruit over de achtervinger.

| Wat | v3.1 | **v3.2** | Effect |
|---|---|---|---|
| Voorvinger | recht | **helt 12° over de koord** (ondersnijding) | F drukt de koord omlaag met F · tan 12° = 0,21 · F; hij kan niet over de vinger omhoog |
| Wanden | 0,75 mm onder de koord | **bovenkant = onderkant koord** (z = 7,67) | de koord rust op de wanden en glijdt erover bij het laden |
| Achtervinger | 10,5 hoog, schuin | **14,5 hoog, 13 mm recht vlak** | in de dichte stand steekt hij 1,8 mm boven de koord uit; de koord kan er niet achteruit over |
| Klauw open | 50° | **60°** (open-aanslag verplaatst) | de schuine voorvinger zakt helemaal onder de koord: vrij vanaf 54,5°, dus 5,5° marge |
| Klauwveer | L0 32 mm | **L0 40 mm** (zelfde huls en stoter) | de stoter volgt de hiel nu 15,65 mm |

- **Reductie blijft i = 192.** Het contactpunt van de koord ligt zo dat het moment op de klauw precies F · 10 mm is: 9,779 + 1,038 · tan 12° = 10,00.
- **Naaf r 7,5 en geen 608 bij P1** (uit v3.1) blijven. Pen P1 zit vast in de klauw en draait in een gat van Ø8,2 in de wanden. Met de grote naaf (r 12) botste een recht teruggetrokken koord op de naaf en sloot de klauw niet.
- **Controle.**
  - 2D-simulatie op de CAD-doorsnede, in stapjes van 0,05 mm: bij het laden en het vuren is er geen overlap tussen klauw en koord.
  - Bij het laden duwt de achtervinger de koord nooit omhoog: de opwaartse component is hoogstens 0,04 · de duwkracht (bij de overslag).
  - In 3D raakt de koord geen pen of clip. De hoogste clip zit op 7,55 mm, de onderkant van de koord op 7,67 mm.
- **Let op bij de montage.** De bovenkant van de wanden is nu het glijvlak van de koord: schuur die glad, en zet het slot zo dat de koord van de boog er net op rust.

## Werking
1. **Vergrendeld.** De koord trekt aan de klauw. De staart rust op de searrol.
   - Omdat P2 1,5 mm rechts van S ligt, duwt F_t de sear **tegen zijn aanslag**: hij borgt zichzelf, ook zonder stroom.
   - De veiligheidspin zit 0,5 mm naast de searrol.
2. **Vuren.**
   - De solenoïde trekt de plunjer in.
   - De draad C → kap trekt C mee, en hefboom H draait.
   - B trekt via de draad L → B de sear mee.
3. **Dode punt.** Bij 2,15° (plunjer 2,70 mm) neemt de staart het over: hij duwt de sear open tot 20,85°. Beide draden hangen dan slap.
4. **Gelost.** De klauw draait open tot zijn aanslag (60°) en de koord vertrekt (vrij vanaf 54,5°). De klauwveer houdt de klauw open, en de sear rust tegen de staart.
5. **Laden.** De koord wordt recht teruggetrokken, glijdend over de bovenkant van de wanden, bv. met een motor.
   - Hij gaat over de naaf en raakt de achtervinger bij x = 2,8 mm. Dat punt ligt boven P1, dus de klauw draait dicht.
   - Bij x = −7,1 mm staat de klauw 2,1° voorbij de vergrendelde stand (overslag). Daar rust de hiel op de klauwveerhuls.
   - De searveer zet de sear terug op zijn aanslag, en de draden trekken hefboom H en de plunjer mee terug.
6. **Vergrendeld.**
   - De koord gaat terug naar voor tot tegen de voorvinger (x = −2,75 mm). Hij trekt de klauw 2,1° terug, tot de staart op de searrol rust.
   - Daarna kan de veiligheidspin terug. Zolang de klauw open staat, zit de searrol in de weg, dus de pin kan dan niet terug.

![vergrendeld](renders/2_zij_vergrendeld.png)
![gelost](renders/3_zij_gelost.png)

## Eis 1: zelfborging
- De koord drukt de staart met F_t = F / 4 op de rol.
- De werklijn ligt Z_b = 1,5 mm naast P2, zodat de sear naar zijn aanslag draait:
  M = F_t · Z_b = F/4 · 1,5 = **0,375 · F N·mm**, dicht.
- Voor elke F > 0 blijft het slot dus dicht, ook zonder stroom.

## Eis 2: lossen met de solenoïde
| Grootheid | Formule | Waarde |
|---|---|---|
| Dode punt sear | θ_d = Z_b / 40 | 0,0375 rad = **2,15°** |
| Slag aan L | s_L = 24 · θ_d | **0,90 mm** |
| Slag van de plunjer | s_sol = 3 · s_L | **2,70 mm** (beschikbaar: 4,5 mm) |
| Veiligheidspin blokkeert na | 0,5 / 40 rad | **0,72°** (s_sol = 0,90 mm < 2,70 mm) |
| Startkracht solenoïde | F_sol = (F + F_kv) / 192 + M_sv / (24 · 3) | **(F + 3,7 N) / 192 + 0,102 N** |
| Kracht om de plunjer terug te zetten | M_sv / (24 · 3) | 0,10 N (vergrendeld) tot 0,27 N (open) |

- M_sv = 7,3 N·mm is het moment van de searveer op zijn aanslag. Het is dezelfde veer als bij de trebuchet.
- F_kv = 3,7 N: de klauwveer duwt de klauw open met 2,4 N op 15,5 mm. Dat is 37 N·mm, en gedeeld door de koordarm van 10 mm komt dat neer op 3,7 N extra koordkracht.

**Grootste F die de solenoïde kan lossen** (MCSMO-0630, marge 1,5):

| Spanning | Kracht bij 4,5 mm luchtspleet | F_max = 192 · (F_s / 1,5 − 0,102) − 3,7 |
|---|---|---|
| 24 V | ≈ 1,3 N | **≈ 143 N** |
| 12 V | ≈ 0,32 N | ≈ 18 N |

- v2 had i = 210 (3,6 · 16,7 · 3,5), met maten die niet rond waren, en rekende zonder de veerterm: ± 180 N bij 24 V.
- Op dezelfde manier gerekend geeft v3 192 · 0,867 ≈ 166 N. Het verschil komt van de iets kleinere i.
- De 143 N in de tabel is de eerlijkere waarde, omdat de veren meegerekend zijn.

**Terugzetten van de plunjer.** Dat gebeurt via de draden, met maar 0,10 N in de vergrendelde stand. Door hefboom H is dat 3 keer minder dan bij de trebuchet.
- Meet of het restmagnetisme van de plunjer kleiner is.
- Is het groter, gebruik dan de stijvere searveer (`sear_leaf_spring_printed_strak`, de reserve van de trebuchet). Dat verhoogt wel de 0,102 N in F_sol.

## Sterkte (16 mm breed, PETG/ABS)
| Onderdeel | Belasting | Spanning | Bij F = 143 N |
|---|---|---|---|
| voorvinger klauw boven de naaf (7,5 × 11,5 door de pijlgleuf, arm 2,3) | buiging door F / cos 12° | 0,021 · F MPa | 3,0 MPa |
| wanden (koord drukt erop) | 0,21 · F | – | 30 N op 2 wanden van 8 mm |
| pen P1 Ø8 (dubbele afschuiving) | ≈ 1,03 · F | 0,010 · F MPa | 1,5 MPa |
| sear (14 breed, bij de sleuf 2 × 3,75 × 14) | druk door F/4 | 0,002 · F MPa | 0,3 MPa |
| searrol 608 | F/4 | – | 36 N (lager kan 1370 N statisch) |
| draad L → B / C → kap | 3 · F_sol / F_sol | – | 2,6 N / 0,87 N (Dyneema ≥ 150 N) |

Alles blijft ruim onder 20–30 MPa. Kies je later een sterkere solenoïde, zodat F een paar honderd N wordt, maak dan pen P1 in staal (Ø8 zilverstaal, zoals de rolas).

## Onderdelen
**Nieuw printen** (`Printbestanden/`, PETG of ABS, 6 wanden, 40 % infill; stoter 100 %):

| Bestand | Aantal |
|---|---|
| wand_L, wand_R | 1 + 1 (plat printen) |
| klauw, sear, hefboom_H | 1 elk (plat, 16 mm hoog) |
| eindwand | 1 |
| afstandsbus | 5 |
| klauwveer_huls, klauwveer_stoter, klauwveer_zigzag_geprint | 1 elk (v4, zie bovenaan) |

**Zelfde STL als het trebuchetslot** (map `04_Trebuchet/Armslot_v12/Printbestanden` of `print/`):

| Onderdeel trebuchet | Gebruik in v3 | Aantal |
|---|---|---|
| pen_P1_haak_d8 + borgclip_P1_haak | pen P1 (klauw) | 1 |
| pen_P2_sear_d8 + borgclip_P2_sear | pen P2 (sear) | 1 |
| pen_aanslag_sear_d6 + borgclip_aanslag_sear | searaanslag, klauw-open-aanslag, pen P3 | 3 |
| pen_linkpen_d4 | linkpen L | 1 |
| pen_searveer_voet_d4 + sear_leaf_spring_printed | searveer | 1 |
| safety_handle | handvat veiligheidspin | 1 |
| plunjerkap (v12) | kap op de plunjer | 1 |
| solenoid_plate, solenoid_slede | solenoïdehouder (met slede, ± 5 mm) | 1 elk |

**Kopen**

| Wat | Aantal |
|---|---|
| 608-2RS | 3 (2 voor P2 in de wanden, 1 searrol); P1 draait zonder lager (zie v3.2) |
| zilverstaal Ø8: rolas 16 mm, veiligheidspin 55 mm | 1 + 1 |
| solenoïde MCSMO-0630 + M3x16 en moeren (zoals trebuchet) | 1 + 8 bouten, 4 moeren |
| M4x40 + moer | 9 (5 bussen, 2 klauwveerhuis, 2 eindwand) |
| Dyneema vislijn Ø0,4–0,5, ≥ 15 kg | ± 20 cm |

## Instellen
1. Druk de kap op de plunjer. Knoop de draad C → kap (vrije lengte 6,5 mm) en de draad L → B (lus rond de linkpen, 38,5 mm tot B).
2. Leg de sear op zijn aanslag. Schuif de **slede** tot de luchtspleet 4,5 mm is, terwijl beide draden net strak staan.
3. Controle: de sear moet in rust op zijn aanslag blijven. De draden mogen hem er niet aftrekken.

## Controle in CAD
- **Assemblage.** Geen overlap, behalve de bedoelde passingen: de veiligheidspin in het handvat en de 4 M3-bouten in de wanden (draad in een gat van Ø2,7). Hetzelfde gebeurt bij de trebuchet.
- **Klauw/rol.** In rust raken ze elkaar (afstand 0). De sear staat 0,03 mm van zijn aanslag.
- **Sear.** Van 0 tot 24° raakt hij niets (de veiligheidspin is dan uit). De klauw kan pas voorbij als de sear minstens 20,85° open staat.
- **Klauw.** Van 0 tot 60° is hij vrij. De open-aanslag raakt bij 60°, de overslag op de huls bij 2,1°. De stoter volgt de hiel van −0,65 tot +15,65 mm.
- **Hefboom H.** Van 0 tot 8,63° raakt hij niets. De plunjerkap past met 1 mm speling door de eindwand.
- **Zelf nakijken.** Fusion-scripts in `Fusion_scripts/` (zie `FUSION_STAPPEN_v3.md`).
