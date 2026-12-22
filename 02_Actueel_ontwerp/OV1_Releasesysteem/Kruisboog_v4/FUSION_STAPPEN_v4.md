> **v4 (17-11-2026):** zelfde stappen als v3.2. Open `Kruisboog_release_v4_Assemblage.step` (52 onderdelen). De klauwveer is nu de geprinte zigzagveer `klauwveer_zigzag_geprint`; huis en stoter heten nog `klauwveer_huls` en `klauwveer_stoter`. De video's van v3 tonen nog de oude veer.

# Fusion 360: kruisboog-release v3 (v3.2: koord vast in de klauw, klauw laadt vanzelf) laten bewegen en er een video van maken

Twee scripts in `Fusion_scripts/`:

- `Kruisboog_Joints_v3`: zet vast wat vast moet en geeft de bewegende onderdelen joints met limieten.
- `Kruisboog_Animatie_v3`: speelt de volledige cyclus af en slaat elk beeld op voor een video.

De scripts van v2 zijn niet aangepast.

## 1. STEP openen
1. **File → Open → Open from my computer…** → kies `Kruisboog_release_v3_Assemblage.step`.
2. Wacht tot Fusion klaar is (54 onderdelen) en verschuif niets.

## 2. Joints maken
1. **Utilities → Add-Ins → Scripts and Add-Ins** (Shift+S) → tabblad **Scripts** → groene **+** → kies de **map** `Fusion_scripts/Kruisboog_Joints_v3`.
2. Selecteer **Kruisboog_Joints_v3** → **Run** → **Yes**.
3. Sla het design op (Cmd+S).

| Onderdeel | Joint | Beweging (positief = echte openrichting) |
|---|---|---|
| wand_L | gegrond | – |
| wand_R, eindwand, afstandsbussen, klauwveer-huls, drukveer, solenoïdeplaat + flensbouten, vaste pennen + clips, lagers, searveer | Rigid aan wand_L | – |
| klauw (+ pen P1, clip) | Revolute rond P1 | −2,1 (overslag) … 60° (open-aanslag) |
| sear (+ pen P2, rolas, linkpen, draad L → B) | Revolute rond P2 | 0 (aanslag) … 21° |
| hefboom H (+ draad C → kap) | Revolute rond P3 | 0 … 8,63° (= 4,5 mm plunjerslag) |
| solenoïde-slede (+ solenoïde, bouten) | Slider (x) | −5 … 5 mm (luchtspleet instellen) |
| plunjer (+ kap) | Slider (x) | 0 … 4,5 mm de spoel in |
| klauwveer-stoter | Slider (z) | −0,7 … 15,7 mm |
| safety handle (+ veiligheidspin) | Slider (y) | 0 … 40 mm eruit |
| searrol | Revolute, vrij | – |

- Alles heet `KB3_…` en wordt bij een nieuwe run eerst verwijderd. De draairichting test het script zelf.
- Fusion kent geen contact tussen onderdelen. De klauw kan in het echt pas open als de sear minstens 20,85° weg is.

## 3. Animatie en video
1. Voeg de map `Fusion_scripts/Kruisboog_Animatie_v3` toe en run **Kruisboog_Animatie_v3**.
2. De cyclus duurt 19,4 s (twee keer trager dan in het script). De camera rijdt mee:

| Tijd in de video | Wat beweegt |
|---|---|
| 0 – 4,4 s | vergrendeld, veiligheidspin eruit |
| 4,4 – 5,4 s | VUUR: plunjer → hefboom H → draad → sear voorbij het dode punt, draden slap |
| 5,4 – 7,8 s | de koord duwt de voorvinger weg, de klauw draait open (koord vrij vanaf 54,5°, aanslag op 60°), de klauwveer houdt de klauw open |
| 8,6 – 13,2 s | LADEN (dichtbij de klauw): de koord wordt recht teruggetrokken over de bovenkant van de wanden, duwt de achtervinger, de klauw draait dicht tot de overslag (−2,1°), de sear klikt terug |
| 14,2 – 15,4 s | de koord gaat terug naar voor en trekt de staart op de searrol: vergrendeld |
| 16,8 – 19,4 s | veiligheidspin terug, slotbeeld |

- De koord is een rode hulpcilinder (`KB3_koord`). De trekdraden worden als rode lijnen getekend, strak of doorhangend.
- Na afloop wordt alles opgeruimd en staat alles terug in de vergrendelde stand.
- Instellingen bovenaan het script zijn dezelfde als bij de trebuchet: `SLOW`, `CAMERA`, `CAM_ZOOM`, `SAVE_FRAMES`, `GHOST`.
- Met `SAVE_FRAMES = True` komen de beelden in `video_frames/`. Daarna:
  1. open de Terminal in de map `Kruisboog_Animatie_v3`;
  2. typ `python3 maak_video.py`;
  3. je krijgt `Kruisboog_Animatie_v3.mp4` en een versie met ondertitels.

  Of zeg "klaar", dan maak ik de video.

## 4. Als er iets misloopt
| Probleem | Oplossing |
|---|---|
| "NIET gevonden: …" | Fusion heeft namen veranderd. Stuur me de lijst uit het venster. |
| "niet meer op hun STEP-positie" | Open de STEP opnieuw, verschuif niets en run meteen. |
| "Joints niet gevonden" | Run eerst `Kruisboog_Joints_v3`. |
| Een joint draait verkeerd | Stuur me `Kruisboog_Animatie_v3_log.txt` (in de scriptmap). |


## 5. Klauw beweegt niet? Gebruik `Kruisboog_Presentatie_v3` (zonder joints)
Dit script heeft geen joints nodig. Het draait en schuift de onderdelen zelf, met dezelfde cyclus, camera, koord en draden als `Kruisboog_Animatie_v3`.
1. Open `Kruisboog_release_v3_Assemblage.step` en verschuif niets. Joints uit `Kruisboog_Joints_v3` mogen erin staan: het script zet ze tijdens de presentatie even uit (suppress) en daarna weer aan.
2. Voeg de map `Fusion_scripts/Kruisboog_Presentatie_v3` toe en run **Kruisboog_Presentatie_v3**.
3. Eerst test het script of de klauw 10° kan draaien. Lukt dat niet, dan stopt het en schrijft het in `Kruisboog_Presentatie_v3_log.txt` wat de klauw vasthoudt.
4. Met `SAVE_FRAMES = True` komen de beelden in `video_frames/`. Zeg "klaar", dan maak ik de video.


## 6. Nieuw joints-script: `Kruisboog_Joints_v3b`
Gebruik dit in plaats van `Kruisboog_Joints_v3`. Het maakt dezelfde joints met dezelfde namen, dus `Kruisboog_Animatie_v3` werkt er gewoon mee. Wat het anders doet:
1. Het verwijdert eerst **alle** joints en rigid groups die aan deze onderdelen hangen, ook oude van andere scripts (bv. de `KB_`-joints van v2). Je ziet eerst de lijst en klikt dan op Yes.
2. Het zet alles los van de grond, behalve wand_L.
3. Het maakt eerst de bewegende joints. Voor de draaias neemt het het gat in het onderdeel zelf; lukt dat niet, dan een punt op de as. Na elke joint test het of het onderdeel echt beweegt.
4. Pas daarna maakt het de vaste joints (pennen, clips, ...). Zet een vaste joint iets vast, dan verwijdert het script hem weer en meldt het welke dat was.
5. Op het einde zet het de limieten.

Run daarna `Kruisboog_Animatie_v3`. Staat er in het eindvenster toch "BEWEEGT NIET", stuur me dan `Kruisboog_Joints_v3b_log.txt`.
