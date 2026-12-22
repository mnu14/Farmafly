# Fusion-scripts voor de nieuwe foto's (figuur 1, 7, 15 en 16)

Gemaakt op 17/11/2026. De oude scripts in `02_Actueel_ontwerp/Trebuchet_Armslot_v12/Fusion_scripts/` en `02_Actueel_ontwerp/Kruisboog_v4/Fusion_scripts/` zijn niet aangepast.

**Let op:** ik heb deze scripts nagerekend en laten lopen in een nagebootste Fusion (alle standen en de volledige animatie, zonder fouten), maar nog niet in je echte Fusion. Loopt er iets mis, stuur me dan het bestand `..._log.txt` dat naast het script komt te staan.

## Wat is er nieuw
- **De veren blijven in beeld en bewegen mee.** Vroeger verborg het script de veren, omdat een CAD-veer niet kan buigen. Nu tekent het script de veer opnieuw in de juiste vorm:
  - kruisboog: de geprinte klauwveer (zigzag) rekt uit met de stoter, de searveer buigt mee met de sear;
  - trebuchet: de haakveer (zigzag) rekt uit met de haak, de searveer buigt mee met de sear.
  - De pawlveren en de veer van de touwlossing blijven de gewone CAD-veren.
- **Niets wordt nog doorzichtig gezet of verborgen.** Dat doe jij zelf (rechtsklik op het onderdeel → Opacity Control).
- **Een script dat één stand zet en zo laat staan**, zodat je zelf het beeld kan draaien en een foto kan maken.

## De zes scripts
| Map | Voor | Wat het doet |
|---|---|---|
| `KB4_1_Joints` | kruisboog v4 | joints en limieten maken (één keer per design) |
| `KB4_2_Stand_foto` | kruisboog v4 | vraagt een stand, zet die en laat alles staan |
| `KB4_3_Animatie` | kruisboog v4 | speelt de hele cyclus af en bewaart de beelden voor een video |
| `Treb12_1_Joints` | armslot v12 | joints en limieten maken (één keer per design) |
| `Treb12_2_Stand_foto` | armslot v12 | vraagt een stand, zet die en laat alles staan |
| `Treb12_3_Animatie` | armslot v12 | speelt de hele cyclus af en bewaart de beelden voor een video |

## Stap voor stap
1. Open het design in Fusion.
   - Kruisboog: `Kruisboog_release_v4_Assemblage` (staat al in je Fusion).
   - Trebuchet: het design van `Trebuchet_Armslot_v12_Assemblage.step` of de transparante versie. De onderdelen moeten hun naam uit de STEP hebben (`frame`, `hook`, `sear`, ...).
2. Ga naar **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S), tabblad **Scripts**, klik op **+** en kies de map van het script. Doe dat voor de drie scripts van het mechanisme.
3. Run **..._1_Joints** en klik op **Yes**. Dat hoeft maar één keer. Sla het design daarna op.
4. Zet de behuizing doorzichtig (kruisboog: `wand_L`, eventueel `eindwand` en `klauwveer_huls`; trebuchet: `frame`).
5. Run **..._2_Stand_foto**. Typ het nummer van de stand en klik op OK.
6. Draai het beeld zoals je wil en maak je foto: **File → Capture Image**.
7. Voor de volgende foto: run het script opnieuw en kies een andere stand.
8. Klaar? Run het script nog één keer en kies **0**. Dan staat alles terug zoals het was.

## Welke stand voor welke figuur
| Figuur in het document | Script | Stand |
|---|---|---|
| 1a: armslot trebuchet | `Treb12_2_Stand_foto` | 1 |
| 1b: slot kruisboog | `KB4_2_Stand_foto` | 1 |
| 7a, 7b, 7c: armslot vergrendeld, dode punt, open | `Treb12_2_Stand_foto` | 1, 3 en 4 |
| 15a, 15b: kruisboog vergrendeld en open | `KB4_2_Stand_foto` | 1 en 4 |
| 16a, 16b, 16c: laden | `KB4_2_Stand_foto` | 5, 6 en 7 |

Wil je een stand ertussen, typ dan `t` en een tijd uit de animatie, bijvoorbeeld `t3.4`.

## Wat het script in je design zet
- Onderdelen die met `FOTO_` beginnen: de vervormde veren, de trekdraden (strak of doorhangend) en bij de kruisboog de rode koord. De stijve CAD-veer en de CAD-draden worden zolang verborgen, niet verwijderd.
- De joint-symbolen worden verborgen, zodat ze niet op de foto staan.
- Stand **0** verwijdert alle `FOTO_`-onderdelen, toont de CAD-veren en de joint-symbolen weer en zet alles vergrendeld.
- De vorm van je eigen onderdelen verandert niet.

## Hoe juist is de vorm van de veren
- De plaats van de uiteinden klopt met de CAD: de zigzagveer zit tussen zijn twee steunpunten, de searveer raakt de sear net.
- De vorm ertussen is een benadering: bij de zigzagveer kantelt elke poot evenveel, de searveer buigt gelijkmatig over zijn lengte. Het is geen sterkteberekening.

## Instellingen bovenaan elk script
| Instelling | Betekenis |
|---|---|
| `VEREN_MODE` | `'buigen'` (standaard), `'vast'` (CAD-veren blijven staan en bewegen niet) of `'verbergen'` (zoals vroeger) |
| `DRADEN` | `True`: de trekdraden worden strak of doorhangend getekend |
| `VERBERG_JOINTS` | `True`: joint-symbolen verbergen |
| `GHOST` | leeg: het script blijft van de doorzichtigheid af |
| `SAVE_FRAMES`, `SLOW`, `CAMERA`, `CAM_ZOOM` | alleen voor de video, zoals in de oude scripts |

## De foto's in het document
Zet de foto's in `01_GIP_document/Fotos_uit_Fusion/` met deze namen, dan zet ik ze in het document:
`fig01a.png`, `fig01b.png`, `fig07a.png`, `fig07b.png`, `fig07c.png`, `fig15a.png`, `fig15b.png`, `fig16a.png`, `fig16b.png`, `fig16c.png`.

## Nieuw (14-12-2026): Treb13_1_Joints voor armslot v13
- `Treb13_1_Joints`: dezelfde joints als Treb12_1, voor `Trebuchet_Armslot_v13_Assemblage.step` (bladveren, pen Q met borgringen, schouderbout, hefboom + zigzagveer). Voeg hem toe in Fusion met **+** zoals de andere.
- Daarna werken `Treb12_2_Stand_foto` en `Treb12_3_Animatie` gewoon (ze zoeken de onderdelen op naam). De melding in die scripts noemt nog "Treb12_1_Joints": negeer dat.
- De bladveren en de zigzagveer buigen in Fusion niet mee; de haakveer en de searveer wel.
- Rev. B (14-12-2026, avond): in `Treb13_1_Joints` zit het lager `608-2RS_grondkatrol` nu vast aan `rope_pulley` (het had geen joint). De vorige versie staat in `99_Archief/Updates_2026-12-14/Fusion_Treb13_1_Joints_revA/`.
