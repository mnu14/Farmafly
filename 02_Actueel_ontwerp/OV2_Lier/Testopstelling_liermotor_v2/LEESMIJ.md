# Testopstelling liermotor v2 (14-12-2026)

Zelfde opstelling als v1 (de uitleg hieronder geldt nog), met 2 wijzigingen:

1. **Lier v4**: geprinte schroefveer in een langer penhuis, steekpen Ø5 × 69,5 (zie `../Lier_v4_en_slot_op_basisplaat_v3/LEESMIJ.md`).
2. Alle metalen delen hebben dezelfde staalkleur, ook de emmerhengsel, de S-haak en de gewichten.

3. Rev. B (14-12-2026, avond): de schroefveer van de lier heeft eindringen van 1,6 mm (zie de LEESMIJ van de lier). Verder niets veranderd; de vorige STEP staat in `99_Archief/Updates_2026-12-14/Testopstelling_liermotor_v2_revA/`.

Gecontroleerd: dezelfde bedoelde overlappen als in v1 (naaf op de motoras, touw in de S-haak, S-haak in het hengsel).

De printbestanden van de lier staan in `../Lier_v4_en_slot_op_basisplaat_v3/Printbestanden_lier/`.

---

# Testopstelling liermotor v1 (14-12-2026)

Een testbank om de Bosch 058 DHP 24 V te meten (onderzoeksvraag 2), met de echte lier v3. Zo test je meteen de motorbok, de trommel en de steekpen die later op de trebuchet komen.

## Bestanden

| Bestand | Wat |
|---|---|
| `Testopstelling_liermotor_v2.step` | de hele opstelling (70 onderdelen), in mm |
| `Onderdelenlijst_testopstelling.csv` | alle onderdelen met maakwijze |
| `Printbestanden/` | katrolsteun, houder hallsensor, meetbakje, voet meetlat (STL). De lier zelf: zie `../Lier_v4_en_slot_op_basisplaat_v3/Printbestanden_lier` |
| `testplaat_boorpatroon.dxf` | boorpatroon van de testplaat (multiplex 18 mm, 310 × 170 mm) |
| `Beelden/` | 4 voorbeeldbeelden |
| `Script/` | CadQuery-scripts |

## Opbouw

1. **Testplaat** (multiplex 18 mm) met 2 lijmklemmen aan de rand van een tafel.
2. **Lier v3** op de testplaat: motor in de geprinte motorbok, trommel met steekpen. Zelfde boutgaten en moeren (M6, zeskant onderaan in de plaat) als op de basisplaat.
3. **Meetkatrol** aan de tafelrand: dezelfde katrol, hetzelfde 608-lager en dezelfde bout M8 × 40 als de grondkatrol van het slot, in een nieuwe geprinte **katrolsteun** (4 × M6).
4. Het touw loopt horizontaal van de onderkant van de trommel naar de bovenkant van de katrol en hangt dan verticaal naar een **emmer met gewogen schijven** (S-haak).
5. **Meetlat** van 1 m op een geprinte voet naast het touw: hoogte aflezen op video.
6. **Vangbak met schuim** onder de emmer.
7. **Toerental:** een magneet Ø6 × 2 op de rand van de koppelschijf en een hallsensor in een geprinte houder eronder. De koppelschijf draait met de motoras mee, dus je meet het toerental van de motor ook als de trommel ontkoppeld is.
8. **Meetbakje** voor de Arduino, de ACS712 en de zekering. De 24 V-voeding staat op de tafel.

## Wat je ermee meet

| Meting | Hoe |
|---|---|
| Nullast $n_0$, $I_0$ | steekpen uit, motor 30 s laten draaien, hallsensor telt |
| Belast: $F$, $M$, $n$, $I$ | emmer met gekende massa $m$ ophijsen over minstens 0,5 m; $F = m \cdot g$, $M = F \cdot r$ met $r = 21{,}5$ mm (één laag touw) |
| Vermogen en rendement | $P_1 = U \cdot I$, $P_2 = \dfrac{2\pi M n}{60}$, $\eta = \dfrac{P_2}{P_1} = \dfrac{m g \Delta h}{U I t}$ |
| Zelfremming | zwaarste massa halverwege, 24 V uit, merkteken op het touw, 5 min wachten, op de plaat tikken |
| Ontkoppelen | emmer in de vangbak (touw slap), pen uit, touw met de hand afrollen |

Doe elke meting 5 keer en begin licht (1 kg), dan stap voor stap zwaarder. Het volledige meetprotocol staat in `../Onderzoek/Onderzoek_wat_moeten_we_doen.pdf`.

## Veiligheid (lees dit eerst)

- **Zekering in de 24 V-leiding** (traag, kies de waarde na de eerste metingen) en een **noodstop** die de 24 V onderbreekt.
- Een wissermotor kan bij blokkeren veel kracht geven (bij een vergelijkbaar Bosch-type zou dat ongeveer 1400 N aan het touw zijn, schatting). Touw Ø3, de geprinte trommel en de katrolsteun zijn daar NIET op gemaakt. Begin met een lage PWM, laat de emmer nooit tegen de katrol trekken en stop op tijd.
- Hou je hoofd en handen uit de lijn van het touw. Draag een veiligheidsbril.
- Trek de steekpen **nooit** uit als de emmer hangt.
- Print de katrolsteun met veel wanden (6) en 100 % infill rond de as. Test eerst met hoogstens 5 kg.
- Blokkeerstroom niet op 24 V meten: meet de weerstand op 2 tot 3 V met stroombegrenzing en reken $I_A = U/R$.

## Nog te doen

- De motor is een plaatshouder. Na de foto's en de maten pas ik de motorbok aan.
- De hoogte van de tafel (750 mm) en de emmer (5 l) zijn een gok. De lengte van het touw kies je zelf.
