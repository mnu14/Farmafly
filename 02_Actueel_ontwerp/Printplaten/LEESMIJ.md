# Printplaten (14-12-2026, versie 3 rev. B, nagekeken)

Alle geprinte onderdelen van **armslot v13**, **lier v4** en de **testopstelling v2**, verdeeld over 8 printplaten: 68 onderdelen + 3 reserveveren + het testplaatje = 72 STL-bestanden.

- De platen passen op een bed van **250 × 250 mm** (8 mm rand).
- In elke map staat een **3MF** met alle onderdelen al op hun plaats en in de juiste printstand. De losse **STL**-bestanden liggen ook al goed.
- **overzicht.png**: links van boven, rechts schuin. **Rood = plek waar support komt.**
- Het kruisboogslot en de volledige trebuchet zitten er niet bij.

Algemeen: PETG, nozzle 0,4 mm, lagen 0,2 mm. Support: Z-afstand 0,2 mm en 2 à 3 interfacelagen (PETG plakt sterk aan zijn eigen support).

| Plaat | Wat | Stuks | Hoogste | Instellingen | Support |
|---|---|---|---|---|---|
| **01 Eerst: testplaatje kegel** | gaatjes om de kegel van de motoras te meten | 1 | 8 mm | 3 wanden, 20 % | geen. **Eerst printen**, daarna de naaf aanpassen |
| **02 Armslot grote delen** | frame, touwhuis (rechtop), trip-paaltje (liggend) | 3 | 142 mm | 6 wanden, 40 % gyroid. Brim 5 mm voor het touwhuis | alleen vanaf het bed |
| **03 Armslot mechanisme** | haak, sear, vork L en R, touw-sear, vinger, katrolbok, solenoïdeplaat, slede (op zijn kant), handvat, plunjerkap, touwveer: huls, deksel, stoter, hefboom | 15 | 52 mm | 6 wanden, 40 %. Brim voor de slede | boomsupport, ook op het model |
| **04 Pennen, clips, bussen** | 14 pennen, 9 borgclips, 6 afstandsbussen, touwring | 30 | 45 mm | **100 %**. Pennen rechtop op hun kop (zoals in de LEESMIJ van v12), brim 5 mm. Clips altijd PETG | geen |
| **05 Veren** | haakveer, searveer (+ 2 reserve), 2 bladveren pal, zigzagveer touw-sear | 7 | 15 mm | **100 %**, lijnbreedte 0,4 mm | geen |
| **06 Lier** | naaf, koppelschijf met penhuis, knop, motorbok (op zijn rug) | 4 | 82 mm | 6 wanden, 40 % | bijna geen (alleen in het penhuis) |
| **07 Testopstelling** | katrolsteun (op zijn voet), houder hallsensor, meetbakje, voet meetlat, 2 bussen meetkatrol | 6 | 53 mm | 6 wanden, 40 %. Katrolsteun 100 % | onder de voet van de katrolsteun |
| **08 Moeilijke support (BVOH)** | **pal**, trommel, katrolwiel armslot, meetkatrolwiel, schroefveer lier + 1 reserve | 6 | 36 mm | pal en veren 100 %, trommel en wielen 6 wanden 40 % | interface in **BVOH** als je een MMU hebt. Anders boomsupport |

Volgorde: begin met plaat 01. Pas de naaf aan na het meten van de kegel, en print dan pas plaat 06.

## Printstand: sterkte gaat voor
- **Pal:** ligt plat, met support eronder (hij heeft aan beide kanten een nok van 2,25 mm). Zo lopen de lagen langs de buiging. De pal is het zwaarst belaste geprinte deel, dus nooit rechtop printen. Schuur de onderkant daarna licht: de bladveren lopen er vlak naast.
- **Katrolsteun:** staat op zijn voet, zodat de lagen langs de armen lopen. Dat kost meer support (ongeveer 42 cm³), maar is sterker dan op zijn kant.
- Haak, sear, touw-sear, vinger en vorken liggen plat. Motorbok ligt op zijn rug: de touwkracht loopt dan in het vlak van de lagen.
- Frame en touwhuis staan rechtop. De trek loopt daar dwars op de lagen, maar de doorsnede is groot en de spanning dus klein.

## Goed om te weten
- **Schroefveer lier:** eindringen van 1,6 mm (ook in het 3D-model sinds rev. B). Elke ring zit 0,4 mm in de eerste winding, zodat ze echt vastzitten. Vrije lengte 33,8 mm, $k \approx 0{,}114$ N/mm.
- **`rope_sear.stl`:** bestaat uit 2 gesloten delen die elkaar raken (het lichaam en het plat stukje van het D-gat). De slicer maakt er één stuk van.
- **Haakveer en searveer:** de LEESMIJ van v12 zei ABS met 4 wanden. PETG met 100 % kan ook; de nieuwe veren van v13 zijn met PETG berekend.

## Nagekeken (14-12-2026)
- Elk geprint onderdeel uit de 3 assemblies staat één keer op een plaat; er staat niets op dat niet in een assembly zit.
- Volume, oppervlak en traagheid van elke STL zijn vergeleken met het onderdeel in de STEP: 62 gelijk, 6 veren in ontspannen vorm (gelijk aan hun print-model).
- Elke 3MF is gelijk aan de STL's in zijn map, in mm, alles op z = 0, minstens 10 mm tussen de delen.

## Rev. B (14-12-2026, avond)
- **Plaat 02:** nieuw `trip_post` (armslot v13 rev. B): de kop rond de aanslagstaaf is 1,5 mm vrijgemaakt, zodat het touwhuis er bij het zakken niet meer tegen botst. De rest van de platen is niet veranderd.
- Het 3D-model van de schroefveer heeft nu ook eindringen van 1,6 mm: de STL en de assemblies komen overeen.

## Vorige versies
`99_Archief/Updates_2026-12-14/Printplaten_v1/`, `Printplaten_v2/` en `Printplaten_v3_revA/` (met het oude trip-paaltje). In v2 stond de pal rechtop en de katrolsteun op zijn kant: dat was zwakker.

## Niet geprint
Stalen delen (werktekeningen in `../Werktekeningen_werkplaats_v3/`), bouten, moeren, borgringen, lagers, de basisplaat (MDF, gelaserd) en de balk van de arm. De 3 oude torsieveren uit v12 bestaan niet meer.

## Herkomst van de bestanden
- Gewijzigd in v13: frame, pal, vork L en R, touwhuis, alle touwveerdelen, de bladveren: uit `OV1_Releasesysteem/Trebuchet_Armslot_v13/Printbestanden/`.
- Gewijzigd in v13 rev. B: trip_post, uit dezelfde map.
- Niet gewijzigd sinds v12: uit `99_Archief/Updates_2026-12-14/Trebuchet_Armslot_v12/Printbestanden/`.
- Lier v4 en testopstelling: uit de mappen in `OV2_Lier/`.
