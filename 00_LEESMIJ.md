# GIP van Manu Crets (Farmafly): overzicht van de map

Heringedeeld op 14 december 2026. Er is alleen verplaatst of gekopieerd, niets verwijderd. De lijst van de verplaatsingen staat in `99_Archief/Updates_2026-12-14/Herindeling_2026-12-14.md`.

## De mappen
| Map | Wat erin zit |
|---|---|
| `01_GIP_document/` | **alles wat in het document staat**: het document, de figuren, de foto's uit Fusion, de werktekeningen, de datasheet, en `Voor_later/` |
| `02_Actueel_ontwerp/` | **de nieuwste versies**, per onderzoeksvraag (zie hieronder) |
| `03_Bronnen/` | de bronnen als pdf en de foto's van trebuchets |
| `04_Bestellingen/` | bestellijsten en het componentenoverzicht |
| `05_Projectiel/` | nog leeg, voor later |
| `80_Oudere_versies/` | oudere ontwerpen (armslot v10 en v11, kruisboog v1 tot v3), oude tekeningen en rekennota's |
| `99_Archief/` | alles wat vervangen is, per datum (`Updates_...`) |
| `Bestellijst/`, `Trebuchet/`, `Claude outputs/` | mappen van de Claude-app: laten staan (zie onderaan) |

## 02_Actueel_ontwerp
| Wat | Waar |
|---|---|
| **Onderzoeksvraag 1: releasesysteem** | `OV1_Releasesysteem/` |
| Armslot trebuchet **v13 rev. B** (bladveren, zigzagveer, schouderbout, borgringen, trip-paaltje vrijgemaakt) | `OV1_Releasesysteem/Trebuchet_Armslot_v13/` |
| Kruisboogslot **v4** (geprinte klauwveer) | `OV1_Releasesysteem/Kruisboog_v4/` |
| **Onderzoeksvraag 2: lier (het systeem dat de arm spant)** | `OV2_Lier/` |
| Lier **v4** (geprinte schroefveer) + slot v13 op één basisplaat, DXF voor de lasercutter | `OV2_Lier/Lier_v4_en_slot_op_basisplaat_v3/` |
| Testopstelling om de liermotor te meten | `OV2_Lier/Testopstelling_liermotor_v2/` |
| Onderzoek: wat moeten we doen voor januari | `OV2_Lier/Onderzoek/` |
| Werktekeningen voor de werkplaats (7 stalen delen + 3 controlebladen basisplaat) | `Werktekeningen_werkplaats_v3/` |
| **Alles om te printen, per printplaat** (8 platen, 3MF + STL, rood = support; nagekeken tegen de assemblies) | `Printplaten/` |
| **Code voor de Arduino** (meting van de liermotor, lier en slot, met toestandsdiagram en aansluitingen) | `Software/` |
| Volledige trebuchet **v3** (met slot v13, lier v4 en basisplaat). **Let op:** de koppeling van de lier botst met het rechter zijframe, zie de LEESMIJ daar | `Trebuchet_volledig_v3/` |
| Fusion-scripts (joints, foto, animatie), ook `Treb13_1_Joints` voor v13 | `Fusion_scripts/` |
| Video's van de werking | `Videos/` |

**Fusion-scripts:** de map `Fusion_scripts` is niet verplaatst, dus de scripts in Fusion blijven werken. Het nieuwe script `Treb13_1_Joints` moet je één keer toevoegen (Utilities → Add-Ins → Scripts and Add-Ins → **+**).

Het GIP-document beschrijft nog **armslot v12**. Die staat in `99_Archief/Updates_2026-12-14/Trebuchet_Armslot_v12/`.

## Maakwijze
- **3D-geprint:** frame, wanden, pal, haak, klauw, sear, hefboom H, pennen P1, P2 en P3, aanslagpennen, de delen van de lier en **alle veren** (ook de veer van de lier sinds v4).
- **Staal, gemaakt (BSO):** pen Q, vangpen (schouderbout), veiligheidspin, assen van de searrollen, aanslagstaaf, steekpen en dwarspen van de lier. Zie `Werktekeningen_werkplaats_v3/`.
- **Gekocht:** lagers, bouten, moeren, borgringen, inzetmoeren, solenoïde MCSMO-0630S12STD, vislijn voor de trekdraden, touw.

## Nog te doen door Manu
1. In het GIP-document: figuur 1 (a), 7, 17 en 19 opnieuw uit Fusion met v13; "versie 12" wordt "versie 13".
2. Voorwoord, vakopdrachten, onderzoeksvraag 2 en 3, hoofdstuk 2 en de conclusie.
3. Kiezen hoe de lier in de volledige trebuchet past (zie `Trebuchet_volledig_v3/LEESMIJ.md`).
4. De motor fotograferen en meten (kegel van de as, gatenpatroon), daarna past Claude de motorbok aan.

## Mappen van de Claude-app
- `Claude outputs/`: hier zet de app de bestanden die je in de chat krijgt. De vorige downloads staan in `99_Archief/Updates_2026-12-14/Downloads_Claude_outputs/`.
- `Bestellijst/` en `Trebuchet/arm_lock_inventor/`: lege mappen die aan de chat gekoppeld zijn.
