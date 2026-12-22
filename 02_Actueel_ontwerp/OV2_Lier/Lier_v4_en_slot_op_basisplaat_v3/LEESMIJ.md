# Lier v4 en slot v13 op één basisplaat, v3 (14-12-2026)

Zelfde als `Slot_en_lier_op_basisplaat_v2`, maar met **lier v4**: de stalen drukveer in het penhuis is vervangen door een **geprinte schroefveer**. Zo zijn nu echt alle veren 3D-geprint.

![lier v4](lier_v4_koppeling.png)

## Wat er veranderd is aan de lier

| Onderdeel | v3 | v4 |
|---|---|---|
| Drukveer in het penhuis | staal, draad Ø0,8, buiten Ø9,6 (gekocht) | **geprint**, rechthoekige draad 2,5 × 1,2 mm, binnen Ø7, buiten Ø12, 10 windingen, gesloten einden |
| Penhuis (koppelschijf) | Ø16, boring Ø10,4, 35 lang | **Ø18, boring Ø12,4, 45 lang** (plaats voor een zachtere veer) |
| Steekpen | Ø5 × 59,5 | **Ø5 × 69,5** (FF-ST-06 rev. B), dwarsgat blijft op 20 mm van het knopeind |
| Knop | | 10 mm verder naar buiten, verder gelijk |

Waarom langer: met de knop trek je de pen 9,3 mm uit. In het oude penhuis (17,5 mm veerlengte) zou een geprinte veer daarbij te veel vervormen. Met 27,5 mm veerlengte blijft de spanning laag.

## Berekening van de veer

Schroefveer met rechthoekige draad (breedte $a$ = 2,5 mm radiaal, dikte $c$ = 1,2 mm axiaal), gemiddelde straal $R$ = 4,75 mm, $n$ = 10 windingen, PETG $G \approx 743$ MPa:

$$k = \frac{G\,\beta\,a\,c^3}{2\pi\,n\,R^3},\qquad \tau_{max} = K\,\frac{F\,R}{\alpha\,a\,c^2},\qquad K = \frac{4C-1}{4C-4} + \frac{0{,}615}{C},\quad C = \frac{2R}{a}$$

| | waarde |
|---|---|
| $k$ | 0,114 N/mm (9,7 werkzame windingen) |
| vrije lengte | 33,8 mm (zo printen) |
| in rust (pen in de trommel) | 27,5 mm, 0,72 N |
| knop uitgetrokken (9,3 mm) | 18,2 mm, 1,78 N |
| grootste schuifspanning | ongeveer 13 MPa |
| windingen raken elkaar niet | bij 18,2 mm nog 0,26 mm tussen de windingen |

## Printen
- `drukveer_geprint_schroefveer`: PETG, 100 % infill, **staand** (as verticaal, zoals de STL). De windingen hangen bijna horizontaal over: gebruik boomsupport en knip die daarna weg. Print er 2 en kies de beste.
- `koppelschijf_met_penhuis` opnieuw printen (langer en wijder penhuis).
- Naaf, trommel, knop en motorbok zijn niet veranderd.

## Bestanden
| Map / bestand | Inhoud |
|---|---|
| `Slot_v13_en_Lier_v4_op_basisplaat.step` | volledige assemblage (192 onderdelen), alle metalen delen in dezelfde staalkleur |
| `Onderdelenlijst_samen.csv` | lijst, kolom "staal" |
| `Printbestanden_lier/` | alle geprinte delen van de lier (STL + STEP) en `testplaatje_kegel.stl` |
| `Lasersnijden/`, `Basisplaat_STEP/` | basisplaat: niet veranderd sinds v2 (rev. B) |
| `Script/` | `build_lier_v4.py`, `export_samen_v3.py`, `build_plaat.py` |

Bevestiging op de bodemplaat (7 × M5 × 45), de verschoven gaten 9, 10, 11 en het armslot v13: zoals in v2.

Gecontroleerd: geen overlap in de lier, behalve de bedoelde persing van de naaf op de motoras.

## Rev. B (14-12-2026, avond)

- **Schroefveer:** de eindringen zijn 1,6 mm dik (was 1,2 mm). Zo zit elke ring 0,4 mm in de eerste en de laatste winding en zitten ring en veer echt aan elkaar vast. Bij 1,2 mm raakten ze elkaar alleen op een lijn. De windingen, de vrije lengte (33,8 mm) en de lengte in het penhuis (27,5 mm) zijn gelijk gebleven.
- Omdat een stukje van de eerste en de laatste winding nu in de ring zit, werken er 9,7 windingen in plaats van 10. De veer is daardoor 3 % stijver: de tabel hierboven is aangepast.
- Het 3D-model, de STEP van de assemblage, de testopstelling en de STL op printplaat 08 zijn nu gelijk.
- De vorige toestand staat in `99_Archief/Updates_2026-12-14/Lier_v4_en_slot_op_basisplaat_v3_revA/`.
- In de assemblage zit ook het trip-paaltje van armslot v13 rev. B.
- **Let op:** in de volledige trebuchet steekt de koppeling (penhuis en knop) door het rechter zijframe. Zie `02_Actueel_ontwerp/Trebuchet_volledig_v3/LEESMIJ.md`.
