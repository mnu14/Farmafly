# Software voor de lier en het armslot (22-12-2026)

Code voor de Arduino Nano 33 IoT. **Nog niet getest op de echte hardware.** De logica is wel getest op de computer met een nagemaakte motor en een nagemaakt slot (zie onderaan).

| Map | Wat |
|---|---|
| `Meting_liermotor/` | voor de testopstelling: motor laten draaien, $U$, $I$ en $n$ loggen |
| `Lier_en_slot/` | voor de trebuchet: spannen, natrekken en schieten |
| `Test_zonder_hardware/` | test op de computer, niet nodig om te werken met de Arduino |

## Eerst zelf invullen

Deze waarden zijn **voorzichtige startwaarden en geen metingen**. Ze staan bovenaan in de code. Met een opdracht kan je ze tijdelijk veranderen; na een herstart gelden weer de waarden uit de code.

| Waarde | Nu | Wat jullie invullen |
|---|---|---|
| `stroomGrens` (`imax`) | 3,0 A | iets boven de grootste gemeten werkstroom |
| `maxSpantijd` (`tmax`) | 10 s | 1,5 keer de gemeten spantijd |
| `pwmSpannen` (`pwm`) | 60 % | de laagste waarde die vlot spant |
| `PWM_TRAAG` | 25 % | de laagste waarde waarbij de motor onder last nog draait |
| `MAX_NATREK_MS` | 1000 ms | iets meer dan de gemeten natrektijd |

## Aansluiten

| Pin | Naar | Opmerking |
|---|---|---|
| 2 | hallsensor A3144 | alleen in de testopstelling, via 10 kΩ / 20 kΩ |
| 3 | eindeloop 1: arm zit in het slot | **NC**-contact naar GND |
| 4 | eindeloop 2: touw is los | **NO**-contact naar GND |
| 5 | BTS7960 RPWM | ophijsen of spannen |
| 6 | BTS7960 LPWM | terugdraaien |
| 7 | BTS7960 R_EN en L_EN samen | 10 kΩ naar GND |
| 8 | MOSFET-module van de solenoïde | 10 kΩ naar GND |
| A1 | ACS712 (20 A) | via 10 kΩ / 20 kΩ |
| A2 | 24 V | via 100 kΩ / 10 kΩ |

Spanningsdeler: de eerste weerstand zit tussen het signaal en de pin, de tweede tussen de pin en GND. Zet bij A1 en A2 ook 100 nF tussen de pin en GND tegen storing.

De 24 V gaat zo: voeding, zekering, noodstop, en dan naar de H-brug (B+), de solenoïde en de spanningsdeler van A2. Zo ziet de Arduino dat de noodstop is ingedrukt. De ACS712 zit in de draad tussen de H-brug (M+) en de motor. De GND van de Arduino en de min van de 24 V zijn verbonden.

### Vier dingen waar het fout kan gaan

1. **Er staat normaal geen 5 V op de 5V-pin van de Nano 33 IoT.** Je moet eerst de twee VUSB-vlakjes onderaan de print met soldeer verbinden (Arduino, z.d.). De ACS712 en de A3144 hebben die 5 V nodig.
2. **Zet VCC van de BTS7960-module op 3,3 V, niet op 5 V.** Op veel van die modules zit een buffer 74HC244 (kijk na op jullie print). Die wil als "hoog" ongeveer 70 % van zijn eigen voeding (Texas Instruments, 2025). Bij 5 V is dat 3,5 V en de Nano geeft maar 3,3 V. Bij 3,3 V is het ongeveer 2,3 V, en de BTS7960 zelf vraagt hoogstens 2,15 V (Infineon Technologies, 2004). Dat past.
3. **Over de solenoïde moet een diode** (bijvoorbeeld 1N5408, streepje naar de plus). De MOSFET-module heeft er zelf geen (ProtoSupplies, z.d.-a).
4. **Een hallmodule kan een weerstand naar 5 V hebben.** Daarom ook daar een spanningsdeler. Meet voor je pin 2 aansluit: er mag nooit meer dan 3,3 V op staan.

Waarom NC en NO? Bij een gebroken draad geeft elk contact zo de veilige melding. Eindeloop 1 lijkt dan ingedrukt, dus de motor stopt. Eindeloop 2 meldt nooit "touw los", dus je kan niet schieten.

## Toestandsdiagram van `Lier_en_slot`

```mermaid
stateDiagram-v2
    [*] --> RUST
    RUST --> SPANNEN: span
    SPANNEN --> NATREKKEN: eindeloop 1, slot dicht
    NATREKKEN --> TOUW_LOS: eindeloop 2, touw los
    TOUW_LOS --> KLAAR: klaar
    KLAAR --> LOSSEN: los
    LOSSEN --> RUST: slot open
    RUST --> NATREKKEN: natrek, slot al dicht
    RUST --> ZAKKEN: zak
    ZAKKEN --> RUST: na 1 s
    SPANNEN --> FOUT
    NATREKKEN --> FOUT
    TOUW_LOS --> FOUT
    KLAAR --> FOUT
    LOSSEN --> FOUT
    ZAKKEN --> FOUT
    FOUT --> RUST: reset
```

| Toestand | Wat gebeurt er | FOUT als |
|---|---|---|
| RUST | alles uit | |
| SPANNEN | PWM stijgt in 0,5 s, daarna vaste PWM | langer dan `tmax`, touw te vroeg los |
| NATREKKEN | traag verder trekken voor de touwlossing | langer dan 1 s, slot weer open |
| TOUW_LOS | motor stil, wachten op de mens | slot gaat vanzelf open |
| KLAAR | wachten op `los` | slot gaat vanzelf open |
| LOSSEN | solenoïde krijgt hoogstens 0,5 s stroom | slot blijft dicht |
| ZAKKEN | 1 s traag terugdraaien | |

Als de motor draait, is het ook FOUT bij: stroom boven `imax` (3 metingen na elkaar), 24 V weg, of de seriële monitor die sluit. De opdracht `stop` geeft in elke toestand buiten RUST ook FOUT. Na een FOUT start niets vanzelf.

Na elk schot koelt de solenoïde 1,5 s af. Op 24 V mag de 12 V-solenoïde hoogstens 25 % van de tijd aan zijn en hoogstens 19 s na elkaar (Multicomp Pro, 2021).

## Meten in de testopstelling

1. Arduino IDE: installeer "Arduino SAMD Boards", kies "Arduino NANO 33 IoT" en laad `Meting_liermotor` op.
2. Open de seriële monitor: 115200 baud, regeleinde "Nieuwe regel".
3. Typ `status`. Kijk of $U$ klopt met de multimeter. Klopt het nulpunt niet (ongeveer 1,67 V), dan start de motor niet.
4. Eerste keer zonder touw: `op 20`. Draait de trommel verkeerd om, wissel dan de twee motordraden.
5. Kopieer de regels zonder `#` naar Excel. Kolommen: `tijd_ms;toestand;pwm;U;I;omwentelingen`.

| Meting | Opdrachten |
|---|---|
| Nullast, 30 s | steekpen uit (touw slap!), `omw 0`, `tmax 35`, `op 100`, na 30 s `stop` |
| Massa ophijsen | `omw 4`, `tmax 8`, `op 100` |
| Emmer laten zakken | `neer 30`. Stop zodra hij in de vangbak staat |
| Zelfremming | tijdens het hijsen `stop`, daarna de 24 V uitzetten |

Hou bij de belaste metingen de emmer in het oog. 4 omwentelingen zijn ongeveer 0,54 m touw ($4 \cdot 2\pi \cdot 21{,}5$ mm). De teller stopt na 4 voorbijgangen van de magneet, dus de echte hoogte ligt tussen 3 en 4 omwentelingen. Lees $\Delta h$ daarom af op de meetlat.

Op het einde toont het programma het gemiddelde van $U$, $I$ en $n$. Voor $U$ en $I$ telt de softstart niet mee, voor $n$ wel als er dan al een puls was.

**IJken van de stroomsensor.** Zet een multimeter in serie met de motor en vergelijk bij 2 of 3 stromen. Wijkt de code af, pas dan `0.100` in `VOLT_PER_AMPERE` aan: nieuwe waarde = $0{,}100 \cdot I_{code} / I_{multimeter}$.

**Vermogen bij PWM.** De sensor meet de motorstroom, want die bepaalt het koppel en de kracht op het touw. Bij PWM krijgt de motor maar een deel van de tijd 24 V. De code rekent met $P_1 = U \cdot \frac{PWM}{100} \cdot I$. Dat is een benadering, dus meet voor de kennlijnen met `op 100`: dan is $P_1 = U \cdot I$.

## Veiligheid

- De noodstop onderbreekt de 24 V zelf. De code is geen vervanging voor de noodstop of de zekering.
- Een stroomgrens in de code werkt pas na ongeveer 60 tot 80 ms. Begin dus met een lage PWM.
- Oefen het verloop eerst zonder arm en zonder touw. Druk de eindelopen met de hand in.
- Trek de steekpen nooit uit als er kracht op het touw staat.
- `zak` werkt alleen als het touw nog strak staat en goed om de trommel ligt. Kijk ernaar.
- Blijft het slot dicht na de puls, steek dan eerst de veiligheidspin in en ga daarna pas kijken.

## Nog na te kijken op de hardware

- Alle startwaarden uit de tabel bovenaan.
- **De plaats van de twee eindelopen.** In het CAD-model van slot v13 staan ze nog niet. Eindeloop 1 moet omschakelen als de pal over de vangpen klikt en weer openen na het schot. Eindeloop 2 moet omschakelen als de touw-sear het touw loslaat en zo blijven staan.
- De motor stopt na het natrekken niet meteen. Meet hoeveel mm hij uitloopt.
- Of de storing van de motor de eindelopen of de hallsensor beïnvloedt.

## Test zonder hardware

In `Test_zonder_hardware/` lopen de twee programma's op de computer met een nagemaakte motor, eindelopen en sensoren. Er zijn 19 controles voor de meting en 19 voor lier en slot, bijvoorbeeld een gebroken draad, een noodstop tijdens het spannen en een slot dat klemt.

```
g++ -std=gnu++11 -I. test_meting.cpp -o test_meting && ./test_meting
g++ -std=gnu++11 -I. test_lier.cpp -o test_lier && ./test_lier
```

De code is ook zonder fouten gecompileerd voor de Nano 33 IoT (arduino:samd 1.8.14). Dit bewijst alleen dat de logica klopt en dat de code op het bord past. De nagemaakte motor heeft geen echte waarden.

## Bronnen

Allegro MicroSystems. (2023). *ACS712: Fully integrated, Hall-effect-based linear current sensor IC* (Rev. 21) [Datasheet]. https://www.allegromicro.com/en/products/sense/current-sensor-ics/zero-to-fifty-amp-integrated-conductor-sensor-ics/acs712

Allegro MicroSystems. (z.d.). *A3141, A3142, A3143 and A3144: Sensitive Hall-effect switches* [Datasheet]. https://cdn.shopify.com/s/files/1/1560/1473/files/a3144eul.pdf

Arduino. (z.d.). *Enable 5 V power on the VUSB or VBUS pin on Nano boards*. https://support.arduino.cc/hc/en-us/articles/360014779679-Enable-5-V-power-on-the-VUSB-or-VBUS-pin-on-Nano-boards

Infineon Technologies. (2004). *BTS 7960: High current PN half bridge* (Rev. 1.1) [Datasheet]. https://www.phippselectronics.com/wp-content/uploads/2025/05/BTS-7960.pdf

Multicomp Pro. (2021). *Solenoids: MCSMO-0630S12STD* (V1.0) [Datasheet]. https://www.farnell.com/datasheets/3186338.pdf

ProtoSupplies. (z.d.-a). *D4184 MOSFET control module*. https://protosupplies.com/product/d4184-mosfet-control-module/

ProtoSupplies. (z.d.-b). *Digital Hall-effect sensor module*. https://protosupplies.com/product/digital-hall-effect-sensor-module/

Texas Instruments. (2025). *SNx4HC244: Octal buffers and line drivers with 3-state outputs* [Datasheet]. https://www.ti.com/lit/gpn/SN74HC244
