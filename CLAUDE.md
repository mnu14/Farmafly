# GIP Farmafly: trebuchet

Deze repository bevat het actuele ontwerp van de GIP van Manu (TWE): een trebuchet die een projectiel van 250 g 10 tot 15 m ver gooit, met een elektronisch releasesysteem en een lier. Antwoord in het Nederlands.

## Waar staat wat
- `00_LEESMIJ.md`: overzicht van de volledige GIP-map op de Mac (stand 14/12/2026).
- `02_Actueel_ontwerp/`: de nieuwste versies. Lees altijd eerst de `LEESMIJ.md` van de map waarin je werkt.
  - `OV1_Releasesysteem/`: armslot v13 rev. B en kruisboogslot v4
  - `OV2_Lier/`: lier v4, basisplaat v3 en testopstelling
  - `Printplaten/`: 8 platen om te printen
  - `Software/`: code voor de Arduino (meting van de liermotor, lier en slot). Nog niet op de hardware getest; stroomgrens en spantijd zijn startwaarden.
  - `Werktekeningen_werkplaats_v3/`, `Fusion_scripts/`
- Assembly van slot en lier samen: `OV2_Lier/Lier_v4_en_slot_op_basisplaat_v3/Slot_v13_en_Lier_v4_op_basisplaat.step`.
- De volledige trebuchet (frame, balk, bak) tekenen Manu en zijn partner zelf. Maak daar geen model van. `Trebuchet_volledig_v3` staat daarom alleen op de Mac, ook al noemt `00_LEESMIJ.md` die map.
- Deze repository is openbaar. Zet er geen persoonlijke gegevens, beoordelingen of planning van school in.
- Niet in deze repository: het GIP-document, het onderzoek voor januari (`OV2_Lier/Onderzoek/`), bronnen, bestellingen, archief, video's en losse videobeelden. Die staan alleen op de Mac in `Documents/GIP`. Verwijzingen naar `01_GIP_document/`, `99_Archief/` enz. gaan dus over de Mac.

## Vaste afspraken voor het ontwerp
- Alle veren zijn 3D-geprint, ook in de kruisboog en de lier. Geen gekochte veren.
- Staal, gemaakt op school: pen Q, vangpen, veiligheidspin, assen van de searrollen, aanslagstaaf, steekpen en dwarspen. Pennen P1, P2 en P3 zijn geprint.
- Onderdelen zijn "gemaakt" of "gekocht". Alle metalen delen hebben in CAD dezelfde kleur.
- Solenoïde: Multicomp MCSMO-0630S12STD (12 V), voor trebuchet en kruisboog. Trekdraad van vislijn, geen Dyneema.
- Liermotor: Bosch 058 DHP 24 V met wormwiel; de trommel zit rechtstreeks op de motoras.
- Sturing: Arduino Nano 33 IoT (3,3 V, geen 5 V op de pinnen), gevoed via USB.
- MDF-platen als DXF voor de lasercutter. Stalen delen krijgen een werktekening volgens de Belgische normen.

## Vaste afspraken voor de tekst van het GIP
- Het Word-document van Manu is de bron. Bouw het nooit opnieuw op uit een script.
- Geen beelden van AI in het document: alleen eigen foto's, beelden uit Fusion of figuren uit bronnen.
- Wrijving wordt nergens meegerekend. Geen piekfactor.
- Geen gedachtestreepjes. Bijschriften met een dubbelpunt ("Figuur 3: ...").
- Schrijf niet welk deel van de partner is; dat vult Manu zelf aan.

## Open punten (14/12/2026)
1. Plaats voor de lier in het eigen frame: de koppeling van lier v4 (penhuis en knop) steekt 63 mm voorbij de trommel, plus 9,3 mm om de knop uit te trekken. Hou daar rekening mee bij het tekenen van het frame, of maak de koppeling korter (lier v5). Laser de basisplaat pas als dat vastligt.
2. Het touwhuis schuift zonder speling langs het trip-paaltje. Voorstel: 0,3 mm speling.
3. De bouten M5 van de basisplaat steken 8 mm onder de bodemplaat uit.
4. De kegel van de motoras en het gatenpatroon nog opmeten; daarna naaf en motorbok aanpassen.
5. `Treb13_1_Joints` is nog niet in de echte Fusion getest.
6. Het GIP-document beschrijft nog armslot v12.

## Werkwijze
- De map op de Mac en deze repository worden niet automatisch gelijk gehouden. Zeg het als je iets in maar een van de twee aanpast.
- Geen bestanden boven 100 MB en geen video's of videobeelden toevoegen.
